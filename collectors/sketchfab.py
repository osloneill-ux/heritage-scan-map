"""Find candidate heritage scans on Sketchfab through its official Data API (v3).

  python collectors/sketchfab.py                      # the default worldwide heritage searches
  python collectors/sketchfab.py --set wales          # a regional set
  python collectors/sketchfab.py --q "tintern abbey"  # one search of your own

Writes data/candidates/sketchfab.csv for a person to review. Nothing goes on the map
automatically, because Sketchfab models have no coordinates and many are not scans.

Ground rules for Sketchfab (see docs/SOURCES.md):
- Metadata and links only. Sketchfab's Terms of Use (section 5) bar collecting its content
  "for the purposes of publishing, distributing or otherwise making the content available
  to others to use, download or copy". We never copy models, thumbnails or descriptions.
- Embeds must use Sketchfab's own viewer, unaltered.
- Keep the volume small and hand-picked. If the index grows past a few hundred Sketchfab
  entries, ask Sketchfab first.
"""
import argparse
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, Blocked, get_json, guess_data_type, licence_id, read_csv, write_csv  # noqa: E402

API = "https://api.sketchfab.com/v3/search"
CATEGORY = "cultural-heritage-history"

# Worldwide heritage searches. Add or remove freely.
DEFAULT_QUERIES = [
    "lidar", "laser scan", "point cloud", "terrestrial laser scanning", "gaussian splat",
    "3dgs", "photogrammetry castle", "photogrammetry church", "photogrammetry temple",
    "cathedral", "abbey", "monastery", "mosque", "temple", "pagoda", "palace", "castle",
    "fortress", "hillfort", "megalith", "stone circle", "roman", "ruins", "archaeological site",
    "historic building", "listed building", "unesco world heritage", "heritage bim",
    "cyark", "historic england", "historic environment scotland",
]

# Optional regional sets: python collectors/sketchfab.py --set wales
QUERY_SETS = {"wales": [
    "wales castle", "wales church", "wales chapel", "wales abbey", "wales priory",
    "cymru", "eglwys", "capel", "castell", "welsh heritage", "wales hillfort",
    "wales cross", "wales lidar", "wales point cloud", "wales gaussian splat",
    "cadw", "rcahmw", "national trust wales",
]}

FIELDS = [
    "scan_id", "site_id", "title", "lat", "lon", "place", "data_type", "formats",
    "capture_date", "published_date", "provider_id", "creators", "credit_line",
    "licence_id", "licence_text", "use_type", "source_url", "doi", "viewer_url",
    "download_url", "description", "date_added", "last_checked", "link_status",
    "licence_accessed_date", "review_status", "notes",
]


def search(q, pages=2):
    params = {"type": "models", "categories": CATEGORY, "q": q, "count": 24}
    url, out = API, []
    for _ in range(pages):
        doc = get_json(url, params)
        params = None
        out.extend(doc.get("results", []))
        url = doc.get("next")
        if not url:
            break
    return out


def to_row(m, q):
    user = m.get("user") or {}
    name = user.get("displayName") or user.get("username") or ""
    lic = (m.get("license") or {}).get("label", "")
    # No licence label means the model is not downloadable: view on Sketchfab only.
    lic_id = licence_id(lic) if lic else "all-rights-reserved"
    tags = " ".join(t.get("name", "") for t in m.get("tags") or [])
    today = datetime.date.today().isoformat()
    url = f"https://sketchfab.com/3d-models/{m['uid']}"
    return {
        "scan_id": "sf-" + m["uid"],
        "site_id": "",
        "title": m.get("name", ""),
        "lat": "", "lon": "", "place": "",
        "data_type": guess_data_type(m.get("name", "") + " " + tags + " " + (m.get("description") or "")),
        "formats": "",
        "capture_date": "",
        "published_date": (m.get("publishedAt") or "")[:10],
        "provider_id": "sketchfab",
        "creators": name,
        "credit_line": f"\"{m.get('name', '')}\" by {name} on Sketchfab",
        "licence_id": lic_id,
        "licence_text": lic or "Not downloadable (view on Sketchfab only)",
        "use_type": "link",
        "source_url": url,
        "doi": "",
        "viewer_url": m.get("embedUrl", ""),
        "download_url": "",
        "description": "",
        "date_added": today,
        "last_checked": "",
        "link_status": "",
        "licence_accessed_date": today,
        "review_status": "candidate_needs_location",
        "notes": f"user: {user.get('profileUrl', '')}; downloadable: {m.get('isDownloadable')}; "
                 f"tags: {tags[:200]}; query: {q}",
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--q", help="a single search instead of the defaults")
    ap.add_argument("--set", choices=sorted(QUERY_SETS), help="a regional set of searches")
    ap.add_argument("--pages", type=int, default=2, help="pages of 24 per search (default 2)")
    args = ap.parse_args()
    path = os.path.join(DATA, "candidates", "sketchfab.csv")
    rows = {r["scan_id"]: r for r in read_csv(path)}  # keep earlier candidates and any review notes
    try:
        queries = [args.q] if args.q else QUERY_SETS[args.set] if args.set else DEFAULT_QUERIES
        for q in queries:
            found = search(q, args.pages)
            new = 0
            for m in found:
                if m.get("isAgeRestricted"):
                    continue
                sid = "sf-" + m["uid"]
                if sid not in rows:
                    rows[sid] = to_row(m, q)
                    new += 1
            print(f"{new:4d} new of {len(found):3d} for: {q}")
    except Blocked as e:
        print(e)
    write_csv(path, sorted(rows.values(), key=lambda r: r["title"].lower()), FIELDS)


if __name__ == "__main__":
    main()
