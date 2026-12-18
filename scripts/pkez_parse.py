#!/usr/bin/env python3
"""
Parse cached PKEZ entry HTML into JSONL (corpus/parsed/pkez_entries.jsonl).

Input:  corpus/raw/pkez/entries/{id}.html
Output: corpus/parsed/pkez_entries.jsonl (one JSON object per line, sorted by id)

Each record (default, compact/context-friendly):
  id, headword, volume, page, pos_hint, source_url, cross_refs, text

The parser is intentionally conservative: PKEZ entries are rich scholarly
prose with dense markup; we extract reliable metadata and keep the full
entry text for downstream use. Original inner HTML can be included with
--html (large; duplicates text).

Usage:
  python3 corpus/scripts/pkez_parse.py                 # parse all cached
  python3 corpus/scripts/pkez_parse.py --html          # include inner HTML field
  python3 corpus/scripts/pkez_parse.py --stats         # stats only, no write
  python3 corpus/scripts/pkez_parse.py --limit 20      # parse first 20 (by id)
  python3 corpus/scripts/pkez_parse.py --id 1 2 3      # parse specific IDs
"""

import json
import os
import re
import sys

from bs4 import BeautifulSoup

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN_DIR = os.path.join(ROOT, "raw", "pkez", "entries")
OUT_FILE = os.path.join(ROOT, "parsed", "pkez_entries.jsonl")
BASE = "https://www.prusistika.flf.vu.lt"


def abs_url(href):
    if href.startswith("http"):
        return href
    if href.startswith("/"):
        return BASE + href
    return BASE + "/" + href


def parse_entry(html, entry_id, source_url=None, include_html=False):
    soup = BeautifulSoup(html, "html.parser")
    div = soup.find("div", id="article_info")
    if not div:
        return None

    text_flat = div.get_text(" ", strip=True)
    lines = [l.strip() for l in div.get_text("\n", strip=True).split("\n") if l.strip()]

    volume = None
    page = None
    m = re.search(r"(\d+)\s*t\.\s*(\d+(?:[-–]\d+)?)\s*psl\.", text_flat)
    if m:
        volume = int(m.group(1))
        page = m.group(2)

    headword = None
    for i, l in enumerate(lines):
        if "psl." in l:
            for j in range(i + 1, len(lines)):
                if lines[j].strip():
                    headword = lines[j].strip()
                    break
            break
    if not headword:
        for i, l in enumerate(lines):
            if l.startswith("Prūsų kalbos etimologijos žodynas"):
                for j in range(i + 1, min(i + 10, len(lines))):
                    cand = lines[j].strip().strip(",")
                    if not cand:
                        continue
                    if "leidimo" in cand or re.fullmatch(r"\d+\s*t\.?", cand) or cand in ("psl.", ","):
                        continue
                    if re.match(r"^\d+$", cand):
                        continue
                    headword = cand
                    break
                break

    refs = []
    seen = set()
    for a in div.find_all("a", href=True):
        href = a["href"]
        mm = re.search(r"[?&]id=(\d+)", href)
        if not mm:
            continue
        rid = int(mm.group(1))
        if rid == entry_id:
            continue
        if "/zodynas/" not in href:
            continue
        key = (rid, a.get_text(strip=True))
        if key in seen:
            continue
        seen.add(key)
        refs.append({
            "id": rid,
            "lemma": a.get_text(strip=True),
            "url": abs_url(href),
        })

    # Best-effort POS hint from the entry's own abbreviation markers.
    pos_hint = None
    mpos = re.search(r"\b(praef|subst|adv|adj|verb|num|pron|part|interj|prep|conj|onomat)\b\.?", text_flat)
    if mpos:
        pos_hint = mpos.group(1)

    rec = {
        "id": entry_id,
        "headword": headword,
        "volume": volume,
        "page": page,
        "pos_hint": pos_hint,
        "source_url": source_url or f"{BASE}/zodynas/paieska/1?id={entry_id}",
        "cross_refs": refs,
        "text": div.get_text("\n", strip=True),
    }
    if include_html:
        # Inner HTML of the entry block (excluding the outer wrapper div itself).
        rec["html"] = div.decode_contents().strip()
    return rec


def iter_entry_files(ids=None):
    if ids:
        for eid in ids:
            path = os.path.join(IN_DIR, f"{eid}.html")
            if os.path.exists(path):
                yield eid, path
            else:
                print(f"[warn] missing cached file for id={eid}: {path}", file=sys.stderr)
        return
    if not os.path.isdir(IN_DIR):
        return
    for name in sorted(os.listdir(IN_DIR)):
        m = re.fullmatch(r"(\d+)\.html", name)
        if not m:
            continue
        yield int(m.group(1)), os.path.join(IN_DIR, name)


def run(ids=None, limit=None, stats_only=False, include_html=False):
    entries = []
    errors = []
    for eid, path in iter_entry_files(ids=ids):
        with open(path, encoding="utf-8") as f:
            html = f.read()
        try:
            rec = parse_entry(html, eid, include_html=include_html)
        except Exception as e:
            errors.append((eid, str(e)))
            print(f"[error] id={eid}: {e}", file=sys.stderr)
            continue
        if rec is None:
            errors.append((eid, "no article_info div"))
            print(f"[warn] id={eid}: no article_info div", file=sys.stderr)
            continue
        entries.append(rec)
        if limit and len(entries) >= limit:
            break

    entries.sort(key=lambda r: r["id"])

    if stats_only:
        print(f"Parsed: {len(entries)}")
        print(f"Errors: {len(errors)}")
        with_vol = sum(1 for e in entries if e.get("volume"))
        with_xref = sum(1 for e in entries if e.get("cross_refs"))
        missing_hw = [e["id"] for e in entries if not e.get("headword")]
        print(f"With volume/page: {with_vol}")
        print(f"With cross refs: {with_xref}")
        print(f"Missing headword: {len(missing_hw)} {missing_hw[:10]}")
        for e in entries[:5]:
            print(f"  {e['id']}\t{e.get('headword')!r}\tvol={e.get('volume')} p={e.get('page')}\txrefs={len(e.get('cross_refs',[]))}\ttext={len(e.get('text',''))}")
        return entries

    os.makedirs(os.path.dirname(OUT_FILE), exist_ok=True)
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        for rec in entries:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"Wrote {len(entries)} entries to {OUT_FILE}", file=sys.stderr)
    if errors:
        print(f"Errors: {len(errors)}", file=sys.stderr)
    return entries


def parse_args(argv):
    args = {"stats": False, "limit": None, "ids": None, "html": False}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--stats":
            args["stats"] = True
        elif a == "--html":
            args["html"] = True
        elif a == "--limit":
            i += 1; args["limit"] = int(argv[i])
        elif a == "--id":
            ids = []
            i += 1
            while i < len(argv) and not argv[i].startswith("--"):
                ids.append(int(argv[i])); i += 1
            args["ids"] = ids
            continue
        else:
            print(f"Unknown arg: {a}", file=sys.stderr)
            sys.exit(2)
        i += 1
    return args


if __name__ == "__main__":
    args = parse_args(sys.argv[1:])
    run(ids=args["ids"], limit=args["limit"], stats_only=args["stats"], include_html=args["html"])
