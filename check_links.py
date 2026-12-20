"""Check that every link on the map still works.

  python check_links.py              # hand-curated scans (data/scans.csv), updates it in place
  python check_links.py --imports    # also check the bulk imports (slow; report only)

Writes data/link-report.csv. One request per second; stops on 429.
"""
import argparse
import csv
import datetime
import glob
import os
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "collectors"))
from common import DATA, read_csv, user_agent, write_csv  # noqa: E402


def status(url):
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": user_agent()})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return str(r.status)
    except urllib.error.HTTPError as e:
        if e.code in (403, 405):  # some hosts refuse HEAD; try a GET
            try:
                req = urllib.request.Request(url, headers={"User-Agent": user_agent()})
                with urllib.request.urlopen(req, timeout=30) as r:
                    return str(r.status)
            except urllib.error.HTTPError as e2:
                return str(e2.code)
        return str(e.code)
    except Exception as e:  # noqa: BLE001
        return f"error: {type(e).__name__}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--imports", action="store_true")
    args = ap.parse_args()
    today = datetime.date.today().isoformat()
    report = []
    files = [os.path.join(DATA, "scans.csv")]
    if args.imports:
        files += sorted(glob.glob(os.path.join(DATA, "imports", "*.csv")))
    for path in files:
        rows = read_csv(path)
        for r in rows:
            s = status(r["source_url"])
            time.sleep(1)
            if s == "429":
                print("Rate-limited; stopping.")
                break
            report.append({"scan_id": r["scan_id"], "url": r["source_url"], "status": s, "checked": today})
            if path.endswith("scans.csv") and "imports" not in path:
                r["link_status"], r["last_checked"] = s, today
        if path.endswith("scans.csv") and "imports" not in path and rows:
            write_csv(path, rows, list(rows[0].keys()))
    write_csv(os.path.join(DATA, "link-report.csv"), report, ["scan_id", "url", "status", "checked"])
    bad = [r for r in report if not r["status"].startswith(("2", "3"))]
    print(f"{len(report)} checked, {len(bad)} need attention.")


if __name__ == "__main__":
    main()
