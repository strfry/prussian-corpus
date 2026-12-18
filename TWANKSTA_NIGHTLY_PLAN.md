# Twanksta: nächtlicher inkrementeller Scrape (Uberspace + Daten-Repo)

Ziel: Änderungen im Wörterbuch wirdeins.twanksta.org (tägliche Edits) jede Nacht
erfassen, verteilt über mehrere Nächte, ohne dass ein gecachter Stand jemals dazu
führt, dass eine Änderung dauerhaft übersehen wird.

Außerhalb dieses Plans: Dialekt `pameddi` (spätere Frage), Untersuchung der
orthografischen Normalisierung über `/auto/` (einmalige Untersuchung, separat),
automatisches parse/NVH/Release.

## 0. Befunde (Probes 2026-10-28, ~400 Requests von Hand)

Endpoints (aus `/source/app_n-min.js`, alle `s`, `language`, `dia`):
`GET /search/` (volle `<li>` inkl. `descripcio`-Artikel), `GET /auto/`
(Autocomplete, gleiche Trefferliste, ohne numb/desc/Artikel), `POST /more/`
(Paradigmentabelle). Kein Änderungssignal: Sitemap von 2023, kein ETag /
Last-Modified, `robots.txt` 404.

1. **Determinismus:** Gleiche Query → byte-identische Antwort, auch identisch zum
   Cache vom Juli (`entries/abbai/engl.html`). → sha256 über die rohe Antwort genügt,
   keine Normalisierung nötig.
2. **Sammel- vs. Einzel-Antwort:** Der `<li>`-Block eines Lemmas in einer
   Präfix-Antwort (`pat%`, `anz%`, `wārsk%`) ist byte-identisch zu dem in der
   Einzel-Antwort, `descripcio`-Artikel inklusive.
3. **Suchsemantik:** diakritik- und case-insensitiv; `%`/`_` werden als SQL-LIKE
   durchgereicht; Treffer kommen aus mehreren Stufen (Lemma, Teilstring,
   Übersetzung), die zusammen 1–74 Items liefern.
4. **Cap:** Die Präfix-Stufe liefert **höchstens 10 Lemmata** (`sim%`: 10 von 12,
   `bre%`: 10 von 14 – die fehlenden existieren, per Einzel-Query geprüft). Weitere
   Präfix-Treffer kommen nur zufällig über andere Stufen dazu. Beobachtet:
   jede Antwort mit < 10 Präfix-Treffern war vollständig; ≥ 10 ist nicht verlässlich.
   → Verfeinerungskriterium: **≥ 10 Treffer, die mit dem Präfix beginnen ⇒ splitten**.
5. **Kosten Präfix-Sweep:** Wegen des 10er-Caps braucht ein vollständiger Sweep
   offline gerechnet ~15 000 Requests (Kinder nur über bekannte Bigramme) bzw.
   ~19 500 (alle Zeichen) – **teurer als 10 454 Einzel-Queries**. Bulk lohnt sich
   also nicht zum Auffrischen, nur zum Entdecken neuer Lemmata.
6. **Einzel-Queries entdecken nichts Neues:** Im Juli-Cache liefert eine
   Einzel-Query im Schnitt 1,97 Items, fast nur das Lemma selbst.
   Beispiel: `militārisks skalīseniks` taucht heute in `mili%` auf, war aber im Juli
   weder in der Wortliste noch in der Antwort auf `militārisks`.
7. Bestand: 10 454 Lemmata (Wortliste vom Juli, nachweislich lückenhaft),
   9 039 Formtabellen. Der jetzige `twanksta_fetch.py` überspringt Gecachtes und
   kann Änderungen daher prinzipiell nicht sehen.

## 1. Rotation nach Sprache (6-Nächte-Zyklus)

Kein Partitionieren des Wortschatzes: jede Nacht wird **der gesamte Wortschatz in
genau einer Sprache** geprüft. Zyklus: engl → miks → leit → latt → pols → mask,
Sprache der Nacht = nächste noch fällige im State (fällt eine Nacht aus, geht es
einfach mit der fälligen Sprache weiter).

### engl-Nacht = Präfix-Sweep (≈ 15 000 Requests)

- Rekursiver Sweep über `<präfix>%`, Split bei ≥ 10 Präfix-Treffern (§0.4),
  Kinder = Zeichen, die laut Lexikon auf das letzte Präfixzeichen folgen können,
  plus Leerzeichen.
- Der Sweep liefert jedes Lemma mit seinem `<li>` (§0.2), ersetzt also die
  Einzel-Queries in engl **und** entdeckt neue Lemmata in einem Durchgang.
- Pro Lemma `<li>`-Hash mit dem gespeicherten vergleichen. Nur bei neuem/geändertem
  Lemma die Einzel-Antwort `s=<lemma>` holen und als `entries/{word}/engl.html`
  speichern (Layout unverändert, damit `twanksta_parse.py`/`twanksta_to_dmlex.py`
  weiter funktionieren).
- Bekanntes Lemma, das der Sweep nicht liefert ⇒ Einzel-Query; erst wenn die leer
  ist, Löschkandidat (§3).
- Sammel-Antworten werden nicht gespeichert.

### Nächte der übrigen 5 Sprachen (≈ 10 450 Requests)

- Alle Lemmata über `/search/?s=<lemma>&language=<lang>`, Antwort hashen, nur bei
  Abweichung schreiben.

### Gemeinsam

- Ändert sich bei einem Lemma die Antwort in irgendeiner Sprache (oder ist es neu),
  werden sofort **alle 6 Sprachen + Formtabelle** dieses Lemmas nachgeladen.
- Ergebnis: jede Übersetzung spätestens nach 6 Nächten geprüft, neue Lemmata
  spätestens nach 6 Nächten entdeckt.
- Budget: 10–15 k Requests/Nacht, Concurrency 2–4 mit dem bestehenden
  AdaptiveThrottle. Laufzeit auf stdout ausgeben.

## 2. Formtabellen (`/more/`)

Formtabellen werden aus den Stämmen generiert und sind auf der Seite nicht direkt
editierbar. **Sie werden nur geholt, wenn sich beim Lemma in 1a/1b etwas geändert
hat** (neues Lemma oder geänderte Antwort in einer beliebigen Sprache, insbesondere
numb/desc). Keine Rotation.

## 3. Sicherheitsregeln („nichts übersehen“)

- Nie wegen Cache überspringen. Pro Sprache `last_verified` im State; der Lauf meldet
  auf stdout, wenn eine Sprache älter als 8 Tage ist (= Rotation hängt).
- Löschung erst, wenn ein Lemma in zwei aufeinanderfolgenden Prüfungen leer ist.
- Wenn in einer Nacht > 2 % der geprüften Lemmata leer zurückkommen oder Requests
  dauerhaft fehlschlagen: nichts löschen, nichts committen, Exit ≠ 0.
- Der Rotations-State liegt im Daten-Repo, nicht im Code.

## 4. Daten-Repo

- Eigenes Git-Repo `prussian-twanksta-raw` = Inhalt von `raw/twanksta/` plus State
  (Wortliste, Hashes, `last_verified`, Sweep-Fortschritt). Im Corpus-Repo bleibt
  `raw/` ignoriert; lokal ist `raw/twanksta` ein Clone davon.
- Commit nur bei Änderungen, Commit-Message = Zusammenfassung (neu / geändert /
  gelöscht, Sprache der Nacht). Push auf einen privaten GitHub-Spiegel.
- `git log -p` ist damit das Änderungsprotokoll der Twanksta-Edits.

## 5. Betrieb auf dem Uberspace

- `scripts/twanksta_nightly.py` (Sweep + Auffrischen + Nachladen) und
  `scripts/twanksta_nightly.sh` (venv/uv, `flock`, commit/push).
- Cron einmal pro Nacht, `MAILTO` gesetzt → stdout kommt per Mail. Ausgabe kompakt:
  Zahlen + Liste der geänderten/neuen/gelöschten Lemmata. Keine Report-Dateien.
- User-Agent `PrussianCorpusScraper/2.0 (+https://prussian.uber.space)`.

## 6. Erstbefüllung

Der erste Nachtlauf ist eine engl-Nacht: der Sweep ergänzt die lückenhafte
Juli-Wortliste, neu gefundene Lemmata werden in allen 6 Sprachen nachgeladen. Danach den aktuellen `raw/twanksta` als ersten Commit ins
Daten-Repo.
