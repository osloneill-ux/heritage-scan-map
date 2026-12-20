"""Match mapped scans to heritage sites on Wikidata.

  python collectors/wikidata_sites.py            # suggest matches -> data/candidates/site_matches.csv
  python collectors/wikidata_sites.py --apply    # also add strong matches to data/sites.csv
                                                 # and set site_id on the matching scans

For each scan with a location and no site yet, it asks the Wikidata Query Service for items
within 1 km and scores them by how well their name matches the scan title, then by distance.
A match is "strong" when a distinctive word of the title appears in the item's name and the
item is within 1 km. Weaker matches are listed for a person to check.

Wikidata is CC0. The site record gets the English name, the Welsh name where Wikidata has one,
the name in the item's own language (native label), its heritage designation and the Q-number.
One query per scan, one second apart (Wikidata Query Service usage policy).
"""
import argparse
import csv
import glob
import math
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, Blocked, get_json, read_csv, write_csv  # noqa: E402

ENDPOINT = "https://query.wikidata.org/sparql"
RADIUS_KM = 1.0

QUERY = """
SELECT ?item ?en ?cy ?native ?dist ?desigLabel ?whs ?country ?countryLabel ?lat ?lon WHERE {
  SERVICE wikibase:around { ?item wdt:P625 ?loc .
    bd:serviceParam wikibase:center "Point(%(lon)s %(lat)s)"^^geo:wktLiteral .
    bd:serviceParam wikibase:radius "%(radius)s" . bd:serviceParam wikibase:distance ?dist . }
  ?item rdfs:label ?en FILTER(lang(?en) = "en")
  OPTIONAL { ?item rdfs:label ?cy FILTER(lang(?cy) = "cy") }
  OPTIONAL { ?item wdt:P1705 ?native }
  OPTIONAL { ?item wdt:P1435 ?desig }
  OPTIONAL { ?item wdt:P757 ?whs }
  OPTIONAL { ?item wdt:P17 ?country }
  BIND(geof:latitude(?loc) AS ?lat) BIND(geof:longitude(?loc) AS ?lon)
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en,mul". }
} ORDER BY ?dist LIMIT 400
"""

STOP = set("""a an and the of in at on to for from by with de del della di da do dos das du des la le les el los
lo il al et und der die das von zu y e o st saint san santa santo site area project scan scans lidar
photogrammetry model point cloud data dataset terrestrial aerial survey documentation digital 3d phase
part section north south east west upper lower old new great main complex group ruins ruin
street road boulevard avenue square city town village county province district national park
november december january february march april may june july august september october 2017 2018
2019 2020 2021 2022 2023 2024 2025 2026 derivatives interior exterior""".split())

SITE_FIELDS = ["site_id", "name_en", "name_local", "lat", "lon", "location_precision", "site_type",
               "period", "country", "region", "designation", "designation_ref", "wikidata", "notes"]
MATCH_FIELDS = ["scan_id", "scan_title", "strength", "qid", "name_en", "name_cy", "name_native",
                "distance_m", "designation", "world_heritage", "country", "shared_words", "lat", "lon"]


def words(text):
    return {w for w in re.findall(r"[^\W\d_]{3,}", (text or "").lower()) if w not in STOP}


def best_match(scan, rows):
    """Score nearby items by distinctive shared words, then designation, then distance.

    A word that appears in many nearby names (e.g. the town name) says little, so each shared
    word counts 1 / (number of nearby names containing it). "Strong" needs a shared word found
    in no more than 3 nearby names, and at least a third of the item's own name words matched.
    """
    title = words(scan["title"])
    names = [words(b["en"]["value"]) for b in rows]
    freq = {}
    for n in names:
        for w in n:
            freq[w] = freq.get(w, 0) + 1
    best, best_score = None, -1.0
    for b, name in zip(rows, names):
        shared = title & name
        dist = float(b["dist"]["value"])
        score = sum(10 / freq[w] for w in shared) + 3 * (len(shared) / len(name) if name else 0)
        score += (2 if "desigLabel" in b else 0) + (3 if "whs" in b else 0) - dist
        if score > best_score:
            distinctive = {w for w in shared if freq[w] <= 3}
            strong = bool(distinctive) and name and len(shared) / len(name) >= 1 / 3
            best, best_score = (b, distinctive if strong else set(), dist, shared), score
    return best


def query(lat, lon):
    q = QUERY % {"lat": lat, "lon": lon, "radius": RADIUS_KM}
    doc = get_json(ENDPOINT + "?" + urllib.parse.urlencode({"query": q, "format": "json"}),
                   headers={"Accept": "application/sparql-results+json"})
    # collapse duplicates (one row per designation)
    seen = {}
    for b in doc["results"]["bindings"]:
        seen.setdefault(b["item"]["value"], b)
    return list(seen.values())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apply", action="store_true", help="add strong matches to sites.csv and the scans")
    ap.add_argument("--limit", type=int, help="only the first N scans (for testing)")
    ap.add_argument("--workers", type=int, default=1, help="lookups at once (default 1; a run of 3 hit Wikidata's rate limit)")
    args = ap.parse_args()

    files = [os.path.join(DATA, "scans.csv")] + sorted(glob.glob(os.path.join(DATA, "imports", "*.csv")))
    sites_path = os.path.join(DATA, "sites.csv")
    sites = {r["site_id"]: r for r in read_csv(sites_path)}
    matches_path = os.path.join(DATA, "candidates", "site_matches.csv")
    done = {r["scan_id"]: r for r in read_csv(matches_path)}  # don't re-query earlier results

    todo = []
    for path in files:
        for r in read_csv(path):
            if r.get("lat") and r.get("lon") and not r.get("site_id") and r["scan_id"] not in done:
                todo.append(r)
    if args.limit is not None:  # --limit 0 applies earlier results without new lookups
        todo = todo[:args.limit]
    print(f"{len(todo)} scans to match ({len(done)} matched on earlier runs).")

    from concurrent.futures import ThreadPoolExecutor

    def lookup(scan):
        return scan, query(scan["lat"], scan["lon"])

    try:
      with ThreadPoolExecutor(max_workers=max(1, min(args.workers, 5))) as pool:
        for i, (scan, rows) in enumerate(pool.map(lookup, todo), 1):
            m = best_match(scan, rows)
            out = {"scan_id": scan["scan_id"], "scan_title": scan["title"], "strength": "none"}
            if m:
                b, distinctive, dist, shared = m
                out.update({
                    "strength": "strong" if distinctive else "weak",
                    "qid": b["item"]["value"].rsplit("/", 1)[-1],
                    "name_en": b["en"]["value"],
                    "name_cy": b.get("cy", {}).get("value", ""),
                    "name_native": b.get("native", {}).get("value", ""),
                    "distance_m": round(dist * 1000),
                    "designation": b.get("desigLabel", {}).get("value", ""),
                    "world_heritage": b.get("whs", {}).get("value", ""),
                    "country": b.get("countryLabel", {}).get("value", ""),
                    "shared_words": " ".join(sorted(shared)),
                    "lat": b.get("lat", {}).get("value", ""),
                    "lon": b.get("lon", {}).get("value", ""),
                })
            done[scan["scan_id"]] = out
            if i % 25 == 0:
                print(f"  {i}/{len(todo)}")
                write_csv(matches_path, list(done.values()), MATCH_FIELDS)
    except Blocked as e:
        print(e)
    write_csv(matches_path, sorted(done.values(), key=lambda r: r["scan_title"].lower()), MATCH_FIELDS)
    strong = [m for m in done.values() if m["strength"] == "strong"]
    print(f"{len(strong)} strong, {sum(m['strength'] == 'weak' for m in done.values())} weak, "
          f"{sum(m['strength'] == 'none' for m in done.values())} with nothing nearby.")

    if not args.apply:
        return
    # Only apply matches that are close and clearly a heritage place, not the town, island or river
    # around it: a designation or World Heritage status, or at least two shared name words.
    sure = [m for m in strong if m["distance_m"] and int(m["distance_m"]) <= 600 and
            (m["designation"] or m["world_heritage"] or len(m["shared_words"].split()) >= 2)]
    print(f"Applying {len(sure)} of {len(strong)} strong matches; the rest stay in site_matches.csv for review.")
    by_scan = {m["scan_id"]: m for m in sure}
    for m in sure:
        sid = "wd-" + m["qid"]
        if sid not in sites:
            sites[sid] = {
                "site_id": sid, "name_en": m["name_en"],
                "name_local": m["name_cy"] or (m["name_native"] if m["name_native"] != m["name_en"] else ""),
                "lat": m["lat"], "lon": m["lon"], "location_precision": "exact",
                "country": m["country"], "designation": m["designation"] or
                ("World Heritage Site" if m["world_heritage"] else ""),
                "wikidata": m["qid"], "notes": "from Wikidata (CC0); check",
            }
    write_csv(sites_path, sorted(sites.values(), key=lambda r: r["site_id"]), SITE_FIELDS)
    for path in files:
        rows = read_csv(path)
        if not rows:
            continue
        changed = 0
        for r in rows:
            m = by_scan.get(r["scan_id"])
            if m and not r.get("site_id"):
                r["site_id"] = "wd-" + m["qid"]
                changed += 1
        if changed:
            with open(path, newline="", encoding="utf-8") as f:
                fields = next(csv.reader(f))
            write_csv(path, rows, fields)
            print(f"Linked {changed} scans to sites in {os.path.relpath(path, DATA)}")


if __name__ == "__main__":
    main()
