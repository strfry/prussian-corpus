# twanksta: bekannte Datenfehler

Formen in twanksta, die schlicht falsch sind (nicht: Abweichungen unseres Generators,
die stehen in `fst/gen/DEVIATIONS.md`). Korrigiert wird in Lexonomy; die History dort
hält fest, wer was wann geändert hat.

- **kurtun** (Par. 81): Präteritum `ēri, ērimai, ēritei` – unsinnig, kein Bezug zum Stamm.
  Korrigiert 2026-10-23 von Glabbis: `stemOverrides: pret=kūr` → `kūri …`.
- **lektwei** (Par. 81): dasselbe `ēri …`-Präteritum wie bei kurtun. Offen; vermutlich `pret=lēk`.
- **wiptwei** (Par. 97): Präsens gemischt `elpa / elpimai / weppitei`, Präteritum `wippa` plausibel. Offen.
- **Alle synthetischen Formen = Infinitiv** (kein echtes Paradigma): `dirtwei, dirtun, kāistwei,
  enkāistwei, prakāistwei, klīmptwei, tilptwei, skrabtwei, rjaūgitwei, preijustwei`,
  `perwīlktun si kāigi`. Vom Generator erkannt und nicht emittiert (`scan_data_errors()`). Offen.
- **u-Stamm-Adverbien auf -u** (Par. 30/31): Das Adverb endet immer auf -ai (`gillus` → `gilljai`).
  twanksta hat bei 13 Lemmata stattdessen -u: `deggu, gardu, nijāuku, kāmstu, klāmpu, lāngu, palīgu,
  niperlānku, perlānku, sekku, sārgu, tanku, tārpu`. Im FST korrigiert (`fst/gen/adj.lexc` AdvU → -jai).
