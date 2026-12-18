# Phase 0 — Bestandsaufnahme: twanksta-Wörterbuch

Erstellt für das Review-Gate vor Phase 1 (siehe `ROUNDTRIP_TASK.md`).
Reine Inventur — keine Konvertierung, keine Normalisierung.

## Quelle

- **Kanonisch:** `corpus/parsed/twanksta_entries.json` — **10 751 Einträge**,
  flache JSON-Liste. Erzeugt von `corpus/scripts/twanksta_parse.py` aus:
  - `corpus/raw/twanksta/entries/{word}.{lang}.html` (Suchtreffer je Wort × 6 Sprachen)
  - `corpus/raw/twanksta/forms/{paradigm}_{word}.html` (Paradigmentabelle je Lemma)
  - `corpus/state/twanksta_wordlist.json` (10 454 × `{word, paradigm}`, keine ID)
- Parser-Header: Schema „mirrors prussian_dictionary.json" (Original-Twanksta-JSON).
- Enumeration (`twanksta_enumerate.py`) via Präfix-Suche, `DIALECT="semba"` hartkodiert.

## Feldinventar (N = 10 751)

| Feld | belegt | leer | Typ | Beispiele |
|------|-------:|-----:|-----|-----------|
| `word` | 10 751 | 0 | str | `Adwēnts`, `begalbis`, `kalbītwei` |
| `paradigm` | 9 188 | 1 563 | str | `32`, `136`, `40` — **149 distinct** |
| `gender` | 6 061 | 4 690 | str | `masc` 2514 · `fem` 2691 · `neut` 856 |
| `desc` | 10 720 | 31 | str | `[Advent MK]`, `[Afghanistan Pit]` |
| `ref` | 1 038 | 9 713 | list[str] | `['Galbtwei']`, `['Nidruwīnts']` |
| `derived_from` | 3 432 | 7 319 | list[str] | `['Galban','Begīdis']` |
| `audio` | 186 | 10 565 | str (URL) | `…/upload/audio/autrimps.mp3` |
| `translations` | 10 751 | 0 | dict | s. u. |
| `forms` | 9 186 | 1 565 | dict | s. u. |

`translations`: dict `lang → list[str]`, Codes + Deckung:
`engl` 9738 · `miks` 9401 · `leit` 9279 · `latt` 9307 · `pols` 9366 · `mask` 9414.
Beispiel: `{"engl":["Advent"],"miks":["Advent"],"leit":["adventas"],…,"mask":["адвент"]}`

## `forms` — Inflektion (Substruktur)

`forms` ist POS-abhängig; Sub-Keys und Häufigkeit:

- **Nomen** — `declension` (7272): `list[{gender, cases:[{case, singular, plural}]}]`,
  `case ∈ {Nominative, Genitive, Dative, Accusative}`.
- **Adjektiv** — `comparative`/`superlative` (je 1023): wie declension, aber
  `gender ∈ {m, f, n}` (⚠ **abweichendes Vokabular** ggü. `masc/fem/neut`);
  `adverb` (1023): `{positive, comparative, superlative}` (flache Strings).
- **Verb** — je 1914: `indicative` (`list[{tense, forms:[{pronoun, form}]}]`,
  `tense ∈ {Present, Past, Perfect, Future, Habitual}` — Perfect/Future/Habitual
  periphrastisch), `optative` (**einzelner String**), `imperative`/`subjunctive`
  (`list[{pronoun, form}]`), `participles` (`list[{type, form, full_declension:[…]}]`).
  `pronoun` bündelt P3-Varianten als String `"tāns/tenā/tennan"`.

## Eintrags-Identität (ENTSCHIEDEN: natürlicher Schlüssel)

- **Es gibt keine Quell-ID.** wirdeins ist wort-adressiert; kein `id`-Feld.
- Schlüssel `(word, paradigm, desc)` ist **eindeutig — 0 Kollisionen** über alle
  10 751 Einträge (inkl. aller Homonyme). Der `#n`-Suffix aus der Regel wird für
  die aktuellen Daten **faktisch nie gebraucht**, bleibt aber als Absicherung.

## Homonyme

- **273 Gruppen, 302 Extra-Zeilen** (Wörter mit >1 Eintrag).
- Unterschieden durch `desc` (immer), oft zusätzlich `paradigm`/`gender`/POS.
  Beispiel `krikstjāniskan` (4×): 2× `p35 neut`, 2× ohne Paradigma; Paare trennen
  sich nur über `desc` (u.a. `…drv` vs `…DRV`).
- **Regel:** bleiben eigenständige Einträge, je über den natürlichen Schlüssel;
  NICHT positional zusammenfassen.

## Dialekt

- Corpus enthält **nur `semba`** (Enumerate/Fetch hartkodiert; kein pameddi in `raw/`).
- pameddi ist an der Quelle live, liefert aber **dieselben Lexeme in akzentuierter
  Notation** (`dūsi` → `dū̃sī́`, `embaddusīs` → `ẽmbàdusī̃s`; Tilde/Gravis/Akut),
  kein separates Wortset — und weniger Treffer. Also eine Betonungs-Rendering-
  Variante, kein zweites Lexikon.
- Zusätzlich tragen **359 Einträge einen `DIA`-Marker im `desc`** (z.B.
  `[kalbēken DIA MK]`) — dialektale Annotation inline (bleibt Teil von `desc`).
- **ENTSCHIEDEN:** Roundtrip auf semba-Corpus, nichts gemergt. pameddi-Akzent-
  varianten sind ein separater Anreicherungs-Scrape, nicht Teil dieses Umzugs.

## Artikeltexte

- `corpus/parsed/twanksta_articles/*.md` — **74 Dateien, Markdown** (Fett `**…**`,
  Kursiv `*…*`, Zitatblöcke, Quellensiglen wie `MV 15`). Verknüpfung zu Einträgen
  über Dateiname = Headword (z.B. `abglābti.md`).
- **47 der 74 referenzieren Bilder** (`![…]`, `<img>`, `.jpg/.png/…`) — die Bilder
  liegen aber NICHT lokal vor. Zusätzlich interne Anker-Querverweise
  (`[Patals](#Patals)`) und externe Links (`awizi.twanksta.org`).
- Deutlich weniger als Einträge (74 ≪ 10 751) — separater Objekttyp.
- **Status (User):** Darstellung (Bilder/Crosslinks) in Lexonomy ist eine eigene
  Kopfnuss und OFFEN. Für den Roundtrip: `.md`-Inhalt verbatim erhalten (opaker
  Block je Artikel); Rendering/Bild-Auflösung später.

## Medien

- `audio`: **186 Referenzen**, Muster `https://wirdeins.twanksta.org/upload/audio/<slug>.mp3`.
- **100 % tot** — Stichprobe liefert HTTP 404. **Keine lokalen `.mp3` im Repo** (0).
- **ENTSCHIEDEN (User):** URLs verbatim erhalten — Dateien liegen evtl. woanders
  oder werden nachgeliefert. Als tot markieren, nicht droppen.

## Abgeleitete Felder: `ref` / `derived_from` (KEINE Primärdaten)

Beide werden von `twanksta_parse.py:extract_desc_refs` **aus dem `desc`-HTML
gescraped**, nicht unabhängig erhoben:
- `ref` = `↑`-Links / `↑<lemma>`-Marker → das **Eltern­lemma** (zuverlässig).
- `derived_from` = **Heuristik (Layer 3)**: jedes Token in `[...]`, das zufällig
  auf ein bekanntes Lemma matcht. **Unzuverlässig** — misfired auf belegte
  Originalschreibungen (z.B. `poauginneiti`). NICHT als autoritatives Feld behandeln;
  bei Bedarf sauber aus `desc` neu ableiten, nicht 1:1 übernehmen.

## Belege: die 970 Einträge ohne Übersetzung (Phase-1-Schlüsselfund)

- **970 Einträge** haben leere `translations`. Sie sind **keine eigenständigen
  Lemmata**, sondern **belegte Flexionsformen** eines Eltern­lemmas.
- Struktur: `word` = normalisierte Form; `ref` = Eltern­lemma (959 gesetzt, **911
  lösen auf ein existierendes Lemma auf**); `desc` = `<grammatik> [<originalschreibung> <fundstelle>]`.
- Die `[...]`-Klammer = **Originalschreibung + Fundstelle** (Enchiridion o.ä.),
  weicht in **753/949** vom Headword ab. Grammatik-Kürzel: `sg acc m ps pt pc nom
  dat gen f ip(=Imp) pa pl aj op av cn …`.
- Beispiele: `galbimai` (ref `Galbtwei`) `ps 1 sg m [galbimai 31]`;
  `pagānans` (ref `Pagūns`) `acc sg m [poganans I 11]`.
- **DMLex-Ziel (User):** als `example`/attestierte Form **am Eltern­lemma**
  (`sourceIdentity` = Fundstelle, `sourceElaboration` = Originalschreibung, plus
  grammatischer Tag), NICHT als 970 Headword-Einträge. `DATA_PROVENANCE.md`
  (in `mcp/`) liegt bei `ip` und der Klammer-Deutung falsch — überholt.

## `desc`-Marker (nur reporten, nicht jetzt strukturieren)

Token-Häufigkeit im `desc`: `MK` 4363 · `drv` 2303 · `DRV` 717 · `Nx` 414 ·
`Pit` 396 · `DIA` 359 · vereinzelt `GN`/`pra`/`Ma`. Nur **4** `desc` beginnen mit `*`.
(Vermutlich Quellensiglen/Status/Ableitungsmarker — Strukturierung ist eine spätere Migration.)

## Parser-Verluste HTML → JSON (twanksta_parse.py)

Das JSON ist ein **verlustbehaftetes** Zwischenformat. Ein Roundtrip gegen
`twanksta_entries.json` beweist nur Verlustfreiheit **ab dem Parse**. Konkrete
Verluste/Transformationen zwischen `raw/twanksta/*.html` und JSON:

1. **HTML-Reparatur** (`re.sub(r'</td>\s*</td>', '</td>', html)`): kaputtes Markup
   wird vor dem Parsen verändert.
2. **Paradigma-Suffix-Stripping** (`_strip_paradigm_suffix`): an Formzellen
   angehängte Paradigmennummern werden entfernt (Info verworfen).
3. **Homonym-Übersetzungs-Matching** (`parse_word`): Übersetzungen der
   Nicht-Englisch-Sprachen werden per **erstem `word`-Match** zugeordnet — bei
   Homonymen (gleiches Wort, mehrere Einträge) potenziell **fehlzugeordnet/kollabiert**.
4. **desc-Markup geplättet**: `<a>`-Links → `ref`, `↑` entfernt, Whitespace/Slashes
   normalisiert (`_normalize_slashes`, `strip=True`). Originalstruktur weg.
5. Suchtreffer mit mehreren `<li>` / Dedup über Suchwörter — Zusammenführung.

→ **Konsequenz für die Architektur** (siehe Rückfrage an User): Quelle der
Wahrheit sollte das **Roh-HTML** sein, nicht das JSON. Ein neuer Konverter
HTML → DMLex/NVH umgeht diese eingebackenen Verluste.

## Auffälligkeiten (nur REPORT, kein Fix)

- Genus-Vokabular uneinheitlich: `masc/fem/neut` (declension) vs. `m/f/n` (adj comp/sup).
- `paradigm` leer (1563) ≈ `forms` leer (1565) — Indeklinabel/Partikeln.
- `optative` ist ein Skalar, alle anderen Verbmodi sind Listen.
- `pronoun` kodiert P3-Varianten als Slash-String — bei Rückkonvertierung exakt erhalten.

## Entscheidungen (Review-Gate, User)

1. **Dialekt-Scope:** semba-only. pameddi = separater Anreicherungs-Scrape, nicht Teil.
2. **Tote Audio-Links:** verbatim erhalten, als tot markieren (Dateien evtl. nachgeliefert).
3. **`desc`:** komplett als Legacy-Feld verbatim übernehmen (Strukturierung später).
4. **Genus `m/f/n` vs `masc/fem/neut`:** Parser-Artefakt, KEINE Abweichung in den
   Originaldaten — verbatim aus dem JSON erhalten, nicht vereinheitlichen.

## Noch offen (blockiert Phase 1 NICHT, aber vor Artikel-Migration klären)

- **Artikel-Darstellung (74 .md, 47 mit Bildern):** wie Lexonomy Bilder +
  Crosslinks trägt, ist ungeklärt. Roundtrip erhält `.md` verbatim; Rendering und
  Bildauflösung sind eine spätere, separate Frage.
