# Brief for a coding agent

You are working on Heritage Scan Map, a free, open, worldwide map of heritage scans (lidar, photogrammetry, Gaussian splats).
It is an index: each pin links to the scan at its source, with the publisher's credit and licence. It is modelled on Planning Map Cymru
(github.com/osloneill-ux/planningmapcymru): static site in `site/`, Python scripts, data in the repository, Cloudflare Worker hosting later.

## Before you change anything

- Read `docs/GROUND-RULES.md` and `docs/SOURCES.md`. Do not add a collector for a source whose terms are not recorded there.
- Work on a branch and open a pull request. Do not merge or deploy; the owner reviews every change first.
- The owner is an architect, not a developer. Explain steps in plain language.

## Rules that must not be broken

- Official APIs and open feeds only. Never work around a bot check, login, block or rate limit (Open Heritage 3D's website has a bot check; use DataCite).
- Never copy scan files, thumbnails or descriptions into the repository or the site unless the licence allows it and the row records it.
- Keep credits and licences beside every link. Keep the OpenStreetMap credit visible.
- No adverts, payments or tracking. The map is non-commercial.
- Personal data (contributor emails, permission letters) belongs in the private repository, never here.

## Data flow

collectors/*.py → data/imports (trusted, on the map) or data/candidates (review only) → build.py → site/data/scans.geojson → site/index.html

`build.py --check` must pass before any pull request.

## Next tasks

1. Replace the placeholder interface with the owner's design, keeping `data/scans.geojson` and the attribution.
2. Review `data/candidates/site_matches.csv` (weak matches) and `shortlist_datacite.csv`; move good entries into `data/scans.csv` after checking the licence on the publisher's own page.
3. A Europeana 3D collector once the owner has a free API key.
4. More Archaeology Data Service collections (check each licence on the ADS page; DataCite's licence field can be wrong).
Done: monthly refresh pull request, Wikidata site matching, shortlists. Zenodo needs no separate collector (its `bounds` filter is ignored; DataCite covers it).
