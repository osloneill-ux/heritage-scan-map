# Adding a scan

## By hand (the usual way)

1. Find the scan's canonical page and read its licence.
2. Add a row to `data/scans.csv`. Copy the header of `data/imports/openheritage3d.csv` for the column order. Required: `scan_id`, `title`, `data_type`, `credit_line`, `licence_id`, `use_type`, `source_url`, and either a `site_id` or `lat`/`lon`.
3. Set `review_status` to `approved` and `use_type` to `link` unless you have a reason and a right to embed or host.
4. Run `python build.py --check`. Fix anything it reports.
5. Open a pull request. The check runs again on GitHub.

## From a candidate list

1. Run a collector (see the README) or open a file in `data/candidates/`.
2. For each good row: check the source page, set the location, correct `data_type`, write a short description in your own words, then move the row into `data/scans.csv` with `review_status` set to `approved`.
3. Leave out anything that is not a scan of a heritage site, or whose licence or location you cannot confirm.

## Adding a source

Read `docs/GROUND-RULES.md`, then add the source to `docs/SOURCES.md` with its terms before writing a collector.
