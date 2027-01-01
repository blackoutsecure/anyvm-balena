.DEFAULT_GOAL := test
.PHONY: test check assets

test:
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests
	ruby tests/validate_manifest.rb

check: test
	docker compose -f docker-compose.yml config -q

# Re-render the PNGs from their SVG sources (requires rsvg-convert).
assets:
	rsvg-convert -w 512 -h 512 logo.svg -o logo.png
	rsvg-convert -w 1200 -h 630 assets/marketplace-banner.svg -o assets/marketplace-banner.png
