# Heritage Scan Map

A free, open map of lidar, photogrammetry and Gaussian splat scans of heritage sites around the world.
Each pin links to the scan where it is published, with the publisher's credit and licence.
The map is an index: it does not host other people's scans.

Status: early prototype. The map in `site/` (`index.html`, `style.css`, `app.js`) uses the Terracotta Sunlit Studio design: a world map above a dock for search and filters, map layers and the chosen scan.

The map is live at https://heritage-scan-map.osl-oneill-492.workers.dev/. It is hosted on a Cloudflare Worker that publishes `site/` from the `main` branch, so each merged pull request updates the live map.

## What is in it

- 617 mapped scans from [Open Heritage 3D](https://openheritage3d.org/), collected from their DOI records at [DataCite](https://datacite.org/) (metadata released under CC0).
- 63 hand-reviewed scan collections from the [Archaeology Data Service](https://archaeologydataservice.ac.uk/): laser scans of English cathedrals and abbeys ('Tracing the Past'), and laser and photogrammetry surveys of listed buildings, monuments and objects, each with its own licence.
- Candidate lists for review from a wider DataCite search (Zenodo, the Archaeology Data Service and other repositories) and from Sketchfab's official API.

See [docs/SOURCES.md](docs/SOURCES.md) for every source, its terms and its status.

## Quick start

No packages to install; Python 3.10 or later is enough.

    export HSM_CONTACT="your project email"          # sent to sources in the User-Agent; not stored in the code
    python collectors/datacite.py openheritage3d    # refresh the Open Heritage 3D import
    python collectors/datacite.py search            # DataCite candidates, worldwide (--box W,S,E,N for an area)
    python collectors/sketchfab.py                  # Sketchfab candidates (--set wales for the Welsh searches)
    python collectors/wikidata_sites.py             # match scans to named heritage sites (--apply to add strong matches)
    python collectors/shortlist.py                  # pull the strongest candidates out of the review lists
    python build.py                                 # check the data, write site/data/scans.geojson
    cd site && python -m http.server 8000           # open http://localhost:8000

## Files

- `data/` – the data as CSV: `scans.csv` (reviewed), `imports/` (trusted bulk imports), `candidates/` (for review), `sites.csv`, `providers.csv`, `licences.csv`
- `collectors/` – one script per source, using official APIs only
- `build.py` – checks the data and builds the map file and a SQLite copy
- `check_links.py` – checks every link still works
- `schema/schema.sql` – database structure
- `site/` – the map (MapLibre, OpenFreeMap basemap)
- `docs/` – sources, data model, ground rules, how to contribute, roadmap
- `AGENT_PROMPT.md` – brief for a coding agent taking the project forward

## Ground rules

Official APIs only, never work around a block, link rather than copy, credit every scan exactly as its publisher asks, and protect sensitive sites.
The map stays free and non-commercial. See [docs/GROUND-RULES.md](docs/GROUND-RULES.md).

## Licences

- Code: MIT (see `LICENSE`).
- Our own index records: CC BY 4.0 (see `DATA-LICENCE.md`). Records from DataCite are CC0.
- Each scan keeps its own licence, set by its publisher. Check it at the source before any reuse.

## Credits

Scan records: Open Heritage 3D and its contributors (CyArk, Historic Environment Scotland, University of South Florida Libraries and many others), via DataCite.
Basemap: [OpenFreeMap](https://openfreemap.org/), © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors.

## Corrections and removal

If you publish a scan listed here and want it corrected or removed, open an issue and it will be dealt with promptly.
