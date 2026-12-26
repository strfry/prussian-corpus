#!/usr/bin/env python3
"""Fetch the article images the twanksta snapshot references under /upload/
from the live site into <twanksta_dir>/upload/ (in the data repo, next to the pages).

Usage: twanksta_images.py [<twanksta_dir>]   (default: raw/twanksta)

Scans the snapshot for src/href values pointing at /upload/ (relative or
on wirdeins.twanksta.org), skips /upload/audio/ (all 404), and writes
<twanksta_dir>/upload_status.tsv: path, HTTP status, bytes, sha256. Files that
cannot be fetched are listed with their status and not stored. Existing files
are kept, so a rerun only fetches new references and retries missing ones.
"""
import hashlib
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://wirdeins.twanksta.org"
REF = re.compile(r"""(?:src|href)=['"](?:https?://wirdeins\.twanksta\.org)?(/upload/[^'"]+)['"]""")


def paths(snapshot):
    found = set()
    for sub in ("entries", "forms"):
        for root, _, files in os.walk(os.path.join(snapshot, sub)):
            for f in files:
                if f.endswith(".html"):
                    found.update(REF.findall(open(os.path.join(root, f), encoding="utf-8").read()))
    return sorted(p for p in found if not p.startswith("/upload/audio/"))


def fetch(path):
    url = BASE + urllib.parse.quote(urllib.parse.unquote(path))
    req = urllib.request.Request(url, headers={"User-Agent": "prussian-corpus (ai@strfry.org)"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            ctype = r.headers.get("Content-Type", "")
            body = r.read()
            if not ctype.startswith("image/"):
                return f"200 {ctype}", None
            return "200", body
    except urllib.error.HTTPError as e:
        return str(e.code), None
    except (urllib.error.URLError, TimeoutError) as e:
        return f"error {e}", None


def main():
    snapshot = sys.argv[1] if len(sys.argv) > 1 else "raw/twanksta"
    out = os.path.join(snapshot, "upload")
    os.makedirs(out, exist_ok=True)
    rows = []
    for p in paths(snapshot):
        name = urllib.parse.unquote(p[len("/upload/"):])
        if "/" in name or name in ("", ".", ".."):
            sys.exit(f"unexpected path {p}")
        dest = os.path.join(out, name)
        if os.path.exists(dest):
            status = "200"
        else:
            status, body = fetch(p)
            if body is not None:
                open(dest, "wb").write(body)
            time.sleep(0.5)
        if os.path.exists(dest):
            data = open(dest, "rb").read()
            rows.append((name, status, str(len(data)), hashlib.sha256(data).hexdigest()))
        else:
            rows.append((name, status, "", ""))
    with open(os.path.join(snapshot, "upload_status.tsv"), "w", encoding="utf-8") as f:
        f.write(f"# every image path the snapshot references under {BASE}/upload/; a row without a file is unavailable\n"
                "# path\tstatus\tbytes\tsha256\n")
        for r in rows:
            f.write("\t".join(r) + "\n")
    ok = sum(1 for r in rows if r[3])
    print(f"{ok} of {len(rows)} images present")


if __name__ == "__main__":
    main()
