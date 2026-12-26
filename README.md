# prussian-corpus

Archiv der Rohdaten für die Rekonstruktion des Altpreußischen. Enthält Scraping-Skripte
und State-Dateien; die Rohdaten selbst (`raw/`) sind nicht im Repository und werden über
GitHub Releases verteilt.

## Quellen

### wirdeins.twanksta.org

Elektronisches Altpreußisches Wörterbuch (Sambischer Dialekt). Betrieben von Rantawa.org.

Scraping-Methode:
- Phase 1 (`twanksta_enumerate.py`): Rekursive Präfix-Suche (`/search/?s={prefix}&language=engl&dia=semba`), 2-Buchstaben-Basis mit Unterteilung bei ≥30 Treffern.
- Phase 2 (`twanksta_fetch.py`): Pro Wort alle 6 Sprachversionen (`engl`, `miks`, `leit`, `latt`, `pols`, `mask`) und Paradigmentabellen (`POST /more/`). Die Such-Antworten enthalten bereits inline Artikel-Inhalte (`<div class="descripcio">`) und die Paradigmentabellen enthalten Partizip-Deklinationstabellen als `spoiler-body2`-Divs.

Gespeichert:
- `raw/twanksta/entries/{word}/{lang}.html` — Such-Antwort pro Wort und Sprache
- `raw/twanksta/forms/{num}_{word}.html` — Paradigmentabelle pro Lemma
- `raw/twanksta/upload/{file}` — Artikelbilder, auf die die Seiten unter `/upload/` verweisen
  (`twanksta_images.py`; Audio unter `/upload/audio/` ist durchweg 404 und fehlt).
  `raw/twanksta/upload_status.tsv` nennt jeden Verweis mit HTTP-Status, Größe und sha256;
  ein Verweis ohne Datei ist nicht abrufbar.
- `raw/twanksta/parent_link_candidates.tsv` — Kandidaten-Eltern für jeden ↑-Link, der keinen
  Eintrag nennt (`twanksta_parent_candidates.py`, mit Live-Suche; einmalig gebaut, 2026-12-26).
  Beleg zum Prüfen, keine Importeingabe.
- `ids/twanksta_ids.tsv` (in diesem Repo) — eingefrorene Eintrags-IDs, append-only.

wirdeins-ng setzt direkt darauf auf: es liest `../wirdeins/twanksta` und
`../corpus/ids/twanksta_ids.tsv` in der Binder-Struktur, an den Ständen, die sein `DATA.md` pinnt.

Nächtlicher Abgleich (`twanksta_nightly.py`, Cron-Wrapper `twanksta_nightly.sh`):
`raw/twanksta` ist ein Symlink auf `../../wirdeins/twanksta` im Daten-Repo
[wirdeins](https://github.com/strfry/wirdeins). Jede Nacht läuft ein
Präfix-Sweep über den ganzen Wortschatz in allen 6 Sprachen nacheinander, der auch
neue Lemmata findet. Geänderte oder
neue Lemmata werden in allen Sprachen samt Formtabelle neu geholt, das Ergebnis wird
committet. `git log -p` im Daten-Repo ist damit das Änderungsprotokoll. Zustand
(Wortliste, Löschkandidaten) liegt in `raw/twanksta/state/`.
Im selben Commit landen die Rohdaten auch als NVH: `raw/twanksta/nvh/full.nvh`
(`twanksta_to_dmlex.py`, jede belegte Form) und `raw/twanksta/nvh/lean.nvh`
(fst-Kompressor, nur was die Paradigmentabelle nicht selbst erzeugt; braucht
den fst-Checkout, Pfad über `TWANKSTA_FST`). `state/nvh.json` nennt die corpus-/fst-Stände,
aus denen beide stammen, denn auch eine Codeänderung allein verändert sie.
Neu verwiesene Artikelbilder holt derselbe Lauf nach `upload/`.

Verhalten der Seite, auf dem das beruht (gemessen 2026-10-28): Antworten sind
byte-deterministisch; `%`/`_` werden als SQL-LIKE durchgereicht; die Präfix-Stufe
liefert höchstens 10 Lemmata (daher Split ab 10 Präfix-Treffern, ≈15 000 Requests
für den vollen Sweep); Einzel-Abfragen liefern fast nur das Lemma selbst und
entdecken keine neuen Lemmata. Es gibt kein Änderungssignal (keine aktuelle Sitemap,
kein ETag/Last-Modified). Formtabellen werden aus den Stämmen generiert und daher nur
bei geänderten Lemmata neu geholt.

### prusaspira.org

Inflektionstabellen für altpreußische Wörter (prusaspira.org/wirdeins). Betrieben von
der prusaspira-Gemeinschaft.

Scraping-Methode (`prusaspira_fetch.py`): Pro Buchstabe des altpreußischen Alphabets
wird `GET /wirdeins?wirds={letter}&akc=Iz&tap=W&bila=1` abgerufen. Jede Antwort enthält
**alle** Einträge mit diesem Anfangsbuchstaben inklusive Deklinationstabellen — keine
Einzelwort-Abfrage nötig. Rate: 1 Anfrage / 2 Sekunden.

Komparativ-/Superlativ-Volldeklinationen (sowie Verb-Partizipien) stehen in den
Buchstabenseiten nur als Stichwort-Link (`ens_str(...)`) und lassen sich über einen
`string=`-Formularaufruf einzeln nachladen. Mechanik und Parameter:
[docs/prusaspira_string_endpoint.md](docs/prusaspira_string_endpoint.md).

Gespeichert:
- `raw/prusaspira/by_letter/{letter}.html` — alle Einträge pro Anfangsbuchstabe

### YouTube: @prusiskataliwidasna, @etbundaprusa7201

YouTube-Kanäle mit altpreußischen Untertiteln (unter einer englischen YouTube-Sprache
abgelegt, da YouTube kein Altpreußisch unterstützt):
- `@prusiskataliwidasna`: 380+ Videos, Spur `en`
- `@etbundaprusa7201`: 29 Videos, davon 13 mit Spur `en-GB`; Zeilen der Form
  `prußisch // englisch`, die `youtube_parse.py` in Text und Übersetzung aufteilt.
  `wort*` heißt: im Video falsch gesagt, im Untertitel korrigiert. `youtube_dedup.py`
  entfernt das `*` in `text_clean`.

Scraping-Methode (`youtube_fetch.sh`): `make youtube-fetch` schreibt die Videolisten
aller Kanäle in die `playlist`-Datei; pro Video lädt `yt-dlp --write-subs` die
Untertitel als SRT herunter.

Gespeichert:
- `raw/youtube/subs/{video_id}.{lang}.srt` — Untertitel pro Video

## Verwendung

```bash
# Vollständiges Scraping (bei Abbruch fortsetzbar)
make enumerate    # Phase 1: Wortliste aufbauen
make fetch        # Phase 2: Twanksta HTML cachen (Stunden)
make prusaspira   # Prusaspira HTML cachen (Stunden)
make youtube-fetch # YouTube-Untertitel aller Kanäle

# Fortschritt
make status

# Release erstellen und auf GitHub hochladen
make release
```

## Releases herunterladen

Jedes Release enthält fünf Artefakte:
- `twanksta_entries.json` — Wörterbuch Twanksta (strukturiert)
- `prusaspira_entries.json` — Wörterbuch Prusaspira (strukturiert)
- `twanksta.nvh` — fette Twanksta-NVH (jede attestierte Zelle; Eingabe des fst-Kompressors)
- `prusaspira.nvh` — fette Prusaspira-NVH
- `prussian_corpus_*.tar.zst` — Artikeltexte und weitere Korpusdaten (ohne NVHs)

```bash
# Alles herunterladen
gh release download v2026-06-20 --repo strfry/prussian-corpus
tar --zstd -xf prussian_corpus_v2026-06-20.tar.zst

# Nur die Wörterbücher
gh release download v2026-06-20 --repo strfry/prussian-corpus --pattern "*.json"

# Nur die fetten NVHs
gh release download v2026-06-20 --repo strfry/prussian-corpus --pattern "*.nvh"
```

## Struktur

```
prussian-corpus/
├── scripts/
│   ├── twanksta_enumerate.py   # Phase 1: Wortliste
│   ├── twanksta_fetch.py       # Phase 2: HTML-Cache
│   ├── prusaspira_fetch.py     # Prusaspira HTML-Cache
│   └── youtube_fetch.sh        # YouTube-Untertitel-Cache
├── state/                      # Scraping-Fortschritt (in Git)
│   ├── twanksta_wordlist.json  # 10.698+ Lemmata
│   ├── enumerate_state.json    # Fortschritt Phase 1
│   ├── fetch_state.json        # Fortschritt Phase 2
│   └── prusaspira_state.json   # Prusaspira-Fortschritt
├── raw/                        # Rohdaten (.gitignore)
│   ├── twanksta/
│   │   ├── entries/            # {word}/{lang}.html
│   │   └── forms/              # {num}_{word}.html
│   ├── prusaspira/
│   │   └── by_letter/          # {letter}.html (alle Einträge je Anfangsbuchstabe)
│   └── youtube/
│       └── subs/               # {video_id}.en.srt (Untertitel)
└── Makefile
```
