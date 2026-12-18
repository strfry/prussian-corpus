# PKEZ (Prūsų kalbos etimologijos žodynas) scrape notes

Source: Vilnius University *Prūsų kalbos paveldo duomenų bazė* (V. Mažiulis,
*Prūsų kalbos etimologijos žodynas*, digital edition).

- Site: https://www.prusistika.flf.vu.lt/
- About: https://www.prusistika.flf.vu.lt/zodynas/apie/
- Simple search: https://www.prusistika.flf.vu.lt/zodynas/paieska/
- Advanced search: https://www.prusistika.flf.vu.lt/zodynas/issami-paieska
- Index (by source/language, not PKEZ headwords): https://www.prusistika.flf.vu.lt/rodykle/

## Site structure (probed 2026-12-15)

### Entry pages

- Entry URL pattern: `/zodynas/paieska/1?id={ID}` (also works as
  `/zodynas/paieska/?id={ID}`; the page-number segment is ignored, `id`
  selects the entry).
- Valid entry pages contain `<div id="article_info">` with:
  - volume/page metadata: `1-ojo leidimo <t>. <pp> psl.` (most entries), or
  - a cross-reference-only entry (`žr.`) with no volume/page (supplement IDs).
- Invalid/missing IDs return HTTP 200 but no real entry body (boilerplate only).
- Cross-references inside entries are links to `/zodynas/paieska/1?id=<id>`.

### Search / enumeration

- Simple search form (`POST /zodynas/paieska/`): fields `zodis_be_zenklu`,
  `search_where` = `word|article|value`, `submit=Ieškoti`. JS renames the text
  field depending on `search_where`. Requires a session cookie; plain GET with
  query params returned the empty form in probe.
- Advanced search form (`POST /zodynas/issami-paieska/`): supports filters
  including `paliudytas` (`1` attested, `0` reconstructed), `skolinys`,
  `kalbos_dalis[]`, morphology/source filters, etc.
- Result pagination is session-bound (PHPSESSID cookie set on GET/POST). After a
  POST search, pages are fetched as `GET /zodynas/issami-paieska/{page}` within
  the same session. Fetching page 2 without the session returns the empty form.
- Reported totals (2026-12-15): attested 2726, reconstructed 219, overlap 9,
  union 2945 IDs. Observed ID range 1..2945 (max valid entry probed: 2945,
  2946 invalid). IDs >~2699 include supplement/cross-reference entries (no
  volume/page).

### Recommended complete-enumeration strategy

1. POST advanced search for `paliudytas=1` and `paliudytas=0` (separately,
   each in its own session), paginate through all result pages, collect IDs.
2. Union the IDs; this yields the authoritative entry ID list + lemmas.
3. (Optional safety net) probe numeric IDs up to max+margin and include any
   valid `article_info` pages not seen in search results.

The `/rodykle/` index is a source-language index, not a PKEZ lemma index.

## Scripts

- `corpus/scripts/pkez_enumerate.py` — enumerate IDs via advanced search.
  - Output: `corpus/state/pkez_wordlist.json`
  - State: `corpus/state/pkez_enumerate_state.json`
- `corpus/scripts/pkez_fetch.py` — download raw entry HTML by ID.
  - Output: `corpus/raw/pkez/entries/{id}.html`
  - State: `corpus/state/pkez_fetch_state.json`
- `corpus/scripts/pkez_parse.py` — parse cached HTML to JSONL.
  - Output: `corpus/parsed/pkez_entries.jsonl` (compact by default: no duplicated HTML; add `--html` to include inner HTML)

All scripts: polite 1s delay, clear User-Agent, resumable/skip-existing,
`--status` and `--test` (small sample).

## Usage

```bash
# enumerate (resumable; ~85 pages total, 1s delay)
python3 corpus/scripts/pkez_enumerate.py
python3 corpus/scripts/pkez_enumerate.py --status

# fetch (resumable; ~2945 entries * 1s ~= 50 min; do NOT run blindly)
python3 corpus/scripts/pkez_fetch.py --test          # 5 entries
python3 corpus/scripts/pkez_fetch.py --range 1 100  # sample range
python3 corpus/scripts/pkez_fetch.py                 # full (after review)
python3 corpus/scripts/pkez_fetch.py --status

# parse
python3 corpus/scripts/pkez_parse.py
python3 corpus/scripts/pkez_parse.py --stats
```

## Parsed record shape

One JSON object per line in `corpus/parsed/pkez_entries.jsonl`:

```json
{
  "id": 1,
  "headword": "ab-",
  "volume": 1,
  "page": "37–38",
  "pos_hint": "praef",
  "source_url": "https://www.prusistika.flf.vu.lt/zodynas/paieska/1?id=1",
  "cross_refs": [{"id": 7, "lemma": "aboros", "url": "..."}],
  "text": "plain-text entry...",
  "html": "<inner HTML of #article_info>"
}
```

Notes: `pos_hint` is a best-effort regex from abbreviations (not authoritative).
`volume/page` are null for supplement/cross-ref entries. `html` preserves the
original markup for later richer extraction.

## Risks / caveats

- Search pagination is session-bound; enumerator keeps one session per category.
- Do not run a full scrape without confirming acceptable load; keep the 1s delay.
- The site returns HTTP 200 for missing IDs; validity is detected from content.
- Some IDs may appear only via one category or as supplement cross-refs; prefer
  union + optional ID-range scan for completeness.
- PKEZ is a scholarly dictionary (copyright/terms not re-checked here); confirm
  reuse terms before redistributing parsed content beyond corpus work.
