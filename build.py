"""Check the data and build the map file.

  python build.py            # check data/, write heritage.db and site/data/scans.geojson
  python build.py --check    # check only

What goes on the map: data/scans.csv (hand-curated, reviewed) and data/imports/*.csv
(trusted bulk imports). data/candidates/ never goes on the map until a reviewer moves
a row into data/scans.csv.
"""
import argparse
import csv
import glob
import json
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")

DATA_TYPES = {
    "terrestrial_lidar", "aerial_lidar", "mobile_lidar", "lidar_and_photogrammetry",
    "photogrammetry", "aerial_photogrammetry", "3dgs", "mesh", "unknown",
}
USE_TYPES = {"link", "embed", "hosted"}
ON_MAP = {"imported", "approved"}
REQUIRED = ["scan_id", "title", "credit_line", "licence_id", "use_type", "source_url", "data_type"]


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    licences = {r["licence_id"]: r for r in read(os.path.join(DATA, "licences.csv"))}
    providers = {r["provider_id"]: r for r in read(os.path.join(DATA, "providers.csv"))}
    sites = {r["site_id"]: r for r in read(os.path.join(DATA, "sites.csv"))}

    files = [os.path.join(DATA, "scans.csv")] + sorted(glob.glob(os.path.join(DATA, "imports", "*.csv")))
    errors, warnings, scans, seen = [], [], [], set()
    for path in files:
        name = os.path.relpath(path, ROOT)
        curated = name.endswith("scans.csv") and "imports" not in name
        for i, r in enumerate(read(path), start=2):
            where = f"{name} line {i}"
            problems = [f"missing {f}" for f in REQUIRED if not (r.get(f) or "").strip()]
            if r.get("scan_id") in seen:
                problems.append(f"duplicate scan_id {r['scan_id']}")
            if r.get("licence_id") and r["licence_id"] not in licences:
                problems.append(f"unknown licence_id {r['licence_id']} (add it to data/licences.csv)")
            if r.get("use_type") and r["use_type"] not in USE_TYPES:
                problems.append(f"use_type must be one of {sorted(USE_TYPES)}")
            if r.get("data_type") and r["data_type"] not in DATA_TYPES:
                problems.append(f"data_type must be one of {sorted(DATA_TYPES)}")
            if r.get("provider_id") and r["provider_id"] not in providers:
                problems.append(f"unknown provider_id {r['provider_id']}")
            if r.get("site_id") and r["site_id"] not in sites:
                problems.append(f"unknown site_id {r['site_id']}")
            if r.get("use_type") == "hosted" and licences.get(r.get("licence_id"), {}).get("allows_commercial") != "yes" \
                    and "permission:" not in (r.get("notes") or ""):
                problems.append("hosted copy of a non-open licence needs 'permission:<ref>' in notes")
            if problems:
                (errors if curated else warnings).append(f"{where}: " + "; ".join(problems))
                if curated:
                    continue
            seen.add(r.get("scan_id"))
            scans.append(r)

    for w in warnings[:20]:
        print("warning:", w)
    if len(warnings) > 20:
        print(f"warning: ... and {len(warnings) - 20} more")
    for e in errors:
        print("ERROR:", e)
    if errors:
        sys.exit(f"{len(errors)} error(s) in data/scans.csv. Nothing was built.")
    print(f"Checked {len(scans)} scans, {len(sites)} sites, {len(licences)} licences, {len(providers)} providers.")
    if args.check:
        return

    # SQLite copy, for querying and later for a server.
    db_path = os.path.join(ROOT, "heritage.db")
    if os.path.exists(db_path):
        os.remove(db_path)
    db = sqlite3.connect(db_path)
    db.executescript(open(os.path.join(ROOT, "schema", "schema.sql"), encoding="utf-8").read())
    for table, rows in (("licences", licences.values()), ("providers", providers.values()),
                        ("sites", sites.values()), ("scans", scans)):
        cols = [c[1] for c in db.execute(f"PRAGMA table_info({table})")]
        db.executemany(f"INSERT INTO {table} ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
                       [[(r.get(c) or None) for c in cols] for r in rows])
    db.commit()
    db.close()

    # GeoJSON for the map: one point per scan, approved or imported only.
    features, skipped = [], 0
    for r in scans:
        if r.get("review_status") not in ON_MAP:
            continue
        site = sites.get(r.get("site_id") or "", {})
        # The scan's own coordinates are usually more precise than the site's; fall back to the site.
        lat = num(r.get("lat")) if num(r.get("lat")) is not None else num(site.get("lat"))
        lon = num(r.get("lon")) if num(r.get("lon")) is not None else num(site.get("lon"))
        precision = site.get("location_precision") or "exact"
        if lat is None or lon is None or precision == "hidden":
            skipped += 1
            continue
        if precision == "generalised":
            lat, lon = round(lat, 1), round(lon, 1)
        lic = licences[r["licence_id"]]
        prov = providers.get(r.get("provider_id") or "", {})
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [round(lon, 6), round(lat, 6)]},
            "properties": {
                "id": r["scan_id"],
                "site_id": r.get("site_id") or None,
                "title": r["title"],
                "site": site.get("name_en") or None,
                "site_local": site.get("name_local") or None,
                "place": r.get("place") or None,
                "type": r["data_type"],
                "date": r.get("capture_date") or r.get("published_date") or None,
                "provider": prov.get("name") or None,
                "credit": r["credit_line"],
                "licence": lic["name"],
                "licence_id": r["licence_id"],
                "licence_url": lic.get("url") or None,
                "commercial": lic.get("allows_commercial"),
                "use": r["use_type"],
                "url": r["source_url"],
                "viewer": r.get("viewer_url") or None,
                "description": r.get("description") or None,
            },
        })
    out = os.path.join(ROOT, "site", "data", "scans.geojson")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": features}, f, ensure_ascii=False, separators=(",", ":"))
    print(f"Wrote {len(features)} map points to site/data/scans.geojson ({skipped} without a public location).")


if __name__ == "__main__":
    main()
