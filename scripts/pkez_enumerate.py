#!/usr/bin/env python3
"""
Enumerate PKEZ (Prūsų kalbos etimologijos žodynas) entries from
https://www.prusistika.flf.vu.lt/zodynas/issami-paieska/

Strategy:
  The advanced search returns paginated result lists when filtered by
  "paliudytas" (attested) or reconstructed. We query both categories in a
  session, walk all pages, and collect (id, lemma, source_category, url).
  The union of attested+reconstructed IDs is contiguous 1..N (observed
  2026-12-15: 1..2945, total 2945, overlap 9).

Output: corpus/state/pkez_wordlist.json

Usage:
  python3 corpus/scripts/pkez_enumerate.py            # run / resume
  python3 corpus/scripts/pkez_enumerate.py --status   # show progress
  python3 corpus/scripts/pkez_enumerate.py --test     # only first 2 pages per category
"""

import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from http.cookiejar import CookieJar

from bs4 import BeautifulSoup

BASE = "https://www.prusistika.flf.vu.lt"
SEARCH_URL = BASE + "/zodynas/issami-paieska/"
DELAY = 1.0
UA = "PrussianCorpusScraper/1.0 (linguistic research; contact via project repo)"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_DIR = os.path.join(ROOT, "state")
WORDLIST_FILE = os.path.join(STATE_DIR, "pkez_wordlist.json")
STATE_FILE = os.path.join(STATE_DIR, "pkez_enumerate_state.json")

CATEGORIES = [
    ("attested", {"paliudytas": "1", "submit": "Ieškoti"}),
    ("reconstructed", {"paliudytas": "0", "submit": "Ieškoti"}),
]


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


def make_opener():
    jar = CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    opener.addheaders = [
        ("User-Agent", UA),
        ("Referer", SEARCH_URL),
    ]
    return opener


def fetch(opener, url, data=None, retries=3):
    for attempt in range(retries):
        try:
            if data is not None:
                body = urllib.parse.urlencode(data).encode()
                req = urllib.request.Request(url, data=body, method="POST")
            else:
                req = urllib.request.Request(url)
            with opener.open(req, timeout=60) as resp:
                return resp.read().decode("utf-8", "replace")
        except Exception as e:
            if attempt < retries - 1:
                wait = 5 * (2 ** attempt)
                print(f"  [retry] {e}; sleeping {wait}s", file=sys.stderr, flush=True)
                time.sleep(wait)
            else:
                raise


def parse_results_page(html):
    soup = BeautifulSoup(html, "html.parser")
    m = re.search(r"Rasta žodžių:\s*(\d+)", html)
    total = int(m.group(1)) if m else None

    entries = []
    seen = set()
    for a in soup.find_all("a", href=True):
        href = a["href"]
        mm = re.search(r"id=(\d+)", href)
        if not mm or "paieska" not in href:
            continue
        entry_id = int(mm.group(1))
        if entry_id in seen:
            continue
        seen.add(entry_id)
        lemma = a.get_text(strip=True)
        # normalize URL to absolute
        if href.startswith("/"):
            url = BASE + href
        elif href.startswith("http"):
            url = href
        else:
            url = BASE + "/" + href
        entries.append({"id": entry_id, "lemma": lemma, "url": url})

    pages = set()
    for a in soup.find_all("a", href=True):
        mm = re.search(r"/zodynas/(?:issami-)?paieska/(\d+)$", a["href"])
        if mm:
            pages.add(int(mm.group(1)))
    return total, entries, sorted(pages)


def enumerate_category(opener, name, form_data, state, wordlist_by_id, test=False):
    cat_state = state.setdefault("categories", {}).setdefault(name, {"done_pages": []})
    done_pages = set(cat_state.get("done_pages", []))

    if 1 not in done_pages:
        print(f"[{name}] POST search...", file=sys.stderr, flush=True)
        html = fetch(opener, SEARCH_URL, data=form_data)
        total, entries, pages = parse_results_page(html)
        _ingest(entries, name, wordlist_by_id)
        done_pages.add(1)
        cat_state["done_pages"] = sorted(done_pages)
        cat_state["total_reported"] = total
        cat_state["pages_seen"] = pages
        save_json(STATE_FILE, state)
        save_wordlist(wordlist_by_id)
        print(f"[{name}] page 1: {len(entries)} entries, reported total={total}, pages={pages[:5]}{'...' if len(pages)>5 else ''}", file=sys.stderr, flush=True)
        time.sleep(DELAY)
    else:
        pages = cat_state.get("pages_seen", [])
        total = cat_state.get("total_reported")

    # Walk remaining pages discovered so far; pages list grows as we go.
    page = 2
    max_page = max(cat_state.get("pages_seen", [1]))
    while page <= max_page:
        if test and page > 2:
            print(f"[{name}] --test: stopping after page 2", file=sys.stderr)
            break
        if page in done_pages:
            page += 1
            continue
        url = f"{SEARCH_URL}{page}"
        print(f"[{name}] GET page {page}/{max_page}...", file=sys.stderr, flush=True)
        html = fetch(opener, url)
        total2, entries, pages = parse_results_page(html)
        _ingest(entries, name, wordlist_by_id)
        done_pages.add(page)
        cat_state["done_pages"] = sorted(done_pages)
        if pages:
            cat_state["pages_seen"] = sorted(set(cat_state.get("pages_seen", [])) | set(pages))
            max_page = max(cat_state["pages_seen"])
        if total2 is not None:
            cat_state["total_reported"] = total2
        save_json(STATE_FILE, state)
        save_wordlist(wordlist_by_id)
        print(f"[{name}] page {page}: {len(entries)} entries, cum_ids={len(wordlist_by_id)}", file=sys.stderr, flush=True)
        time.sleep(DELAY)
        page += 1


def _ingest(entries, category, wordlist_by_id):
    for e in entries:
        eid = e["id"]
        if eid not in wordlist_by_id:
            wordlist_by_id[eid] = {
                "id": eid,
                "lemma": e["lemma"],
                "url": f"{BASE}/zodynas/paieska/1?id={eid}",
                "categories": [category],
            }
        else:
            cats = wordlist_by_id[eid].setdefault("categories", [])
            if category not in cats:
                cats.append(category)
            # prefer non-empty lemma
            if not wordlist_by_id[eid].get("lemma") and e.get("lemma"):
                wordlist_by_id[eid]["lemma"] = e["lemma"]


def save_wordlist(wordlist_by_id):
    items = [wordlist_by_id[k] for k in sorted(wordlist_by_id)]
    save_json(WORDLIST_FILE, {"count": len(items), "entries": items})


def run(test=False):
    state = load_json(STATE_FILE, {"categories": {}})
    existing = load_json(WORDLIST_FILE, {"entries": []})
    wordlist_by_id = {e["id"]: e for e in existing.get("entries", [])}

    for name, form_data in CATEGORIES:
        opener = make_opener()
        enumerate_category(opener, name, form_data, state, wordlist_by_id, test=test)

    # summary
    ids = sorted(wordlist_by_id)
    print(f"\nDone. {len(ids)} unique IDs", file=sys.stderr)
    if ids:
        print(f"Range: {ids[0]}..{ids[-1]}", file=sys.stderr)
        missing = [i for i in range(ids[0], ids[-1] + 1) if i not in wordlist_by_id]
        if missing:
            print(f"Gaps ({len(missing)}): {missing[:20]}{'...' if len(missing)>20 else ''}", file=sys.stderr)
        else:
            print("No gaps in ID range.", file=sys.stderr)
    save_wordlist(wordlist_by_id)


def show_status():
    state = load_json(STATE_FILE, {"categories": {}})
    wl = load_json(WORDLIST_FILE, {"entries": []})
    entries = wl.get("entries", [])
    ids = [e["id"] for e in entries]
    print(f"Wordlist: {len(entries)} entries")
    if ids:
        print(f"ID range: {min(ids)}..{max(ids)}")
    for name, cat in state.get("categories", {}).items():
        done = len(cat.get("done_pages", []))
        total = cat.get("total_reported")
        maxp = max(cat.get("pages_seen", [0]))
        print(f"  {name}: {done}/{maxp} pages done, reported total={total}")


if __name__ == "__main__":
    if "--status" in sys.argv:
        show_status()
    elif "--test" in sys.argv:
        run(test=True)
    else:
        run()
