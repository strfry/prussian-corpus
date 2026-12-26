#!/usr/bin/env python3
"""Candidate parents for twanksta attestations whose ↑ link names no entry.

twanksta does not follow renames, so some ↑ links point at a lemma that no
longer exists (see TWANKSTA_ERRATA.md). For each such link this script lists
candidate parents and how they were found:

  fold      link text equals an existing headword up to accents and case
  attested  link text is an attested spelling quoted in an entry's note [...]
  form      link text is a cell of another entry's inflection table
  live      hits of the live twanksta search (fuzzy), only where the offline
            methods do not give exactly one candidate; an offline method whose
            candidates narrow to one live hit is reported as <method>+live

Usage: twanksta_parent_candidates.py <twanksta_dir> <out.tsv> [--cache DIR] [--offline]
<twanksta_dir> holds entries/ and forms/ of the nightly snapshot.
"""
import argparse
import collections
import html
import json
import os
import re
import time
import unicodedata
import urllib.parse
import urllib.request

SEARCH = "https://wirdeins.twanksta.org/search/?"


def fold(s):
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def own_entries(entries_dir):
    """word -> list of raw desc HTML, read only from the word's own page."""
    out = {}
    for w in os.listdir(entries_dir):
        p = os.path.join(entries_dir, w, "engl.html")
        if not os.path.exists(p):
            continue
        t = open(p, encoding="utf-8-sig").read()
        for li in re.findall(r"<li>(.*?)</li>", t, re.S):
            m = re.search(r"<span class='word'>(.*?)</span>", li)
            if not m or html.unescape(m.group(1)).strip().replace("?", "_") != w:
                continue
            d = re.search(r"<span class='desc'>(.*?)</span>", li, re.S)
            out.setdefault(html.unescape(m.group(1)).strip(), []).append(d.group(1) if d else "")
    return out


def table_forms(forms_dir):
    """folded form -> set of table lemmas."""
    idx = collections.defaultdict(set)
    for f in os.listdir(forms_dir):
        m = re.match(r"(.+?)_(.+)\.html$", f)
        if not m:
            continue
        lemma = m.group(2)
        t = open(os.path.join(forms_dir, f), encoding="utf-8-sig").read()
        for c in re.findall(r'<span class="verb">(.*?)</span>', t, re.S):
            for form in re.split(r"\s*/\s*", html.unescape(re.sub("<[^>]+>", "", c)).strip()):
                if form and not form[-1].isdigit():
                    idx[fold(form)].add(lemma)
    return idx


def live(term, cache):
    key = os.path.join(cache, fold(term).replace("/", "_") + ".html") if cache else None
    if key and os.path.exists(key):
        t = open(key, encoding="utf-8").read()
    else:
        q = urllib.parse.urlencode({"s": term, "language": "engl", "dia": "semba"})
        t = urllib.request.urlopen(SEARCH + q, timeout=30).read().decode("utf-8-sig")
        time.sleep(1)
        if key:
            open(key, "w", encoding="utf-8").write(t)
    return sorted({html.unescape(w).strip() for w in re.findall(r"<span class='word'>(.*?)</span>", t)})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("twanksta_dir")
    ap.add_argument("out")
    ap.add_argument("--cache")
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args()
    if a.cache:
        os.makedirs(a.cache, exist_ok=True)

    ent = own_entries(os.path.join(a.twanksta_dir, "entries"))
    words = set(ent)
    by_fold = collections.defaultdict(set)
    for w in words:
        by_fold[fold(w)].add(w)
    attested = collections.defaultdict(set)
    for w, ds in ent.items():
        for d in ds:
            for b in re.findall(r"\[([^\]]*)\]", re.sub(r"<[^>]+>", "", html.unescape(d))):
                for tok in re.findall(r"[^\W\d_]+", b):
                    attested[fold(tok)].add(w)
    forms = table_forms(os.path.join(a.twanksta_dir, "forms"))

    links = []  # (attestation, link text)
    for w, ds in sorted(ent.items()):
        for d in ds:
            anchors = re.findall(r'↑\s*<a href="#([^"]*)">([^<]*)</a>', d)
            for href, txt in anchors:
                if txt in words or html.unescape(href) in words or by_fold.get(fold(txt)) == {txt}:
                    continue
                links.append((w, txt.strip()))
            if not anchors and "↑" in d:
                m = re.search(r"↑\s*([^\s\[<]+(?:\s+[^\s\[<]+)?)", html.unescape(re.sub(r"<[^>]+>", "", d)))
                if m:
                    links.append((w, m.group(1).strip()))

    rows = []
    for w, txt in links:
        f = fold(txt)
        found = []
        for method, cands in (("fold", by_fold.get(f, set())),
                              ("attested", attested.get(f, set()) - {w}),
                              ("form", forms.get(f, set()) - {w})):
            if cands:
                found = [(method, sorted(cands))]
                break
        if (not found or len(found[0][1]) != 1) and not a.offline:
            hits = [h for h in live(txt, a.cache) if h != w]
            both = sorted(set(hits) & set(found[0][1])) if found else []
            if len(both) == 1:
                found = [(found[0][0] + "+live", both)]
            elif len(hits) == 1 or not found:
                found = [("live", hits)]
        method, cands = found[0] if found else ("none", [])
        rows.append((w, txt, "|".join(cands), method, str(len(cands))))

    with open(a.out, "w", encoding="utf-8") as o:
        o.write("attestation\tlink_text\tcandidates\tmethod\tn_candidates\n")
        for r in rows:
            o.write("\t".join(r) + "\n")
    c = collections.Counter((r[3], min(int(r[4]), 2)) for r in rows)
    print(json.dumps({f"{m}:{'1' if n == 1 else ('0' if n == 0 else '2+')}": v for (m, n), v in sorted(c.items())}))


if __name__ == "__main__":
    main()
