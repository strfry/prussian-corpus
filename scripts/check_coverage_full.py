#!/usr/bin/env python3
"""Voll-Coverage-Gate (Phase 3a) über den GESAMTEN Corpus: prüft, dass jedes Datum
jedes Quell-<li> in der erzeugten NVH repräsentiert ist (gemappt oder legacy oder
als gefaltetes example). Nutzt die bereits erzeugte parsed/twanksta_dmlex.nvh —
kein Re-Konvertieren. Formtabellen sind die dokumentierte Ausnahme (FST-Gold).

  python3 scripts/check_coverage_full.py
"""
import os
import sys

from bs4 import BeautifulSoup

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import twanksta_to_dmlex as C  # noqa: E402
import twanksta_parse as tp  # noqa: E402

NVH = os.path.join(C.ROOT, "parsed", "twanksta_dmlex.nvh")


def represented():
    ents = C.parse_nvh(open(NVH, encoding="utf-8").read())
    words, descs, audios, arts, trans = set(), set(), set(), set(), set()
    for e in ents:
        words.add(e["word"])
        if e["desc_raw"]:
            descs.add(e["desc_raw"])
        if e["audio"]:
            audios.add(e["audio"])
        if e["article"]:
            arts.add(e["article"])
        for lang, ts in e["translations"].items():
            for t in ts:
                trans.add((lang, t))
        for x in e["examples"]:
            words.add(x["text"])
            if x["desc_raw"]:
                descs.add(x["desc_raw"])
    return words, descs, audios, arts, trans


def valid_keys():
    """Kanonische Entry-Schlüssel = die <li> aus engl.html (wie der Baseline-Parser
    Einträge definiert). Fremdsprachige Suchseiten liefern zusätzliche Treffer-<li>
    (Suchrauschen), die KEINE Einträge sind — die werden hier NICHT als Coverage-
    Pflicht gewertet, nur ihre Übersetzung zu einem gültigen Schlüssel zählt."""
    keys = set()
    base = tp.ENTRIES_DIR
    for w in os.listdir(base):
        p = os.path.join(base, w, "engl.html")
        if not os.path.exists(p):
            continue
        soup = BeautifulSoup(open(p, encoding="utf-8").read(), "html.parser")
        for li in soup.find_all("li"):
            f = C.li_fields(li)
            if f:
                keys.add(C.key_of(f))
    return keys


def main():
    words, descs, audios, arts, trans = represented()
    keys = valid_keys()
    miss = {"word": 0, "desc": 0, "audio": 0, "article": 0, "trans": 0}
    examples = []
    base = tp.ENTRIES_DIR
    for w in sorted(os.listdir(base)):
        for lang in tp.LANGS:
            p = os.path.join(base, w, f"{lang}.html")
            if not os.path.exists(p):
                continue
            soup = BeautifulSoup(open(p, encoding="utf-8").read(), "html.parser")
            for li in soup.find_all("li"):
                f = C.li_fields(li)
                if not f or C.key_of(f) not in keys:   # nur kanonische Einträge
                    continue
                if lang == "engl":
                    if f["word"] not in words:
                        miss["word"] += 1
                        if len(examples) < 20:
                            examples.append(f"word {f['word']!r}")
                    if f["desc_raw"] and f["desc_raw"] not in descs:
                        miss["desc"] += 1
                        if len(examples) < 20:
                            examples.append(f"desc {f['word']!r}: {f['desc_raw'][:60]!r}")
                    if f["audio"] and f["audio"] not in audios:
                        miss["audio"] += 1
                    if f["article"] and f["article"] not in arts:
                        miss["article"] += 1
                tr = li.find(class_="translat")
                if tr:
                    for ch in tr.find_all(class_="translation-child"):
                        num = ch.find(class_="translation-number")
                        if num:
                            num.decompose()
                        t = ch.get_text(strip=True)
                        if t and (C.LANG_CODE[lang], t) not in trans:
                            miss["trans"] += 1
                            if len(examples) < 20:
                                examples.append(f"trans {f['word']!r}/{lang}: {t[:40]!r}")
    print("MISSING (should be all 0):", miss)
    if examples:
        print("examples:\n  " + "\n  ".join(examples))
    total = sum(miss.values())
    print("RESULT:", "PASS — nothing dropped" if total == 0 else f"FAIL — {total} data missing")
    sys.exit(0 if total == 0 else 1)


if __name__ == "__main__":
    main()
