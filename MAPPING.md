# Phase 1 — Mapping twanksta → DMLex (corpus/MAPPING.md)

**Status:** Nur Mapping — KEINE Konvertierung, kein Code (Regeln: `ROUNDTRIP_TASK.md`).
**Quelle der Wahrheit:** Roh-HTML (`raw/twanksta/entries/{word}/{lang}.html`,
`raw/twanksta/forms/{paradigm}_{word}.html`). Das JSON (`parsed/twanksta_entries.json`)
dient nur als numerisches Gegenstück (Proxy-Zahlen, s. u.) und als Migrations-Diff
(Phase 3c) — nie als Quelle.
**DMLex-Referenz:** OASIS **DMLex v1.0** (Standard, 29. April 2025),
`docs.oasis-open.org/lexidma/dmlex/v1.0/`. Alle Objekt-/Property-Namen unten sind
daraus wörtlich entnommen (Kapitel-Nachweis je Zeile). Wo DMLex kein Objekt hat, steht
das explizit da — nichts ist erfunden.

## 0. Implementierte DMLex-Module + unsere `legacy`-Extension

| Modul | benutzt? | wofür |
|---|---|---|
| **Core** (§3) | ja | entry, partOfSpeech, sense, definition, label, pronunciation, inflectedForm, example |
| **Crosslingual** (§4.1) | ja | translationLanguage, headwordTranslation (6 Sprachen) |
| **Controlled Values** (§4.2) | ja | partOfSpeechTags, inflectedFormTags, labelTags, labelTypeTags |
| **Linking** (§4.3) | ja | relation, member, relationType, memberType (↑-Referenzen, Varianten) |
| **Annotation** (§4.4) | nein (derzeit) | headwordMarker/collocateMarker etc. — später für Beispiel-Sätze aus Artikeln |
| **Etymology** (§4.5) | nein (derzeit) | etymology/etymon/etymonUnit — Kandidat für spätere Strukturierung der `drv`-Marker; heute `legacy` |

**`legacy`-Extension (unsere Custom-Extension):** erlaubt nach DMLex §2 (Conformance):
> „DMLex Instances MAY contain custom extensions, provided that those extensions do not
> provide features or parts of features that are provided by the DMLex Core or any of
> the DMLex Modules. Extensions MUST be serialized in a way conformant and compatible
> with the pertaining DMLex Serialization Specifications.“

D. h.: `legacy` ist der **einzige** verbatim-Rettungsanker und darf **nichts** enthalten,
was Core/Module sauber abbilden (Doppelung = Konformenz-Verstoß). Konkrete
Serialisierungsform (NVH-Subknoten `legacy:` vs. JSON-Member `legacy` pro Objekt) ist
Phase-2-Frage (Importformat der Zielinstanz; Fork-Doku liegt nicht in `lexonomy/` —
fragen, nicht raten).

---

## 1. Ressource-Ebene (`lexicographicResource`, §3.3, §4.1.1, §4.2.1)

| Quelle | DMLex-Ziel | Begründung | verbatim/normalisiert |
|---|---|---|---|
| — | `title` | Ressource-Metadatum | Vorschlag: „wirdeins.twanksta.org — Neupreußisches Wörterbuch (semba)“ |
| Site-URL | `uri` | Basis für Fragment-IDs (§3.2.1) | normalisiert: `https://wirdeins.twanksta.org` |
| Dictionary-Sprache (Neupreußisch, Sambisch) | `langCode` | Kopf-Sprache der Headwords | Vorschlag `prg` (ISO 639-3, der einzige Preußen-Code). **Offen:** BCP-47-Feinheit (`prg-x-semba`?) — s. Offene Frage 5 |
| 6 Site-Sprachversionen `engl/miks/leit/latt/pols/mask` | `translationLanguage.langCode` × 6 (§4.1.2), Reihenfolge = Site-Reihenfolge | Crosslingual-Modul | normalisierte IETF-Codes: `en, de, lt, lv, pl, ru` (Abbildung identisch zum Alt-`langMap` in `dictionary/cmd/migrate/main.go`; `miks`=de verifiziert an Rohdaten) |
| — | Registrierungen (§4.2): `partOfSpeechTags`, `inflectedFormTags`, `labelTags` + `labelTypeTags` | kontrollierte Werte deklarieren + via `sameAs` nach außen mappbar | s. §2/§5/§6 unten (Tag-Inventare) |

Kein `definitionTypeTags`/`transcriptionSchemeTags` (wir haben keine Definitionen bzw.
Transkriptionen). `sourceIdentityTags` bewusst **nicht** registriert — unsere Fundstellen
(„31“, „I 11“, „99(8)“ …) sind freie Einzeltoken, keine geschlossene Werteliste (§3.12:
Registrierung ist optional; nachholen, falls die Fundstellen später kanonisiert werden).

---

## 2. Haupttabelle: HTML-Datum → DMLex-Objekt

Pro Suchseite liefert jedes `<li>` einen logischen Eintrag (Homonyme = eigene `<li>`,
bleiben eigene Einträge; Dedup über den natürlichen Schlüssel wie im Alt-Parser —
stabil: Wortliste-Reihenfolge, dann `<li>`-Reihenfolge). Zahlen in Klammern sind
JSON-Proxy-Zählungen (Phase 2 zählt aus HTML neu).

| # | Quelle (HTML) | DMLex-Ziel | Begründung | verbatim/normalisiert |
|---|---|---|---|---|
| 1 | `<span class='word'>` | `entry.headword` (§3.4, REQUIRED) | Headword | **verbatim** (inkl. Groß-/Kleinschreibung wie `Adwēnts`; keine Unicode-Normalisierung — als dokumentierte Nicht-Operation) |
| 2 | natürlicher Schlüssel `(word, paradigm, desc)` | `entry.id` (§5.2.2.2 „Members if implementing the Linking Module: id“) | keine Quell-ID existiert; Schlüssel ist über 10 751 Einträge eindeutig (0 Kollisionen, INVENTORY §Eintrags-Identität) | **normalisiert:** deterministische injektive Kodierung `word\|paradigm\|desc` (in Komponenten `\|` und Zeilenumbrüche percent-escaped; exakte Escaping-Regel Phase 2). Positioneller `#n`-Suffix nur bei Kollision (aktuell 0, bleibt als Absicherung) |
| 3 | Homonym-Gruppen (273 Gruppen / 302 Extra-Zeilen im JSON) | bleiben **eigenständige** `entry`-Objekte (Regel) + Vorschlag: `entry.homographNumber` (§3.4) = 1-basierter Index je Gleich-Headword-Gruppe, nur wenn Gruppe > 1, aus stabiler Quellordnung | Anzeige-Ordnung „headword primär, homographNumber sekundär“ ist DMLex-Konvention (§3.4 Note); echter Schlüssel bleibt `entry.id` | normalisiert (nach Faltung neu berechnen — Zählung ändert sich) |
| 4 | `<span class='numb'>` (Paradigma-Nummer; 9 188/10 751 besetzt, 148 Werte: `0n`, `1`…`143`, `102a` …) | **`paradigm`** — eigenes top-level-Feld am `entry` (DMLex hat kein Flexionsklassen-Objekt; das `legacy`-Feld `paradigm` ist **entfallen**) | Flexions**klasse**-Abbildung ist laufende Forschung (REPORT_A/B/C, existieren nicht) — **hier wird NICHTS entschieden**: kein `inflectedForm`, kein `label`, kein `inflClass`-Feld. Nur verbatim mitführen (Regel) | **verbatim** (String wie „32“/„0n“/„102a“) |
| 5 | `<span class="gend">` (nur Nomen: masc 2514 · fem 2691 · neut 856) | **eigenes Entry-Feld `gender: masc/fem/neut`** (Custom-Extension neben `pos`, voll ausgeschrieben) | **Bewusste Abweichung** vom DMLex-§3.5-Comment („combine them with the part of speech into a single part-of-speech tag“): das Genus wird **getrennt** geführt (`pos: noun` + `gender: masc`), weil (a) das FST-Modell das Genus beim Nomen als **Entry-Fakt** behandelt und nicht in den Slot emittiert (`fst/gen/generator.py:slot_tag()`: „Genus steht beim Nomen nicht im Slot“) und (b) `partOfSpeechTags` so eine saubere POS-Menge `noun/adj/verb` bleibt. Gekürzt wird **nur die Slot-Key**-Komponente (`msc/fem/neu`). Das `m/f/n` des Alt-JSON ist Parser-Artefakt (`gender_th[0].lower()`) — im Roh-HTML stehen durchweg `masc/fem/neut` (verifiziert an `forms/27_begalbis.html` u. a.), also **nicht** übernehmen | normalisiert: `masc/fem/neut` aus dem Roh-Genus, Case unverändert (kein Genus → **kein** `gender`-Feld) |
| 6 | Shape der Paradigmen-Formtabelle (`forms/{p}_{word}.html`: h3-Stimmungs-Sektionen → Verb; `spoiler-body2`-Vergleichstabellen → Adjektiv; einzelne `table#subst` → Nomen; keine Tabelle → indeklinabel) | `entry.partOfSpeech.tag` (§3.5): `verb`, `adj`, `noun` (+ eigenes `gender`-Feld, Zeile 5), `noun` (Deklination ohne Genus, 188 Fälle: Pronomina/Pluraliatantum wie `as`, `abbai`) bzw. **kein** `partOfSpeech` bei fehlenden Formtabellen (1 565) | POS ist im twanksta-HTML nirgends eigenes Feld; Ableitung aus dem Formtabellen-Shape ist die portierte Logik der Referenz-Implementierung (`dictionary/cmd/migrate/main.go:derivePOS`). Vorläufig bis REPORT_* die autoritative Klassen→POS-Tabelle liefert. Mögliche Verfeinerung: POS-Sigle am desc-Anfang (`av`, `cn`, `op`, `pa`, `aj` …) für die 1 565 Indeklinablen — **Vorschlag, nicht entschieden** (Offene Frage 4) | normalisiert (abgeleitet); POS-Tag **bar** (`noun`/`adj`/`verb`), Roh-Genus nie aus Alt-JSON |
| 7 | `<span class='desc'>` — **kompletter innerer HTML-Code** (inkl. `↑`, `<a href>`-Links, Grammatik-Tokens, `[...]`, `*`-Präfix) | **`legacy.desc`** an jedem Zielobjekt, das aus diesem `<li>` entsteht (am `entry`, bzw. am gefalteten `example`, s. §3) | Review-Gate-Entscheidung 3: desc komplett verbatim als Legacy-Feld (Strukturierung später); ist der Rückgrat-Anker für Coverage-Test (3a) und Rückwärts-Roundtrip | **verbatim** (inneres HTML des Spans, byte-genau) |
| 8 | `↑ <a href="#X">Y</a>` bzw. `↑Y` im desc (= Eltern-/Zielllemma; JSON: `ref` bei 1 038 Einträgen, ≤ 2 Werte) | für **beibehaltene** Einträge: Linking-Module-`relation` zum aufgelösten Ziel-`entry` (§4.3; Design s. §4). Für **gefaltete Belege** (970-Regel): keine Relation — die Faltung ans Elternlemma IST die Zuordnung (Beleg wird `example` am Eltern-Sense) | `↑` ist im DMLex kein Text-Datum, sondern eine Relation; verbatim-Rest lebt in Zeile 7 | normalisiert: Relations-Objekt mit `member.ref` auf `entry.id` (Auflösungskette §4); unaufgelöste Ziele verbleiben nur in Zeile 7 + Review-Label |
| 9 | `[...]`-Klammer im desc = Originalschreibung + Fundstelle (+ Siglen). 10 670/10 751 Einträge mit Klammer; 2 533 davon mit ortsartigem Fundstellen-Token (`31`, `I 11`, `99(8)`, `II 13(18)` …); 8 137 nur Schreibung+Siglen (`[Advent MK]`) | **`example`** (§3.12) am (einzigen impliziten) `sense` — **wenn eine Fundstelle vorhanden ist**: für beibehaltene Entries mit Fundstelle (1 612) und für gefaltete Belege (S1, Feld-Design §3.2 — dort auch der Klammer-ohne-Fundstelle-Fall). Klammern **ohne** Fundstelle bei beibehaltenen Entries: nur Zeile 7 + Zeile 10 (Strukturierung später, Entscheidung 3) | Fundstellen-Attestierung ist genau das DMLex-`example`-Muster (text + `sourceIdentity` + `sourceElaboration`); eine Klammer ohne Fundstelle ist eine bloße Schreibungs-/Siglen-Notiz ohne saubere DMLex-Heimat jenseits von example → legacy, bis die Strukturierung beschlossen ist (Offene Frage 3) | zerlegt (deterministisch, s. §3.2); Klammer-Rohstring zusätzlich verbatim in Zeile 7 |
| 10 | Siglen-Tokens im desc: `MK` 4363 · `drv` 2303 · `DRV` 717 · `Nx` 414 · `Pit` 396 · `DIA` 359 · vereinzelt `GN`/`pra`/`Ma`/`GlN`/`E`/`VM`/`Kr`/`alt`/`VT`/`Gr`/`DK`/`ON`/`MBS`/`BPT` … | `entry.label` (§3.9; JSON: string-Eintrag in `labels`), Tag = **Sigle verbatim**; registriert in `labelTags` (§4.2) mit `typeTag: "twankstaSigle"` und Beschreibung „Sigle aus twanksta-desc; Semantik unbelegt, Strukturierung später“ | ROUNDTRIP_TASK Phase 1 verlangt Label-Tags aus den desc-Markern als **Vorschlag**; da die Siglen-Bedeutungen (belegt/rekonstruiert/Neologismus/Toponym/…) **nicht autoritativ dokumentiert** sind, werden KEINE Semantik-Namen erfunden, sondern verbatim Tags + spätere Verfeinerung (labelTag-Beschreibungen/-sameAs nachziehen) | **verbatim** (Token wie „MK“, „drv“ — Case bleibt erhalten: `drv`≠`DRV` sind verschiedene Tags) |
| 11 | `*`-Präfix am desc (4 Fälle: `krauwiks` u. a.) | nur `legacy.desc` (Zeile 7) | Bedeutung unbelegt; nichts erfinden | **verbatim** |
| 12 | `<span class="translat">` → `<span class='translation-child'>` (mit `translation-number` 1…n) je Sprache in `entries/{word}/{lang}.html` | `sense.headwordTranslation` (§4.1.4; ×6 mit `langCode`) am **einen impliziten Sense** je Entry (twanksta hat keine Sense-Unterteilung; `sense` ohne `definition`/`indicator` ist DMLex-konform, §3.4 Note „zero senses“ / §3.7). `translation-number` → `listingOrder` (implizit über Array-Position) | Übersetzungen sind im Crosslingual-Modul zwingend Sense-Kinder (headwordTranslation ist nur Property von sense); Ordnung der Source-Nummerierung erhalten | **verbatim** (Text wie „счеты  (абак)“ byte-genau; nur äußere Whitespace-Stripps wie im HTML-Zelleninhalt, dokumentiert) |
| 13 | **Homonym-Übersetzungs-Bug** (Alt-Parser `twanksta_parse.py:parse_word` ordnet Nicht-Englisch-Übersetzungen per **erstem** `word`-Match zu → bei Homonymen fehlzugeordnet/verloren) | — (Phase-2-Fix, hier nur notiert) | Beweis `krikstjāniskan`: in `miks/leit/pols.html` haben **beide** Lemma-`<li>` eigene Übersetzungen („Christentum“/„krikščionybė“/„chrześcijaństwo“), im JSON fehlen alle Nicht-Englischen | Phase 2: je `<li>` über **natürlichen Schlüssel** `(word, numb, desc)` über alle 6 Sprachdateien matchen, nicht erstes Wort-Vorkommen |
| 14 | `<audio src='/upload/audio/<slug>.mp3'>` (186 Einträge; Stichprobe 100 % HTTP 404, keine lokalen Dateien) | `entry.pronunciation.soundFile` (§3.10: „An IRI pointing to a file which contains a sound recording“) + `pronunciation.labels: ["deadAudio"]` (Custom-labelTag, s. §6) | Aussprache-Datei ist exakt der DMLex-Zweck; URLs verbatim erhalten + als tot markiert (Regel: Dateien evtl. nachgeliefert) | normalisiert zu absoluter URL `https://wirdeins.twanksta.org` + `src` **verbatim** (Pfad unverändert); Kennzeichnung „tot“ via Label, NICHT durch Weglassen/Umformen |
| 15 | JSON-Feld `derived_from` (3 432 Einträge) | **NICHT übernommen** (auch nicht als Relation) | Heuristik (Layer 3, misfired auf Beleg-Schreibungen wie `poauginneiti`); Information ist vollständig aus `legacy.desc` (Klammern) rekonstruierbar → kein Datenverlust; saubere Neuableitung erst bei Bedarf (Regel) | entfällt (Rekonstruktion aus Zeile 7 möglich) |
| 16 | Paradigmen**tabellen** `forms/*.html` (9 039 Dateien): Nominal-Deklinationen, Verb-Modi, Adjektiv-Vergleich, Partizipial-Deklinationen, Adverbien | **NICHT importiert** (bewusste Regel-Ausnahme, kein stiller Verlust): dienen als FST-Regressions-Gold (`fst/`), nicht als Lexonomy-Payload. Nutzung im Converter: nur Shape → POS (Zeile 6) und Overrides (Zeile 17) | Lexonomy speichert Lemma + POS + Klasse + Übersetzungen + Belege + Overrides; Formen erzeugt der FST (M1/M2-Kette). Coverage-Test (3a) muss diese Ausnahme **explizit** deklarieren (Formtabellen-Zellwerte → FST-Gold-Pfad, nicht → DMLex) | entfällt (Ausnahme dokumentiert) |
| 17 | korrigierte Formen (Overrides; existieren noch nicht als Daten — entstünden als FST-Delta/Handkorrektur in Lexonomy; Prototyp im Test-DB: `<override slot="sg.dat">deiwu</override>`) | `entry.inflectedForm` (§3.6) mit `text` = korrigierte Form, `tag` = **kanonisches Slot-Vokabular**, `labels: ["override"]`; `tag`-Inventar registriert in `inflectedFormTags` (§4.2), deckungsgleich mit `fst/gen/generator.py` (`*_SLOTS` + `slot_tag()`) ⇄ `scripts/twanksta_to_dmlex.py` (Phase 4) — **Giella**-Vokabular: Nomen `sg.nom … pl.acc`; Adjektiv `msc.sg.nom … neu.pl.acc`, `comp.<g>.<n>.<c>`, `superl.<g>.<n>.<c>`; Adverb `adv`, `adv.comp`, `adv.superl`; Verb `prs.<pn>`, `prt.<pn>`, `subj.<pn>` (pn ∈ `sg1,sg2,sp3,pl1,pl2`; SP3 = numerus-fusionierte 3. Person), `opt`, `imprt.sg2`, `imprt.pl2`; Partizip `part.prs.act.<g>.<n>.<c>`, `part.prf.act.…`, `part.prf.pss.…` (Genus-Komponente `msc/fem/neu`) | Overrides sind der DMLex-zweckmäßige Ort für Einzel-Formen, die der FST nicht (richtig) erzeugt; Adjektiv-Adverbien sind der bekannte Fall, den die FST-Generation des Adjektivs nicht erreicht → als Override-`inflectedForm` am Adjektiv-Entry | normalisiert (Slot-Tag kanonisch, Surface **verbatim**); nur Daten, die wirklich vorliegen — nichts vorab erfinden |
| 18 | `<div class="descripcio">` (Artikel; **147 nicht-leere Divs auf 133 Wörtern**, 10 Wörter mit >1 = Homonym-Artikel!) | `legacy.article` am zugehörigen `entry` (opaker verbatim-Block, Markdown wie `parsed/twanksta_articles/*.md` via dieselbe `markdownify`-Pipeline; Zuordnung **per `<li>`/Entry**, nicht per Wort) | DMLex hat kein Artikel/Enzyklopädie-Objekt; Definition (§3.8) wäre Strukturierung, die die Regel (opak verbatim) verbietet. Separate Lexonomy-Doctype wäre eine Phase-2-Alternative (Fork-Doku). **Achtung Alt-Daten-Falle:** `parsed/twanksta_articles/` hat nur **74** .md und überschreibt Homonym-Artikel (Dateiname = Wort) — Phase 2 muss aus `raw/` **neu** extrahieren (147 Divs, Entry-Key) | **verbatim** (Markdown-Inhalt unverändert; deterministische HTML→MD-Umwandlung dokumentieren; Rendering/Bilder/Crosslinks OFFEN, s. Offene Frage 8) |
| 19 | `<span class="more">`, `<div class="spoiler-body">` (leer), `<script>`-Blöcke, Tabellen-Chrome | — | UI-Rest, keine lexikalischen Daten | entfällt |

---

## 3. Belege-Faltung konkret (die 970 Einträge ohne Übersetzung)

### 3.1 Klassifikation (Zahlen aus JSON-Proxy; Phase 2 validiert aus HTML)

| Klasse | N | Merkmal | Disposition |
|---|---:|---|---|
| **S1** | 892 | `↑<Elternlemma>` + Grammatik-Tokens + `[Original Fundstelle]`, Eltern-Headword existiert (case-insensitiv) | **falten**: kein eigener Entry; wird `example` am Eltern-`sense` (§3.2) |
| **S2** | 48 | wie S1, aber Eltern-Headword **existiert nicht** (Display-Form wie `Pirmas`/`Madlitun`/`Pagūns`, echte Headwords sind `pirms`/`madlītun`; auch `href`-Anker wie `#pirmas` lösen nicht auf) | **behalten** als skelettischer Entry (DMLex §3.4 Note: Entries mit null Senses sind „work in progress“ bzw. Relations-Anker): `legacy` komplett + `label: "unresolvedParent"`; Phase-2-Auflösungskette (s. u.) + ggf. Re-Scrape; **nicht raten** |
| **S3** | 19 | `↑<Elternlemma>` **ohne** Attestations-Klammer (reine Verweis-Headwords: `bārduks`→`Bārzduks` (mit eigener Paradigma 32 + masc), `pībeli`, `kōmbus`→Phrase-Eintrag `āustas kōmbainan`, …) | **behalten** als skelettischer Entry (A.1.16-Muster „Modelling variants“: Entry + `relation`) — s. §4. **Offen:** Regel-Konflikt „970 → KEINE eigenen Einträge“ vs. DMLex-Norm für Varianten (Offene Frage 1) |
| **S4** | 0 | wie S3, Eltern fehlen | — |
| **S5** | 11 | **kein** `↑` (kein `ref` im JSON): `mi`/`ti` (`encl /As/ dat, acc [Ti MK]` — Eltern in `/X/`-Notation; `as`/`tū` existieren), `krikstjāniskan` (Self-Referenz auf homonymes eigenes Lemma), `jāints`/`jānts` (Eltern in Grammatik-String: `jātwei` existiert, `ēitwei` unklar; beide mit Paradigma 29), 6× `acc [orig Fundstelle]` ohne Elternlink (`prābutiskan`, `kāupiskan`, …) | **behalten** als skelettischer Entry + `legacy` + Einzelfall-Review (elternlose Attestierung; kein Heuristik-Raten). Ausnahme-Vorschlag `mi`→`as`, `ti`→`tū` (`/X/` ist im Quell-Layout eine Eltern-Nennung) — **offen** (Offene Frage 2) |

**Bilanz (JSON-Proxy):** 10 751 Entries − 892 gefaltete (S1) = **9 859 Entries**
nach Migration = 9 781 mit Übersetzung (davon 79 mit `↑` → Relation) + 48 (S2) +
19 (S3) + 11 (S5). Bei den 970 bleibt also nur S1 ohne eigenen Entry (Regel:
Belege = attestierte Formen am Elternlemma); S2/S3/S5 bleiben als skelettische
Entries erhalten, weil either das Elternlemma im Corpus fehlt (S2) oder die
DMLex-Norm für Varianten/Redirects eigene Entries vorsieht (S3) oder kein
Eltern-Link existiert (S5) — Details je Zeile oben + Offene Fragen 1–2.

Zusätzlich 96 Belege, deren Eltern-Wort auf **mehrere** Entries (Homonym-Eltern)
passt → deterministische Auflösung nötig (§3.3).

### 3.2 `example`-Design (S1-Faltung + reguläre Fundstellen-Attestierung, Zeile 9)

Für einen Beleg wie `galbimai` (desc `↑ <a href="#galbtwei">Galbtwei</a> ps 1 sg m
[galbimai 31]`, Eltern-Entry `galbtwei` p85):

```
# am sense des Eltern-Entry "galbtwei":
example: galbimai                       # text (§3.12 REQUIRED) = belegte Form = Beleg-Headword, verbatim
  sourceIdentity: "31"                  # Fundstellen-Token(s) verbatim (§3.12)
  sourceElaboration: "original: galbimai; grammar: ps 1 sg m"   # (§3.12)
  label: attested                       # eigener labelTag (s. §6): „Form-Attestierung, kein Verwendungsbeispiel“
  legacy:                               # Custom-Extension am example
    desc: '↑ <a href="#galbtwei">Galbtwei</a> ps 1 sg m [galbimai 31]'   # inner HTML verbatim
```

- `sourceIdentity`: die ortsartigen Suffix-Tokens der Klammer (Deterministisch-Regel:
  längstes Klammer-Ende aus `NN`, `NN(MM)`, römisch `I/II/… [NN(MM)]` — deckt 921/970
  Beleg-Klammern; Nicht-Konforme (28: nur Siglen wie `[Ti MK]`; plus Mehrfach-Attestes
  wie `billē 53(9) (ps 3), bille 127(2) …`) → **kein** `sourceIdentity`,
  `sourceElaboration` = Klammer-Inhalt **verbatim als Ganzes**; Rohstring bleibt in
  `legacy.desc`).
- `sourceElaboration`: `original: <erster Klammer-Token>; grammar: <desc-Tokens vor der
  Klammer>` (fehlende Teile entfallen; Siglen aus der Klammer-Mitte/Ende → `label`
  statt Fundstelle).
- `text` = Beleg-Headword (die normalisierte Form), Originalschreibung nur in
  `sourceElaboration` — niemals umgekehrt (753/949 Belege weichen in der
  Originalschreibung vom Headword ab).
- **Warum NICHT `inflectedForm` als primäres Ziel:** `inflectedForm` (§3.6) hat nur
  `text/tag/labels/pronunciations` — es gibt **keine** source-Felder (sourceIdentity/
  sourceElaboration existieren nur am `example`, §3.12). Attestierung mit Fundstelle
  ist im DMLex nur als `example` verlustfrei abbildbar. (Ein paralleles `inflectedForm`
  für Belege würde die FST-Formen-Duplikation starten — unterbleibt.)
- Grammatik-Kürzel (`ps`, `pc pt ac`, `ip`, `aj`, `pnl`, `encl` …) werden **nicht
  übersetzt** (Deutung offen — `ip` = Imperativ lt. INVENTORY §Belege;
  `mcp/DATA_PROVENANCE.md` ist zu `ip` und Klammer-Deutung überholt); sie stehen
  verbatim in `sourceElaboration` + `legacy.desc`.
- NVH-Skizze (A.2.2.10): `example`-Knoten, Wert = text, Subknoten `sourceIdentity` /
  `sourceElaboration` / `label` / custom `legacy`.

### 3.3 Eltern-Auflösungskette (Phase 2, deterministisch, kein Raten)

1. exakter Headword-Match (case-insensitiv) — 911/959 Beleg-`ref`s lösen so auf;
   bei Mehrfach-Treffer (96 Fälle): bevorzugt Entries **mit** Übersetzungen (= echte
   Lemmata, nicht selbst Belege), dann stabile Ordnung nach natürlichem Schlüssel
   (`entry.id`-Sortierung) + `label: "ambiguousParent"` am Beispiel zur manuellen
   Prüfung;
2. `href`-Anker aus dem desc-`<a>` (`#galbtwei`) — nur als Zusatzhinweis, **nicht**
   autoritativ (Anker können Nicht-Entry-Slugs sein: `#pirmas` ≠ Entry `pirms`);
3. diakritiken-insensitives Folding (macron-los) als Heuristik-Versuch — nur mit
   eindeutigem Treffer, sonst S2-Disposition;
4. bleibend Unerkannte → S2 (skelettischer Entry + `unresolvedParent`), Report-Liste
   als Test-Fixture; Option Nachscrape der ~48+5 fehlenden Eltern von der Live-Quelle
   (korpus-Vervollständigung, außerhalb dieses Migrations-Schritts — Offene Frage 6).

Für **beibehaltene** Entries mit `↑` (79 übersetzte + S3): dieselbe Kette; Relation
statt Faltung (§4).

---

## 4. `relation`-Design (Linking Module §4.3, A.1.16 „Modelling variants“)

Zwei `relationType`-Registrierungen (Vorschlag, Verfeinerung mit REPORT_*):

```
relationType: attestedFormOf          # Entry ist attestierte (Flexions-)Form eines anderen Lemmas,
  description: belegter Form-Redirect aus twanksta-desc (↑), Entry behält eigene Daten
  scopeRestriction: sameResource
  memberType: entry  role: form    min: 1  max: 1  hint: navigate
  memberType: entry  role: lemma   min: 1  max: 1  hint: embed
relationType: variantOf              # Schreibvarianten-Redirect (A.1.16-Muster: skelettischer Entry + Link)
  description: belegte Schreib-/Lautvariante eines Lemmas (↑ ohne Attestationsdaten)
  scopeRestriction: sameResource
  memberType: entry  role: variant  min: 1  max: 1  hint: navigate
  memberType: entry  role: lemma   min: 1  max: 1  hint: embed
```

- `member.ref` = `entry.id` des Ziels (§5.2.2.2: Entries mit id dürfen id als
  Objektreferenz nutzen — alternativ IRI nach §3.2.1: `<resource.uri>/entry/<id>`).
- Typwahl: desc mit Grammatik/Attestationsanteil (`abbejan` → `Abbai`, desc `dat`) →
  `attestedFormOf`; nackter Redirect ohne weitere Daten (`bārduks`→`Bārzduks`) →
  `variantOf`. Grenzfälle deterministisch dokumentieren (Test-Fixture).
- Die ~79 übersetzten ↑-Träger bekommen **keine** Faltung (sie sind eigene Lemmata),
  sondern nur die Relation; ihr Attestations-Klammeranteil läuft über Zeile 9
  (`example` mit Fundstelle am eigenen Sense).
- `derived_from` erzeugt **keine** Relationen (Zeile 15).

---

## 5. Kontrollierte Werte (Controlled Values Module §4.2)

| Registry | Tags (Vorschlag) |
|---|---|
| `partOfSpeechTags` | `noun`, `adj`, `verb` — je mit `description`; optional `sameAs` auf UD-UPOS (NOUN/ADJ/VERB). **Kein** POS-Tag mit Genus: das Genus ist kein POS-Bestandteil, es steht im eigenen `gender`-Feld (Zeile 5) — Verfeinerung mit REPORT_* (auch: eigene Tags für Pronomina/Indeklinable, sobald Klasse↔POS-Tabelle steht) |
| `inflectedFormTags` | kanonische Giella-Slots wie Zeile 17 (nur `override`-Nutzung; Slot-Key ⇄ FST-Abfragetag: `fst/gen/generator.py:slot_tag()`) |
| `labelTags` / `labelTypeTags` | **typeTag `twankstaSigle`**: `MK, drv, DRV, Nx, Pit, DIA, GN, pra, Ma, GlN, E, VM, Kr, alt, VT, Gr, DK, ON, MBS, BPT …` (verbatim, Semantik offen). **typeTag `migration`** (unsere operativen Labels): `attested` (example ist Form-Attestierung), `deadAudio`, `unresolvedParent`, `ambiguousParent`, `override` (am inflectedForm) |
| `sourceIdentityTags` | (bewusst nicht, s. §1) |

---

## 6. NVH/JSON-Gesamtskizze (Zielbild; Importformat-Entscheidung ist Phase 2)

```
lexicographicResource: https://wirdeins.twanksta.org
  langCode: prg
  translationLanguage: en
  translationLanguage: de
  translationLanguage: lt
  translationLanguage: lv
  translationLanguage: pl
  translationLanguage: ru
  posTag: noun
    description: …
  labelTag: MK
    typeTag: twankstaSigle
  relationType: attestedFormOf
    …
  entry: abaks                     # headword = Wert (A.2.2.2)
    id: abaks|32|[Abakus Pit]      # natural key (Linking-Module-id)
    pos: noun                      # bar; Genus im eigenen Feld (Zeile 5)
    gender: masc
    paradigm: "32"                 # top-level entry-Feld (Zeile 4), nicht legacy
    label: Pit
    sense:                          # der eine implizite Sense (Kinder translation/example)
      en_translation: abacus
      de_translation: Abakus
      …
    legacy:
      desc: "[Abakus Pit]"
  entry: bārduks                   # S3-Variante: skelettischer Entry (A.1.16)
    id: bārduks|32|
    pos: noun
    gender: masc
    paradigm: "32"
    legacy:
      desc: '↑ <a href="#bārzduks">Bārzduks</a>'
  relation: variantOf
    variant_member: bārduks|32|
    lemma_member: bārzduks|32|[Barstucke VT]
  entry: galbtwei                  # Eltern-Lemma mit gefaltetem Beleg
    id: galbtwei|85|[galbimai 31 drv]
    pos: verb
    label: drv
    sense:
      en_translation: to help
      …
      example: galbimai
        sourceIdentity: "31"
        sourceElaboration: original: galbimai; grammar: ps 1 sg m
        label: attested
        legacy:
          desc: '↑ <a href="#galbtwei">Galbtwei</a> ps 1 sg m [galbimai 31]'
```

JSON-Äquivalent nach §5.2 (`entries[].headword/partsOfSpeech/labels/pronunciations/
senses[].headwordTranslations[].{langCode,text}` …; `id`-Member am Entry). Offizielle
Schemas setzen `additionalProperties: false` — Serialisierung der `legacy`-Custom-
Extension (JSON-Member `legacy` / NVH-Subknoten / XML-Fremd-Namespace) muss mit der
tatsächlich **ingestierten** Form der Ziel-Lexonomy abgestimmt werden → Fork-Doku
(sie liegt nicht vor) → **fragen** (Offene Frage 7). Der Conformance-Satz (§2) deckt
die Extension ab; der Roundtrip-Test (3b) muss sie als erhalten nachweisen.

---

## 7. Coverage-Abgrenzung (für Phase 3a, hier festgehalten)

Gemappt oder in `legacy` — **ausnahmslos alles** aus `entries/*.html`:
word, numb, gend, desc (inkl. ↑/Links/Klammern/Siglen/`*`), translat-Kinder (+Nummern),
audio@src, descripcio-Inhalt. **Einzig bewusste Nicht-Importierung:** die
Paradigmen**tabellen** (`forms/*.html`) — FST-Regressions-Gold (Zeile 16); der
Coverage-Test führt sie als dokumentierte Ausnahme (Zellwerte fließen nach `fst/`-Test,
nicht nach DMLex). Parser-Verluste 1–5 (INVENTORY) entfallen, da direkt HTML→DMLex
geparst wird; HTML-Reparatur-Regex (`</td>\s*</td>`) als expliziter,
test-abgedeckter Schritt.

---

## 8. Offene Fragen (Review)

**REVIEW-ENTSCHEIDUNGEN (User, 2026-09-29):**
- **Q1 — Belege-Scope:** S1 (892) falten; **S3 (19) + S5 (11) als eigene Einträge
  behalten** (S3 + `variantOf`-Relation, S5 + Review-Label). → 9 859 Einträge.
- **Q7 — Importformat:** **NVH (Fork-nativ)**. DMLex-Struktur als NVH serialisiert,
  `legacy` als NVH-Subknoten (Skizze §6). Ingestion gegen die reale Fork-Instanz
  wird separat verifiziert (nicht Teil des Converter-Roundtrips).
- Q2–Q6, Q8–Q10: mit den unten dokumentierten **Vorschlägen als Default** fortfahren;
  wo unsicher, Review-Label + Report-Fixture erzeugen, NICHT raten.

---


1. **S3-Varianten-Entries vs. Regel „970 → keine eigenen Einträge“:** A.1.16
   (skelettischer Entry + `variantOf`) ist die DMLex-normative Varianten-Abbildung und
   hält die Schreibvarianten **suchbar**; die Roundtrip-Regel faltet dagegen alle 970.
   Vorschlag: S1 falten (892), S3 (19) + S5 (11) als Entries behalten. Alternative:
   S3 auch falten (dann `example` ohne Fundstelle/desc am Eltern-Sense + Verlust der
   Headword-Suchbarkeit). Entscheidung: User.
2. **S5-Einzelentscheidungen:** `mi`→`as`, `ti`→`tū` (`/X/`-Notation als Eltern-Nennung
   deuten — Vorschlag ja); `krikstjāniskan`-Self-Beleg auf welches der beiden
   Homonym-Entries (drv vs. DRV, Fundstelle 121 identisch) — Vorschlag: beide
   Candidates prüfen, sonst ambiguity-Regel §3.3(1); `jāints`→`jātwei` (Parent im
   Grammatik-String), `jānts`-Eltern (`ēitwei`?) unklar; 6 elternlose `acc[…]`-Formen
   (`prābutiskan` u. a. — passende Lemmata existieren teils, aber ohne Quell-Link).
   Standard-Disposition: behalten + Review-Label, keine Heuristik.
3. **Klammer ohne Fundstelle (8 137 reguläre Entries, z. B. `[Advent MK]`):** nur
   legacy+Labels (Strukturierung später, Entscheidung 3) — oder uniform doch
   `example` ohne `sourceIdentity`? (Vorschlag: legacy, s. Zeile 9.)
4. **POS der 1 565 Formlosen:** kein `partOfSpeech` (Vorschlag) vs. Ableitung aus
   desc-Anfangs-Siglen (`av`, `cn`, `op`, `pa`, `aj`, `encl` …) vs. Warten auf
   REPORT_* (Klassen-Forschung, die auch die 148 Paradigma-Nummern autoritativ
   mappt — inkl. `0n`, `1_as`-Pronomina, 188 Genus-lose Nomen).
5. **`langCode`:** `prg` bestätigen? Dialekt-Kennzeichnung semba (Label am Entry?
   `langCode: prg-x-semba`?) — pameddi bleibt out of scope (Regel).
6. **48+5 unauflösbare Eltern-Referenzen:** Nachscrape der fehlenden Lemmata
   (`pirmas`/`Pagūns`-artig) von der Live-Quelle vor Phase 2? (Korpus-Vollständigkeit
   vs. Scope „semba-Corpus steht“.)
7. **Importformat/Serialisierungsdetails der Ziel-Lexonomy:** NVH vs. DMLex-JSON/XML;
   wie ingestiert die Fork Custom-Extensions (`legacy`)? Fork-Doku nicht im Repo
   (`lexonomy/` enthält nur `run/data/dicts/prussian.sqlite` — Test-Instanz mit
   Alt-Doctype-XML, NICHT DMLex). Fragen, nicht raten (Regel Phase 2).
8. **Artikel-Darstellung:** Bilder (47/74 .md referenzieren welche; lokal nicht
   vorhanden), interne Anker, externe Links — Rendering in Lexonomy OFFEN (Regel);
   Mapping-Ziel `legacy.article` am Entry (Vorschlag) vs. separate Doctype. Außerdem:
   `.md`-Snapshot ist stale (74/133 Wörter, 147 Divs) — Phase 2 re-extrahiert zwingend.
9. **Siglen-Semantik** (MK/drv/DRV/Nx/Pit/DIA/GN/…): autoritative Bedeutung für
   labelTag-Beschreibungen + spätere belegt/rekonstruiert/Neologismus-Verfeinerung —
   Quelle? (User/REPORT_*).
10. **`translation-number`-Abweichungen** (Nummerierung je Sprache unabhängig —
    listingOrder nur innerhalb einer Sprache sinnvoll) und Reihenfolge-Kanonisierung
    für den Roundtrip (3b) festlegen.

---

*Nächster Schritt nach Review: Phase 2 — Konverter (Python, in `corpus/`),
Roh-HTML → Importformat, mit Fix des Homonym-Übersetzungs-Bug (Zeile 13) und der
Beleg-Faltung nach §3. KEIN Commit/Parse-Aufwand in Phase 1.*
