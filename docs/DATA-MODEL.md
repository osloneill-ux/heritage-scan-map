# Data model

The master copy of the data is a set of CSV files in `data/`, so changes can be reviewed on GitHub line by line.
`build.py` checks them and builds `heritage.db` (SQLite, not committed) and `site/data/scans.geojson` (the map file).
The full schema with comments is in `schema/schema.sql`.

## Files

| File | One row per | Goes on the map |
|---|---|---|
| `data/scans.csv` | Hand-curated, reviewed scan | Yes, when `review_status` is `approved` |
| `data/imports/*.csv` | Scan from a trusted bulk import, e.g. Open Heritage 3D | Yes (`review_status` is `imported`) |
| `data/candidates/*.csv` | Possible scan found by a search | No. A reviewer moves good rows into `scans.csv` |
| `data/sites.csv` | Heritage place | Supplies the pin location and names for its scans |
| `data/providers.csv` | Host or archive | Supplies the host name |
| `data/licences.csv` | Licence | Supplies the licence name, link and reuse flags |

## Sites and scans

A site is a place; a scan is a dataset someone publishes. One site can have many scans from different hosts and years.
A scan can point to a site (`site_id`) or carry its own `lat`/`lon` when no site record exists yet.
Bulk imports start without sites; sites are added as records are reviewed.

## Key fields on a scan

- `scan_id`: permanent. `dc-<doi>` for DataCite records, `sf-<uid>` for Sketchfab, otherwise a short readable id.
- `data_type`: `terrestrial_lidar`, `aerial_lidar`, `mobile_lidar`, `lidar_and_photogrammetry`, `photogrammetry`, `aerial_photogrammetry`, `3dgs`, `mesh` or `unknown`. Collectors guess this from text; reviewers correct it.
- `licence_id`: must exist in `data/licences.csv`. Where the source gives no version (e.g. "CC BY-NC"), use the unversioned id.
- `licence_text`: the licence wording exactly as the source gives it.
- `use_type`: `link`, `embed` or `hosted`.
- `credit_line`: the credit exactly as the source asks for it.
- `source_url`: the canonical page. Use `https://doi.org/<doi>` where a DOI exists.
- `review_status`: `imported`, `approved`, `candidate` or `candidate_needs_location`.
- Dates are `YYYY-MM-DD` (or `YYYY` where only a year is known).

## Map file

`site/data/scans.geojson` has one point per scan with short property names
(`title`, `type`, `date`, `provider`, `credit`, `licence`, `licence_url`, `commercial`, `use`, `url`, `viewer`).
Coordinates are longitude first, then latitude (WGS84).

## Standards

Field names follow STAC (SpatioTemporal Asset Catalog) and its Point Cloud extension where they overlap, and licence ids follow SPDX,
so the index can be exported as a STAC catalogue later without restructuring.
