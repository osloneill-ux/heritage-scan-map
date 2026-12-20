"""Shared helpers for the collectors.

Every collector:
- uses an official API or open data feed, never a website's pages;
- identifies itself with a User-Agent that includes a contact address (HSM_CONTACT);
- waits between requests;
- stops on a 403 or 429 and does not try to get round it;
- stores metadata and links only, never the scan files themselves.
"""
import csv
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

PAUSE_SECONDS = 1.0
_last_request = 0.0


class Blocked(Exception):
    """The source has refused or rate-limited us. Stop; do not retry."""


def user_agent():
    contact = os.environ.get("HSM_CONTACT", "").strip()
    if not contact:
        sys.exit("Set HSM_CONTACT to the project's contact email before collecting, "
                 "e.g. export HSM_CONTACT=\"hello@example.org\". It is sent to the source in the "
                 "User-Agent so they can reach us; it is not stored in the code.")
    return f"HeritageScanMap/0.1 (+https://github.com/osloneill-ux/heritage-scan-map; {contact})"


def get_json(url, params=None, headers=None, retries=3):
    """GET a JSON document politely. Retries temporary server errors; never retries a refusal."""
    global _last_request
    if params:
        url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(params, safe="[],:*")
    h = {"User-Agent": user_agent(), "Accept": "application/json"}
    h.update(headers or {})
    for attempt in range(retries + 1):
        wait = PAUSE_SECONDS - (time.time() - _last_request)
        if wait > 0:
            time.sleep(wait)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=60) as r:
                _last_request = time.time()
                return json.load(r)
        except urllib.error.HTTPError as e:
            _last_request = time.time()
            if e.code in (401, 403, 429):
                raise Blocked(f"{e.code} from {url[:120]}. Stopping. Check the source's terms before trying again.")
            if e.code < 500 or attempt == retries:
                raise
        except (urllib.error.URLError, TimeoutError):
            _last_request = time.time()
            if attempt == retries:
                raise
        time.sleep(10 * (attempt + 1))  # temporary problem at the source: back off and try again


def write_csv(path, rows, fields):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for row in rows:
            w.writerow(row)
    print(f"Wrote {len(rows)} rows to {os.path.relpath(path, ROOT)}")


def read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# Licence wording seen in source metadata, mapped to the ids in data/licences.csv.
LICENCE_ALIASES = {
    "cc0": "CC0-1.0", "cc0-1.0": "CC0-1.0", "cc0 1.0": "CC0-1.0",
    "creative commons zero v1.0 universal": "CC0-1.0", "cc0 public domain": "CC0-1.0",
    "public domain": "CC0-1.0",
    "cc by": "CC-BY", "cc attribution": "CC-BY",
    "cc-by-4.0": "CC-BY-4.0", "creative commons attribution 4.0 international": "CC-BY-4.0",
    "cc-by-3.0": "CC-BY-3.0",
    "cc by-sa": "CC-BY-SA", "cc attribution-sharealike": "CC-BY-SA",
    "cc-by-sa-4.0": "CC-BY-SA-4.0",
    "cc by-nd": "CC-BY-ND", "cc attribution-noderivs": "CC-BY-ND",
    "cc-by-nd-4.0": "CC-BY-ND-4.0", "creative commons attribution no derivatives 4.0 international": "CC-BY-ND-4.0",
    "cc by-nc": "CC-BY-NC", "cc attribution-noncommercial": "CC-BY-NC",
    "cc-by-nc-4.0": "CC-BY-NC-4.0", "creative commons attribution non commercial 4.0 international": "CC-BY-NC-4.0",
    "cc by-nc-sa": "CC-BY-NC-SA", "cc attribution-noncommercial-sharealike": "CC-BY-NC-SA",
    "cc-by-nc-sa-4.0": "CC-BY-NC-SA-4.0",
    "creative commons attribution non commercial share alike 4.0 international": "CC-BY-NC-SA-4.0",
    "cc by-nc-nd": "CC-BY-NC-ND", "cc attribution-noncommercial-noderivs": "CC-BY-NC-ND",
    "cc-by-nc-nd-3.0": "CC-BY-NC-ND-3.0",
    "creative commons attribution non commercial no derivatives 3.0 unported": "CC-BY-NC-ND-3.0",
    "cc-by-nc-nd-4.0": "CC-BY-NC-ND-4.0",
    "creative commons attribution non commercial no derivatives 4.0 international": "CC-BY-NC-ND-4.0",
    "ogl-uk-3.0": "OGL-UK-3.0", "open government licence v3.0": "OGL-UK-3.0",
    "restricted": "restricted",
    "standard": "sketchfab-standard", "free standard": "sketchfab-standard", "editorial": "sketchfab-editorial",
}


def licence_id(*values):
    """Return the first recognised licence id from the given strings, or 'unknown'."""
    for v in values:
        if not v:
            continue
        key = str(v).strip().lower()
        if key in LICENCE_ALIASES:
            return LICENCE_ALIASES[key]
    return "unknown"


def guess_data_type(text):
    """Best guess at the capture method from free text. Reviewers should correct it."""
    t = (text or "").lower()
    if "splat" in t or "3dgs" in t or "radiance field" in t:
        return "3dgs"
    lidar = any(k in t for k in ("lidar", "laser scan", "laser scanner", "tls", "rtc360", "faro", "leica"))
    photo = any(k in t for k in ("photogrammetry", "structure from motion", "sfm", "images from", "photos"))
    aerial = any(k in t for k in ("aerial", "drone", "uav", "airborne"))
    if lidar and photo:
        return "lidar_and_photogrammetry"
    if lidar:
        return "aerial_lidar" if "airborne" in t else "terrestrial_lidar"
    if photo:
        return "aerial_photogrammetry" if aerial and "terrestrial" not in t else "photogrammetry"
    if "mesh" in t or "model" in t:
        return "mesh"
    return "unknown"
