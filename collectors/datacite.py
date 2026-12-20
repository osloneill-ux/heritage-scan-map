"""Collect scan records from the DataCite DOI registry.

DataCite releases all DOI metadata under CC0, so the records can be copied freely.
The scan files they describe keep their own licences; we only link to them.

Two modes:

  python collectors/datacite.py openheritage3d
      Every Open Heritage 3D dataset (DOI prefixes 10.26301 and 10.34946).
      Writes data/imports/openheritage3d.csv, which goes straight onto the map
      because Open Heritage 3D is a curated heritage archive with coordinates and licences.

  python collectors/datacite.py search [--box W,S,E,N]
      Keyword search across all of DataCite (Zenodo, the Archaeology Data Service,
      university repositories and others) for heritage lidar, point clouds and splats.
      Worldwide by default; --box limits it to an area, e.g. --box -5.5,51.3,-2.6,53.5 for Wales. Writes data/candidates/datacite_search.csv
      for a person to review; nothing from here goes on the map automatically.

API docs: https://support.datacite.org/docs/api
"""
import argparse
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, Blocked, get_json, guess_data_type, licence_id, read_csv, write_csv  # noqa: E402

API = "https://api.datacite.org/dois"
OH3D_PREFIXES = ["10.26301", "10.34946"]


# Records with no coordinates are kept only if they look like heritage, so a reviewer can place them.
HERITAGE_WORDS = ("heritage", "historic", "archaeolog", "monument", "castle", "church", "chapel",
                  "cathedral", "abbey", "priory", "monastery", "temple", "mosque", "synagogue",
                  "pagoda", "palace", "fort", "ruin", "tomb", "megalith", "roman", "medieval",
                  "listed building", "world heritage", "unesco")

SEARCH_QUERIES = [
    '"gaussian splatting" heritage',
    '"gaussian splat"',
    '"laser scan" (church OR castle OR chapel OR abbey OR "listed building")',
    '"terrestrial laser scanning" heritage',
    '"point cloud" (heritage OR archaeology OR monument OR castle OR church)',
    'lidar (heritage OR archaeology OR monument) "point cloud"',
    'photogrammetry (castle OR church OR chapel OR abbey) model',
    '(lidar OR "point cloud" OR "laser scan") (temple OR mosque OR cathedral OR palace OR ruins)',
    '"cultural heritage" (lidar OR "point cloud" OR photogrammetry OR "3D model")',
]

FIELDS = [
    "scan_id", "site_id", "title", "lat", "lon", "place", "data_type", "formats",
    "capture_date", "published_date", "provider_id", "creators", "credit_line",
    "licence_id", "licence_text", "use_type", "source_url", "doi", "viewer_url",
    "download_url", "description", "date_added", "last_checked", "link_status",
    "licence_accessed_date", "review_status", "notes",
]


def fetch_all(params, limit=None):
    """Page through a DataCite query using cursor pagination."""
    params = dict(params)
    params.setdefault("page[size]", 1000 if limit is None else min(1000, limit))
    params["page[cursor]"] = 1
    params["disable-facets"] = "true"
    url, out = API, []
    while url:
        doc = get_json(url, params)
        params = None  # the next link already carries them
        out.extend(doc.get("data", []))
        if limit and len(out) >= limit:
            return out[:limit]
        url = (doc.get("links") or {}).get("next")
    return out


def first_point(attrs):
    for g in attrs.get("geoLocations") or []:
        p = g.get("geoLocationPoint") or {}
        try:
            return float(p["pointLatitude"]), float(p["pointLongitude"]), g.get("geoLocationPlace", "")
        except (KeyError, TypeError, ValueError):
            pass
        b = g.get("geoLocationBox") or {}
        try:
            lat = (float(b["southBoundLatitude"]) + float(b["northBoundLatitude"])) / 2
            lon = (float(b["westBoundLongitude"]) + float(b["eastBoundLongitude"])) / 2
            return lat, lon, g.get("geoLocationPlace", "")
        except (KeyError, TypeError, ValueError):
            pass
    return None, None, ""


def date_of(attrs, kind):
    for d in attrs.get("dates") or []:
        if d.get("dateType") == kind and d.get("date"):
            return str(d["date"])[:10]
    return ""


def to_row(rec, provider_id, review_status):
    a = rec["attributes"]
    doi = a.get("doi", "").lower()
    titles = a.get("titles") or [{}]
    title = (titles[0].get("title") or "").strip() or doi
    lat, lon, place = first_point(a)
    rights = a.get("rightsList") or []
    lic = "unknown"
    for r in rights:
        lic = licence_id(r.get("rightsIdentifier"), r.get("rights"))
        if lic != "unknown":
            break
    descs = " ".join(d.get("description") or "" for d in a.get("descriptions") or [])
    creators = "; ".join(c.get("name", "") for c in a.get("creators") or [] if c.get("name"))
    publisher = a.get("publisher") or ""
    if isinstance(publisher, dict):
        publisher = publisher.get("name", "")
    year = a.get("publicationYear") or ""
    today = datetime.date.today().isoformat()
    return {
        "scan_id": "dc-" + doi.replace("/", "-"),
        "site_id": "",
        "title": title,
        "lat": f"{lat:.6f}" if lat is not None else "",
        "lon": f"{lon:.6f}" if lon is not None else "",
        "place": place,
        "data_type": guess_data_type(title + " " + descs),
        "formats": "|".join(a.get("formats") or []),
        "capture_date": date_of(a, "Collected"),
        "published_date": date_of(a, "Issued") or str(year),
        "provider_id": provider_id,
        "creators": creators,
        # The form of credit Open Heritage 3D asks for: creators, year, title, distributor, DOI.
        "credit_line": f"{creators} {year}: {title}. Distributed by {publisher}. https://doi.org/{doi}".strip(),
        "licence_id": lic,
        "licence_text": "; ".join(r.get("rights", "") for r in rights),
        "use_type": "link",
        "source_url": f"https://doi.org/{doi}",
        "doi": doi,
        "viewer_url": "",
        "download_url": "",
        "description": "",  # write our own; do not paste the source's text
        "date_added": today,
        "last_checked": "",
        "link_status": "",
        "licence_accessed_date": today,
        "review_status": review_status,
        "notes": "",
    }


# Fields we add or edit ourselves; a refresh keeps them rather than overwriting.
KEEP = ("site_id", "description", "date_added", "last_checked", "link_status", "notes")


def openheritage3d(summary_path=None):
    path = os.path.join(DATA, "imports", "openheritage3d.csv")
    old = {r["scan_id"]: r for r in read_csv(path)}
    rows = []
    for prefix in OH3D_PREFIXES:
        recs = fetch_all({"prefix": prefix, "state": "findable"})
        print(f"{prefix}: {len(recs)} records")
        rows += [to_row(r, "openheritage3d", "imported") for r in recs]
    if len(rows) < 0.8 * len(old):
        sys.exit(f"Only {len(rows)} records returned against {len(old)} before. "
                 "Not overwriting; check DataCite before trying again.")
    licence_changes, edits = [], []
    for r in rows:
        prev = old.get(r["scan_id"])
        if not prev:
            continue
        for f in KEEP:
            if prev.get(f):
                r[f] = prev[f]
        if prev.get("licence_text") == r["licence_text"]:
            r["licence_accessed_date"] = prev.get("licence_accessed_date") or r["licence_accessed_date"]
        else:
            licence_changes.append((r, prev))
        changed = [f for f in FIELDS if f not in KEEP + ("licence_accessed_date", "licence_text") and prev.get(f, "") != r[f]]
        if changed:
            edits.append((r, changed))
    rows.sort(key=lambda r: r["scan_id"])
    write_csv(path, rows, FIELDS)
    missing = sum(1 for r in rows if not r["lat"])
    print(f"{missing} records have no location and will be left off the map.")

    new_ids = {r["scan_id"] for r in rows}
    added = [r for r in rows if r["scan_id"] not in old]
    removed = [r for k, r in old.items() if k not in new_ids]
    if summary_path:
        write_summary(summary_path, rows, added, removed, licence_changes, edits)


def write_summary(path, rows, added, removed, licence_changes, edits):
    """A plain-language summary for the pull request."""
    def item(r):
        return f"- [{r['title']}]({r['source_url']}) ({r.get('place') or 'no location'}, {r['licence_id']})"
    out = [f"Monthly refresh of Open Heritage 3D records from DataCite: {len(rows)} records in total.", ""]
    for heading, items, fmt in (
        ("New datasets", added, item),
        ("No longer listed", removed, item),
        ("Licence changed", licence_changes,
         lambda p: f"- [{p[0]['title']}]({p[0]['source_url']}): {p[1].get('licence_text') or 'none'} → {p[0]['licence_text'] or 'none'}"),
        ("Other details changed", edits,
         lambda p: f"- [{p[0]['title']}]({p[0]['source_url']}): {', '.join(p[1])}"),
    ):
        out.append(f"### {heading} ({len(items)})")
        out += [fmt(x) for x in items[:100]] or ["None."]
        if len(items) > 100:
            out.append(f"- ... and {len(items) - 100} more")
        out.append("")
    out += ["Licence changes matter most: check them before merging. "
            "Records that are no longer listed will drop off the map when this is merged.", ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print(f"Wrote summary to {path}")


def in_box(row, box):
    if not row["lat"]:
        return False
    w, s, e, n = box
    return s <= float(row["lat"]) <= n and w <= float(row["lon"]) <= e


def search(box=None, per_query=1000):
    seen, rows = set(), []
    for q in SEARCH_QUERIES:
        recs = fetch_all({"query": q, "resource-type-id": "dataset"}, limit=per_query)
        kept = 0
        for rec in recs:
            if rec["attributes"].get("doi", "").split("/")[0] in OH3D_PREFIXES:
                continue  # already covered by the import
            row = to_row(rec, "", "candidate")
            if row["scan_id"] in seen:
                continue
            if row["lat"]:
                if box and not in_box(row, box):
                    continue
            else:
                # No coordinates: keep it only if it looks like heritage.
                a = rec["attributes"]
                text = (row["title"] + " " + " ".join(d.get("description") or "" for d in a.get("descriptions") or [])
                        + " " + " ".join(str(x.get("subject", "")) for x in a.get("subjects") or [])).lower()
                if box or not any(w in text for w in HERITAGE_WORDS):
                    continue
                row["review_status"] = "candidate_needs_location"
            pub = rec["attributes"].get("publisher") or ""
            row["provider_id"] = ""
            row["notes"] = f"publisher: {pub.get('name', '') if isinstance(pub, dict) else pub}; query: {q}"
            seen.add(row["scan_id"])
            rows.append(row)
            kept += 1
        print(f"{kept:4d} new records for: {q}")
    write_csv(os.path.join(DATA, "candidates", "datacite_search.csv"), rows, FIELDS)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["openheritage3d", "search"])
    ap.add_argument("--summary", help="openheritage3d: write a change summary (Markdown) to this file")
    ap.add_argument("--box", help="search: only records inside W,S,E,N (decimal degrees)")
    args = ap.parse_args()
    try:
        box = tuple(float(x) for x in args.box.split(",")) if args.box else None
        openheritage3d(args.summary) if args.mode == "openheritage3d" else search(box=box)
    except Blocked as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
