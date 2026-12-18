#!/usr/bin/env python3
"""
Fetch PKEZ dictionary entry pages (raw HTML) by ID.

Reads corpus/state/pkez_wordlist.json (from pkez_enumerate.py) and caches
each entry as corpus/raw/pkez/entries/{id}.html.

The site serves an entry at /zodynas/paieska/1?id={id} (the page-number
segment is ignored; id selects the entry). A valid entry page contains a
<div id="article_info"> with volume/page metadata ("1-ojo leidimo", "psl.")
or a cross-reference ("žr.").

Usage:
  python3 corpus/scripts/pkez_fetch.py                 # fetch all listed IDs
  python3 corpus/scripts/pkez_fetch.py --status        # show progress
  python3 corpus/scripts/pkez_fetch.py --test          # fetch 5 entries
  python3 corpus/scripts/pkez_fetch.py --limit 20      # fetch at most 20 missing
  python3 corpus/scripts/pkez_fetch.py --id 1 2 3      # fetch specific IDs
  python3 corpus/scripts/pkez_fetch.py --range 1 50    # fetch ID range (inclusive)
"""

import json
import os
import re
import sys
import time
import urllib.request

from bs4 import BeautifulSoup

BASE = "https://www.prusistika.flf.vu.lt"
DELAY = 1.0
UA = "PrussianCorpusScraper/1.0 (linguistic research; contact via project repo)"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORDLIST_FILE = os.path.join(ROOT, "state", "pkez_wordlist.json")
STATE_FILE = os.path.join(ROOT, "state", "pkez_fetch_state.json")
OUT_DIR = os.path.join(ROOT, "raw", "pkez", "entries")


def load_json(path, default):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return default


def save_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def entry_path(entry_id):
    return os.path.join(OUT_DIR, f"{entry_id}.html")


def fetch_url(url, retries=3):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.read().decode("utf-8", "replace")
        except Exception as e:
            if attempt < retries - 1:
                wait = 5 * (2 ** attempt)
                print(f"  [retry] {e}; sleeping {wait}s", file=sys.stderr, flush=True)
                time.sleep(wait)
            else:
                raise


def is_valid_entry_html(html):
    soup = BeautifulSoup(html, "html.parser")
    div = soup.find("div", id="article_info")
    if not div:
        return False
    txt = div.get_text(" ", strip=True)
    return ("psl." in txt) or ("žr." in txt.lower())


def extract_headword(html):
    soup = BeautifulSoup(html, "html.parser")
    div = soup.find("div", id="article_info")
    if not div:
        return None
    lines = [l.strip() for l in div.get_text("\n", strip=True).split("\n") if l.strip()]
    # Typical: "Vytautas Mažiulis,", "Prūsų kalbos etimologijos žodynas", ", 1-ojo leidimo ... psl." , "<headword>", ...
    # or for cross-ref: ..., "žodynas", ",", "<headword>", "<headword>", ",", "žr.", ...
    # Find first line after volume/page marker or after the "žodynas" header that looks like a headword.
    for i, l in enumerate(lines):
        if "psl." in l:
            # next non-empty is headword
            for j in range(i + 1, len(lines)):
                if lines[j].strip():
                    return lines[j].strip()
    # cross-ref without psl.
    for i, l in enumerate(lines):
        if l == "Prūsų kalbos etimologijos žodynas" or l.startswith("Prūsų kalbos etimologijos žodynas"):
            # skip possible comma/volume noise
            for j in range(i + 1, min(i + 6, len(lines))):
                cand = lines[j].strip().strip(",")
                if not cand:
                    continue
                if cand.startswith("1-ojo") or cand.startswith("2-ojo") or "leidimo" in cand or "t." == cand:
                    continue
                # headword candidate
                return cand
    return None


def run(ids, limit=None, force=False):
    os.makedirs(OUT_DIR, exist_ok=True)
    state = load_json(STATE_FILE, {"fetched": [], "missing": [], "errors": {}})
    fetched = set(state.get("fetched", []))
    missing = set(state.get("missing", []))

    todo = []
    for eid in ids:
        p = entry_path(eid)
        if not force and (os.path.exists(p) or eid in missing):
            continue
        todo.append(eid)
    if limit is not None:
        todo = todo[:limit]

    print(f"pkez_fetch: {len(ids)} requested, {len(todo)} to fetch, {len(fetched)} already fetched, {len(missing)} known missing", file=sys.stderr)

    for n, eid in enumerate(todo, 1):
        url = f"{BASE}/zodynas/paieska/1?id={eid}"
        try:
            html = fetch_url(url)
        except Exception as e:
            print(f"  [{n}/{len(todo)}] id={eid} ERROR: {e}", file=sys.stderr, flush=True)
            state.setdefault("errors", {})[str(eid)] = str(e)
            save_json(STATE_FILE, state)
            time.sleep(DELAY)
            continue

        if not is_valid_entry_html(html):
            missing.add(eid)
            state["missing"] = sorted(missing)
            print(f"  [{n}/{len(todo)}] id={eid} missing/invalid", file=sys.stderr, flush=True)
            save_json(STATE_FILE, state)
            time.sleep(DELAY)
            continue

        path = entry_path(eid)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        fetched.add(eid)
        state["fetched"] = sorted(fetched)
        hw = extract_headword(html)
        print(f"  [{n}/{len(todo)}] id={eid} -> {hw!r} ({len(html)} bytes)", file=sys.stderr, flush=True)
        save_json(STATE_FILE, state)
        time.sleep(DELAY)

    print(f"Done. fetched={len(fetched)} missing={len(missing)}", file=sys.stderr)


def show_status():
    state = load_json(STATE_FILE, {"fetched": [], "missing": [], "errors": {}})
    wl = load_json(WORDLIST_FILE, {"entries": []})
    entries = wl.get("entries", [])
    cached = 0
    if os.path.isdir(OUT_DIR):
        cached = len([n for n in os.listdir(OUT_DIR) if n.endswith('.html')])
    print(f"Wordlist entries: {len(entries)}")
    print(f"Cached HTML files: {cached}")
    print(f"State fetched: {len(state.get('fetched', []))}")
    print(f"State missing: {len(state.get('missing', []))}")
    print(f"State errors: {len(state.get('errors', {}))}")


def parse_args(argv):
    args = {"status": False, "test": False, "limit": None, "ids": [], "range": None, "force": False}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--status":
            args["status"] = True
        elif a == "--test":
            args["test"] = True
        elif a == "--force":
            args["force"] = True
        elif a == "--limit":
            i += 1; args["limit"] = int(argv[i])
        elif a == "--id":
            i += 1
            while i < len(argv) and not argv[i].startswith("--"):
                args["ids"].append(int(argv[i])); i += 1
            continue
        elif a == "--range":
            i += 1; start = int(argv[i]); i += 1; end = int(argv[i])
            args["range"] = (start, end)
        else:
            print(f"Unknown arg: {a}", file=sys.stderr)
            sys.exit(2)
        i += 1
    return args


if __name__ == "__main__":
    args = parse_args(sys.argv[1:])
    if args["status"]:
        show_status()
        sys.exit(0)

    if args["ids"]:
        ids = args["ids"]
    elif args["range"]:
        ids = list(range(args["range"][0], args["range"][1] + 1))
    else:
        wl = load_json(WORDLIST_FILE, {"entries": []})
        ids = [e["id"] for e in wl.get("entries", [])]
        if not ids:
            # fallback: if wordlist not built, default to known range ceiling from probe
            print("No wordlist found; use --range or run pkez_enumerate.py first.", file=sys.stderr)
            sys.exit(1)

    limit = args["limit"]
    if args["test"]:
        limit = 5
        ids = ids[:5]
    run(ids, limit=limit, force=args["force"])
