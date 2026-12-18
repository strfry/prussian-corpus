# Aufgabe: twanksta-Wörterbuch → Lexonomy (DMLex), informationsvollständig

## Ziel (revidiert)
Migration des Neupreußisch-Wörterbuchs (wirdeins.twanksta.org, Twanksta-Standard)
in die DMLex-basierte Lexonomy. Ziel ist **Informationsvollständigkeit** — kein
Informationsverlust — bei **standardkonformer** DMLex-Abbildung. NICHT
byte-treue Bewahrung der twanksta-Repräsentation.

**Quelle der Wahrheit = Roh-HTML** (`corpus/raw/twanksta/entries|forms/*.html`).
Das geparste `corpus/parsed/twanksta_entries.json` ist ein **verlustbehaftetes**
Zwischenformat (siehe `INVENTORY.md` §Parser-Verluste) und wird NICHT als Quelle
verwendet — höchstens als Sanity-/Migrations-Diff. Der neue Konverter parst
**direkt HTML → DMLex** und portiert dazu die HTML-Logik aus
`corpus/scripts/twanksta_parse.py`, macht aber jede Transformation explizit.

**Sprache/Ort:** Python, in `corpus/` (nah an den `twanksta_*`-Skripten). Der
Go-Code in `dictionary/` ist VERWORFEN (nur `internal/fstclient/queries.go` als
Mapping-Referenz lesbar). Phase 0 ist abgeschlossen: `corpus/INVENTORY.md`.

## Harte Regeln
- **Informationsvollständigkeit:** jede Information aus dem HTML ist entweder auf
  ein DMLex-Objekt gemappt ODER liegt unverändert in unserer **`legacy`-Extension**
  (DMLex-Custom-Extension, u.a. der volle Original-`desc`). Ein Coverage-Check im
  Test erzwingt das — nichts fällt still weg.
- **Standardkonform abbilden:** twanksta-Eigenheiten nach DMLex-Norm überführen
  (z.B. Genus überall `masc/fem/neut`; das Adjektiv-`m/f/n` des Alt-Parsers ist ein
  Artefakt, nicht übernehmen). Die **einzige verbatim-Legacy** ist die
  `legacy`-Extension (Sicherung gegen Verlust) — nicht als Ausrede, Felder dort
  abzuladen, die sauber mappbar sind.
- **Eintrags-Identität:** keine Quell-ID; deterministischer natürlicher Schlüssel
  `(word, paradigm, desc)`, bei Kollision positionaler `#n`-Suffix (im JSON aktuell
  0 Kollisionen). Als DMLex-Entry-ID mitführen, damit Tests exakt zuordnen.
- **Homonyme (273 Gruppen):** bleiben eigenständige Einträge. **Bug beheben:** der
  Alt-Parser ordnet Nicht-Englisch-Übersetzungen per erstem `word`-Match zu und
  kann sie bei Homonymen fehlzuordnen — im HTML→DMLex-Parser korrekt je Eintrag.
- **Belege (970 Einträge ohne Übersetzung):** KEINE eigenen Einträge, sondern
  **attestierte Formen am Eltern­lemma** (aus `ref`/↑): DMLex `example` bzw.
  attestierte `inflectedForm` mit `sourceIdentity` (Fundstelle) +
  `sourceElaboration` (Originalschreibung) + grammatischem Tag. Siehe INVENTORY §Belege.
- **Flexionsformen NICHT importieren:** die Paradigmentabellen werden **nicht** als
  Daten nach Lexonomy geschrieben — Lexonomy speichert Lemma + POS + Klasse +
  Übersetzungen + Belege + Overrides; die Formen erzeugt der FST (M1/M2-Override-
  Kette, `fst/`). Die twanksta-Formen dienen als **Regressions-Gold** für den
  FST-Test, nicht als Import-Payload.
- **`ref`/`derived_from` sind abgeleitet, nicht primär:** `ref`(↑) → saubere DMLex-
  Relation zum Eltern­lemma. `derived_from` (Heuristik, misfired auf Belege) NICHT
  1:1 übernehmen — bei Bedarf sauber neu ableiten.
- **Dialekt:** semba-only (pameddi = Betonungsvariante an der Quelle, out of scope).
- **Audio:** 186 tote URLs verbatim erhalten + als tot markieren (keine lokalen Dateien).
- **Artikel:** 74 `.md` verbatim erhalten (opaker Block/Objekt je Artikel);
  Bild-/Crosslink-Darstellung in Lexonomy ist OFFEN, blockiert den Umzug nicht.
- Große Binärdateien (`corpus/*.tar.zst`, `embeddings/`, `lora/`, `.npy`) nicht
  anfassen, kein git push, kleine thematische Commits.

## Flexionsklasse / Stamm — WARTET AUF FORSCHUNG
Die Abbildung der Paradigmenklasse (eigene Schemafelder vs. Label-Tags `inflClass:X`
vs. Stamm-Modellierung) ist **laufende Forschung**; Ergebnisse kommen in
`corpus/REPORT_A.md` / `REPORT_B.md` / `REPORT_C.md` (existieren noch nicht). Der
Konverter behandelt die Klasse als **offenen, pluggbaren Platzhalter** und
ENTSCHEIDET hier nichts. Bis dahin: `paradigm` (twanksta-Nummer) in der
`legacy`-Extension mitführen, damit nichts verloren geht.

## Phase 0 — ERLEDIGT
`corpus/INVENTORY.md`. Enthält Feldinventar, `forms`-Substruktur, Identität/
Homonyme, Dialekt, Medien, Artikel, `ref`/`derived_from`-Provenienz, die 970 Belege
und die HTML→JSON-Parser-Verluste.

## Phase 1 — Mapping → corpus/MAPPING.md (nächster Schritt)
- Jedes HTML-/Quellfeld → DMLex-Objekt (partOfSpeech, inflectedForm/inflectedTag,
  label, example mit sourceIdentity/sourceElaboration, pronunciation, Relationen,
  Etymologie-Modul …) ODER → `legacy`-Extension. Tabelle: Quellfeld → DMLex-Ziel →
  Begründung → verbatim/normalisiert.
- Belege-Faltung (970 → examples am Eltern­lemma) konkret ausarbeiten.
- Identität (natürlicher Schlüssel) als Entry-ID.
- Status belegt/rekonstruiert/Neologismus → label-Tags (Quelle: `desc`-Marker
  MK/drv/Nx/Pit/… — Vorschlag, Strukturierung darf später verfeinert werden).
- Overrides (korrigierte Formen) → `inflectedForm` + inflectedTag + Label "override".
- Flexionsklasse: nur Platzhalter benennen, NICHT entscheiden (wartet auf REPORT_*).
- Artikel + Medien: Vorschlag, noch nicht konvertieren.
- KEINE Konvertierung in Phase 1. Danach auf Review warten.

## Phase 2 — Konverter (Python, in corpus/)
- forward: **Roh-HTML → Lexonomy-Importformat** (Logik aus `twanksta_parse.py`
  portieren, Verluste 1–5 aus INVENTORY vermeiden).
- backward: Lexonomy-Export → vergleichbare Repräsentation (für den Test).
- Importformat (NVH / DMLex-XML/JSON) der Zielinstanz aus der Fork-Doku in
  `lexonomy/` ermitteln. Unklar → fragen, nicht raten.

## Phase 3 — Tests (pytest)
- **(a) HTML→DMLex-Coverage:** keine HTML-Information wird still verworfen
  (Informationsvollständigkeit; alles ist gemappt oder in `legacy`).
- **(b) Lexonomy Import/Export-Roundtrip:** DMLex → Lexonomy → DMLex verlustfrei
  (die operativ entscheidende Garantie). Kanonisierung (Key-Reihenfolge etc.)
  explizit dokumentieren.
- (c) optional: Diff gegen das alte JSON als Migrations-Sanity-Report (kein Gate).

## Phase 4 — Override-Export nach lexc (integriert mit fst/)
- Aus allen Einträgen `overrides.lexc` erzeugen (`LEXICON Overrides` /
  `Lemma+Tag+Tag:Form # ;`). **Bestehende Kette in `fst/` wiederverwenden**
  (`gen/emit_overrides.py`, `build_fst.py punion`, Makefile) — die Python-Producer-
  Seite ersetzt den verworfenen Go-`cmd/exportov`.
- Tags gegen die Multichar-Symbol-Liste des Core prüfen (kanonisch: die
  `Multichar_Symbols`-Header in `fst/gen/*.lexc`; Superset in `emit_overrides.py`).
  **Unbekannte Tags = harter Fehler.** Doppelpunkte in Lemma/Tag/Form = harter Fehler.
- Build-Artefakt, nicht handgepflegt.
