PYTHON = python3
SCRIPTS = scripts

.PHONY: twanksta-enumerate twanksta-fetch twanksta-parse twanksta-articles-parse \
        prusaspira-fetch prusaspira-parse \
        prusaspira-extended prusaspira-extended-parse prusaspira-dmlex twanksta-dmlex \
        youtube-fetch youtube-parse youtube-dedup \
        awizi-enumerate awizi-fetch awizi-parse \
        twanksta-nightly test-twanksta-nightly \
        release status test-twanksta-enumerate test-twanksta-fetch test-prusaspira-fetch \
        test-prusaspira-extended

# Phase 1: enumerate all words from wirdeins.twanksta.org
twanksta-enumerate:
	$(PYTHON) $(SCRIPTS)/twanksta_enumerate.py

# Phase 2: cache raw HTML for all twanksta words (entries + form tables)
twanksta-fetch:
	$(PYTHON) $(SCRIPTS)/twanksta_fetch.py

# Nightly incremental refresh of raw/twanksta, one language per night
# (cron: scripts/twanksta_nightly.sh)
twanksta-nightly:
	$(PYTHON) $(SCRIPTS)/twanksta_nightly.py

test-twanksta-nightly:
	$(PYTHON) -m pytest -q $(SCRIPTS)/test_twanksta_nightly.py

# Phase 3: cache raw HTML from prusaspira.org by letter
prusaspira-fetch:
	$(PYTHON) $(SCRIPTS)/prusaspira_fetch.py

# Phase 4: parse twanksta HTML into structured JSON
twanksta-parse:
	$(PYTHON) $(SCRIPTS)/twanksta_parse.py

# Phase 4b: extract article/description content from twanksta HTML
twanksta-articles-parse:
	$(PYTHON) $(SCRIPTS)/twanksta_articles_parse.py

# Phase 4c: raw twanksta HTML → DMLex/NVH (fette NVH, Eingabe des fst-Kompressors;
# siehe scripts/twanksta_to_dmlex.py)
twanksta-dmlex:
	$(PYTHON) $(SCRIPTS)/twanksta_to_dmlex.py

# Phase 5: parse prusaspira HTML into structured JSON
prusaspira-parse:
	$(PYTHON) $(SCRIPTS)/prusaspira_parse.py

# Phase 5b: standalone raw-HTML → DMLex/NVH (no twanksta coupling; siehe
# scripts/prusaspira_to_dmlex.py + PRUSASPIRA_INVENTORY.md §8)
prusaspira-dmlex:
	$(PYTHON) $(SCRIPTS)/prusaspira_to_dmlex.py

# Phase 6: fetch extended forms (comparative, superlative, participle declensions)
prusaspira-extended:
	$(PYTHON) $(SCRIPTS)/prusaspira_fetch.py --extended

# Phase 7: merge extended forms into prusaspira_entries.json
prusaspira-extended-parse:
	$(PYTHON) $(SCRIPTS)/prusaspira_extended_parse.py

# Phase 8: download Prussian subtitles from youtube.com/@prusiskataliwidasna, @etbundaprusa7201
YOUTUBE_CHANNELS = prusiskataliwidasna etbundaprusa7201
youtube-fetch:
	for c in $(YOUTUBE_CHANNELS); do \
		uvx yt-dlp --flat-playlist --print "%(id)s %(title)s" "https://www.youtube.com/@$$c/videos" || exit 1; \
	done > playlist
	uv run --with yt-dlp ./$(SCRIPTS)/youtube_fetch.sh

# Phase 9: parse YouTube subtitles into structured JSON corpus
youtube-parse:
	mkdir -p parsed
	$(PYTHON) $(SCRIPTS)/youtube_parse.py

# Phase 10: deduplicate YouTube segments into sentence corpus
youtube-dedup:
	mkdir -p parsed
	$(PYTHON) $(SCRIPTS)/youtube_dedup.py

# Phase 11: enumerate all article URLs from awizi.twanksta.org sitemap
awizi-enumerate:
	$(PYTHON) $(SCRIPTS)/awizi_enumerate.py

# Phase 12: cache raw HTML for all awizi articles
awizi-fetch:
	$(PYTHON) $(SCRIPTS)/awizi_fetch.py

# Phase 13: parse awizi articles into structured Markdown + JSON
awizi-parse:
	$(PYTHON) $(SCRIPTS)/awizi_parse.py

# Create a versioned release archive and upload to GitHub Releases
release:
	@VERSION=$$(date +v%Y-%m-%d); \
	ARCHIVE=prussian_corpus_$${VERSION}.tar.zst; \
	echo "Creating $$ARCHIVE..."; \
	tar --zstd -cf $$ARCHIVE \
		--exclude='parsed/twanksta_entries.json' \
		--exclude='parsed/prusaspira_entries.json' \
		--exclude='parsed/*.nvh' \
		--exclude='parsed/*.bak' \
		parsed/; \
	echo "Uploading to GitHub Releases as $$VERSION..."; \
	gh release create $$VERSION \
		parsed/twanksta_entries.json parsed/prusaspira_entries.json \
		parsed/twanksta.nvh parsed/prusaspira.nvh $$ARCHIVE \
		--title "Prussian corpus parsed data $$VERSION" \
		--notes "Parsed dictionary entries (twanksta_entries.json, prusaspira_entries.json) and the full NVHs (twanksta.nvh, prusaspira.nvh) from wirdeins.twanksta.org and prusaspira.org, plus article texts from awizi.twanksta.org and YouTube subtitles in the corpus archive. See README.md for details."; \
	echo "Done: $$VERSION"

# Local release archive (no GitHub upload)
release-local:
	@VERSION=$$(date +v%Y-%m-%d); \
	ARCHIVE=prussian_corpus_$${VERSION}.tar.zst; \
	echo "Creating $$ARCHIVE..."; \
	tar --zstd -cf $$ARCHIVE \
		--exclude='parsed/twanksta_entries.json' \
		--exclude='parsed/prusaspira_entries.json' \
		--exclude='parsed/*.nvh' \
		--exclude='parsed/*.bak' \
		parsed/; \
	echo "Done: $$ARCHIVE ($(shell du -sh $$ARCHIVE | cut -f1))"

# Status overview
status:
	@echo "=== twanksta-enumerate ===" && $(PYTHON) $(SCRIPTS)/twanksta_enumerate.py --status
	@echo "=== twanksta-fetch ===" && $(PYTHON) $(SCRIPTS)/twanksta_fetch.py --status
	@echo "=== twanksta-nightly ===" && $(PYTHON) $(SCRIPTS)/twanksta_nightly.py --status
	@echo "=== prusaspira-fetch ===" && $(PYTHON) $(SCRIPTS)/prusaspira_fetch.py --status
	@echo "=== prusaspira-extended ===" && $(PYTHON) $(SCRIPTS)/prusaspira_fetch.py --extended-status
	@echo "=== awizi-enumerate ===" && $(PYTHON) $(SCRIPTS)/awizi_enumerate.py --status
	@echo "=== awizi-fetch ===" && $(PYTHON) $(SCRIPTS)/awizi_fetch.py --status

# Quick tests
test-twanksta-enumerate:
	$(PYTHON) $(SCRIPTS)/twanksta_enumerate.py --test

test-twanksta-fetch:
	$(PYTHON) $(SCRIPTS)/twanksta_fetch.py --test

test-prusaspira-fetch:
	$(PYTHON) $(SCRIPTS)/prusaspira_fetch.py --test

test-prusaspira-extended:
	$(PYTHON) $(SCRIPTS)/prusaspira_fetch.py --extended --test

test-prusaspira-extended-parse:
	$(PYTHON) $(SCRIPTS)/prusaspira_extended_parse.py
