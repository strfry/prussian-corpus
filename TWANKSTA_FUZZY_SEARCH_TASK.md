# Untersuchung: unscharfe Suche auf wirdeins.twanksta.org

Handoff aus dem fst-Repo (2026-10-18). Offene Frage, keine fertige Aufgabe.

## Beobachtung

Die Suche (`GET /search/?dia=semba&s=…`) findet Schreibungen, die in unseren
Twanksta-Daten (`parsed/twanksta.nvh`, `parsed/twanksta_entries.json`) weder als
Lemma noch als Flexionsform vorkommen. Sie liefert das Twanksta-Lemma mit
anderem Stammvokal:

| Suchbegriff | Treffer (Lemma) | Muster |
|---|---|---|
| zmūi | zmōi | ū ↔ ō |
| mūti | māti | ū ↔ ā |
| mīritun | mēritun | ī ↔ ē |
| īstun | ēstun | ī ↔ ē |
| īda | ēda | ī ↔ ē |
| mukītun | makītun | u ↔ a |
| tīt | tēt | ī ↔ ē |
| šlāit | sklāit | š ↔ sk |
| ābli | wābli | w-Anlaut |

Das sind genau die Schreibungen der Prusaspira-Konvention (und der Tatoeba-Texte).
In Tatoeba machen solche Formen ~58 % der vom FST nicht analysierten Tokens aus
(1654 von 2854; fst `build/prusaspira_eval.md`, Stufe prusaspira).

Teilweise steht die Schreibung in Twankstas Quellenverweisen im `desc`
(`tēt: [tīt 69(19)]`, `ēda: [īdai 75]`, `ēstun: [istwei 105]`) — 271 der 1654
Tokens. Das sind Verweise auf historische Quellenstellen, keine Paradigmenformen.

## Fragen

1. Ist die Unschärfe reine Suchnormalisierung (Vokale/Konsonanten werden vor dem
   Vergleich gefaltet), oder hält Twanksta serverseitig Variantenschreibungen,
   die der Scraper nicht abgreift (eigene Tabelle, Index, anderes Endpoint)?
2. Falls Normalisierung: welche Faltungsregeln genau? Sie wären eine von
   Twanksta selbst stammende Brücke zur Prusaspira-Schreibung — interessant als
   Vorlage für die fst-Stufe `prusaspira` (Branch `claude/prusaspira-stage`).
3. Falls Variantendaten: in `twanksta_fetch.py`/`twanksta_parse.py` mitnehmen
   und in der fetten NVH als Varianten führen.

## Dialekt-Schalter (`dia=pameddi`) und Diakritika

Die Seite hat neben `semba` (Sambian, Grundlage unseres Dumps) den Dialekt
`pameddi` (Pomesanian). Damit liefert Twanksta Schreibungen mit Diakritika,
die im Sambian-Dump nicht vorkommen, z. B. `zmõi` (Suche `s=zmōi`, `[Smoy E 187]`).
In den Korpora tauchen genau solche Zeichen auf und sind dem FST heute unbekannt:
`astõnjai`, `regiõnei` (õ), `giņņautwei` (ņ), `jauķāmans` (ķ).

4. Welche Zeichen/Schreibungen liefert `pameddi` systematisch (Suche und
   `POST /more/` mit `dia=pameddi`)? Ist das ein eigenes Lexikon (Elbinger
   Vokabular) oder eine Umschrift der Sambian-Einträge?
5. Lohnt sich ein zweiter Dump mit `dia=pameddi`? Ziel auf fst-Seite: die
   Diakritika als echte Abbildung in einer Norm-Stufe, damit sie im FST-Alphabet
   stehen (heute fängt `fst_lookup` sie nur ab, damit pyhfst nicht das Präfix
   analysiert).

## Vorgehen (Vorschlag)

- Gezielte Suchanfragen mit systematisch variierten Vokalen an bekannten Lemmata
  (max. 1 Request/s): welche Faltungen greifen, welche nicht?
- Roh-HTML der Suchtreffer prüfen, ob dort Hinweise auf die gematchte Variante
  stehen.
- Einen Teil der 1654 Tatoeba-Tokens durch die Suche schicken und die Treffer
  quantifizieren.
