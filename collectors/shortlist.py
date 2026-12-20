"""Rank the candidate lists so reviewers start with the most promising entries.

  python collectors/shortlist.py

Reads data/candidates/datacite_search.csv and data/candidates/sketchfab.csv and writes
shortlist_datacite.csv and shortlist_sketchfab.csv next to them, best first, with a score
and the reasons for it. Nothing is published; a person still checks every row.

A candidate scores well when it is clearly a scan (lidar, point cloud, laser scan,
photogrammetry, splat), clearly heritage (church, castle, monument...), has an open licence,
and already has a location.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, read_csv, write_csv  # noqa: E402

CAPTURE = {
    "lidar": 3, "laser scan": 3, "laser scanning": 3, "terrestrial laser": 3, "point cloud": 3,
    "pointcloud": 3, "gaussian splat": 3, "3dgs": 3, "splat": 2, "e57": 3, "laz": 3, "las": 1,
    "photogrammetry": 2, "structure from motion": 2, "sfm": 1, "scan": 1, "drone": 1, "uav": 1,
    "faro": 2, "leica": 2, "rtc360": 3, "matterport": 1,
}
HERITAGE = {
    "heritage": 2, "historic": 2, "archaeolog": 2, "monument": 2, "listed": 2, "scheduled": 2,
    "world heritage": 3, "unesco": 3, "castle": 2, "castell": 2, "church": 2, "eglwys": 2,
    "chapel": 2, "capel": 2, "cathedral": 2, "abbey": 2, "priory": 2, "monastery": 2,
    "temple": 2, "mosque": 2, "synagogue": 2, "palace": 2, "fort": 1, "hillfort": 2,
    "tomb": 2, "megalith": 2, "stone circle": 2, "cross": 1, "roman": 1, "medieval": 2,
    "ruin": 1, "manor": 1, "mill": 1, "bridge": 1, "cadw": 3, "rcahmw": 3,
}
NOT_SCANS = ("artifact", "artefact", "coin", "pottery", "sherd", "bone", "skull", "fossil",
             "figurine", "lowpoly", "low poly", "game asset", "reconstruction", "fantasy",
             "minecraft", "printable", "stl")
OPEN = {"CC0-1.0", "CC-BY", "CC-BY-3.0", "CC-BY-4.0", "CC-BY-SA", "CC-BY-SA-4.0", "OGL-UK-3.0"}
NC = {"CC-BY-NC", "CC-BY-NC-4.0", "CC-BY-NC-SA", "CC-BY-NC-SA-4.0", "CC-BY-NC-ND",
      "CC-BY-NC-ND-3.0", "CC-BY-NC-ND-4.0", "CC-BY-ND", "CC-BY-ND-4.0"}


def has(text, term):
    return re.search(r"(?<![a-z])" + re.escape(term), text) is not None


def score(row):
    notes = re.sub(r";?\s*query:.*$", "", row.get("notes") or "")  # the search words prove nothing
    text = " ".join([row.get("title") or "", notes, row.get("data_type") or ""]).lower()
    reasons, s = [], 0
    cap = [t for t in CAPTURE if has(text, t)]
    her = [t for t in HERITAGE if has(text, t)]
    bad = [t for t in NOT_SCANS if has(text, t)]
    if cap:
        s += min(6, sum(CAPTURE[t] for t in cap))
        reasons.append("scan: " + ", ".join(cap[:3]))
    if her:
        s += min(6, sum(HERITAGE[t] for t in her))
        reasons.append("heritage: " + ", ".join(her[:3]))
    if bad:
        s -= 4
        reasons.append("probably not a site scan: " + ", ".join(bad[:2]))
    if row.get("lat"):
        s += 2
        reasons.append("has location")
    lic = row.get("licence_id", "")
    if lic in OPEN:
        s += 2
        reasons.append("open licence")
    elif lic in NC:
        s += 1
        reasons.append("non-commercial licence")
    return s, "; ".join(reasons)


def main():
    for name in ("datacite_search", "sketchfab"):
        rows = read_csv(os.path.join(DATA, "candidates", f"{name}.csv"))
        if not rows:
            print(f"No {name}.csv yet; run its collector first.")
            continue
        for r in rows:
            r["score"], r["reasons"] = score(r)
        seen, unique = set(), []
        for r in rows:  # repositories often hold several versions of one dataset
            key = (r["title"].strip().lower(), (r.get("creators") or "").lower())
            if key not in seen:
                seen.add(key)
                unique.append(r)
        rows = [r for r in unique if r["score"] >= 6]
        rows.sort(key=lambda r: (-r["score"], r["title"].lower()))
        fields = ["score", "reasons", "title", "source_url", "licence_id", "creators", "data_type",
                  "lat", "lon", "published_date", "scan_id", "notes"]
        out = "shortlist_datacite.csv" if name == "datacite_search" else "shortlist_sketchfab.csv"
        write_csv(os.path.join(DATA, "candidates", out), rows, fields)


if __name__ == "__main__":
    main()
