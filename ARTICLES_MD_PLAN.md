# Plan: Twanksta-Artikel → Markdown (+ Bilder spiegeln)

## Befund (2026-10-11)

- 74 eindeutige Artikel (`<div class="descripcio">`) im Roh-HTML. Die 880 Treffer
  über alle Sprachseiten bzw. „147 Divs / 133 Wörter“ in MAPPING.md sind
  Duplikate (Suchseiten enthalten verwandte Einträge). NVH und Lexonomy-DB haben
  alle 74 → **nichts fehlt**, MAPPING.md ist an der Stelle veraltet.
- Lexonomy-DB: seit dem Import (2026-10-05) keine Edits (history = nur `create`)
  → Konverter ändern + Re-Import ist verlustfrei.
- wirdeins verlinkt Einträge per `#wort` (Hash-Routing, `<base href="/wirdeins/">`).
  Die `#anchor`-Links der Artikel sind also schon die richtige relative Form.
- Linkziele in den Artikeln: 137× `#wort`, 46× `/upload/…`, 4× absolut
  `wirdeins.twanksta.org`, 23× `awizi.twanksta.org`, 1× `emnes.twanksta.org`,
  1× `href="NULL"`.
- Medien: 90 Bilder (jpg/png) auf wirdeins.twanksta.org noch erreichbar,
  1 tot (`/upload/WarijasDwars2`), alle 173 `soundFile`-mp3 → 404 (auch nicht im
  Internet Archive).

## Schritte

### 1. Bilder spiegeln — VERTAGT
Bilder nicht ins Code-Repo committen. Spiegeln erst, wenn es im Produktivbetrieb
ein eigenes NVH-/Daten-Repo gibt. Bis dahin zeigen Bild-URLs weiter absolut auf
`https://wirdeins.twanksta.org/upload/` (dort noch erreichbar).

### 2. HTML → Markdown im Konverter (`corpus/scripts/twanksta_to_dmlex.py`)
- Neue Funktion `article_to_md(html) -> str`, aufgerufen dort, wo heute
  `article = art_el.decode_contents()` steht (Zeile ~108).
- Vorverarbeitung mit BeautifulSoup, dann `markdownify`
  (`heading_style="ATX"`, `strong_em_symbol="*"`, `bullets="-"`):
  - `<span>`, `style`-Attribute, `<div class="rightimage">`-Wrapper entfernen,
    Inhalt behalten.
  - `<a class="fullview" href="/upload/X"><img src="/upload/sm_X"></a>` →
    `[![](upload/sm_X)](upload/X)` (Thumbnail verlinkt aufs Vollbild).
  - Links umschreiben:
    - `#wort` → unverändert
    - `http(s)://wirdeins.twanksta.org/…#wort` bzw. `/…/wort` → `#wort`
    - `/upload/X` und `http(s)://wirdeins.twanksta.org/upload/X` → `upload/X`
      (relativ, wird durch `<base href>` zu `/wirdeins/upload/X`)
    - awizi/emnes: absolut lassen (fremde Seiten)
    - `href="NULL"` und tote Uploads (`WarijasDwars2`): Link entfernen, Text behalten
  - Leerzeilen normalisieren (max. eine Leerzeile), Zeilenenden strippen.
- NVH-Encoding bleibt `encode_val` (Zeilenumbrüche als `\n`).
- Roundtrip-Test (`test_twanksta_to_dmlex.py` ~Z. 101/125) vergleicht Artikel
  aktuell verbatim mit dem Roh-HTML → auf `article_to_md(raw)` umstellen.
- Neue Unit-Tests für `article_to_md`: rightimage-Block, Hash-Link,
  absoluter wirdeins-Link, awizi-Link bleibt, `NULL`-Link, Blockquote, Span-Strip.
- Abnahme: alle 74 Artikel enthalten kein `<` mehr außer in Codeblöcken
  (Check-Script/Test), kein `twanksta.org/upload` und kein `wirdeins.twanksta.org`.

### 3. Aufräumen
- `scripts/twanksta_articles_parse.py` + `parsed/twanksta_articles/` löschen
  (veraltet, überschreibt Homonyme, ersetzt durch Schritt 2).
- MAPPING.md Zeile 18 / Offene Frage 8 aktualisieren (74 Artikel, Markdown,
  Links relativ, Bilder gespiegelt).

### 4. Neu generieren + Re-Import
- `twanksta_dmlex.nvh` neu erzeugen, Re-Import nach Lexonomy wie gehabt
  (adminscripts/import.py, danach `user_dict` wiederherstellen).

## Nicht in diesem Schritt
- Markdown-Rendering in wirdeins (Artikel werden dort aktuell gar nicht angezeigt).
- WYSIWYG-Markdown-Editor im Frontend.
- Die 173 toten `soundFile`-URLs (eigene Entscheidung: entfernen vs. markieren).
