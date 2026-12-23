"""Check the Wikidata matching rule against matches a person has already reviewed.

  python tests/test_wikidata_rule.py

tests/wikidata_reviewed_matches.csv holds matches from the December 2026 run, labelled 'right'
or 'wrong' by hand. The rule must stop most wrong ones without holding back many right ones.
If you change sure_match() in collectors/wikidata_sites.py, run this and update the limits.
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "collectors"))
from wikidata_sites import sure_match  # noqa: E402

MIN_WRONG_STOPPED = 16   # of 23
MAX_RIGHT_HELD = 5       # of 242

rows = list(csv.DictReader(open(os.path.join(HERE, "wikidata_reviewed_matches.csv"), encoding="utf-8")))
wrong = [r for r in rows if r["label"] == "wrong"]
right = [r for r in rows if r["label"] == "right"]
stopped = [r for r in wrong if not sure_match(r)[0]]
held = [r for r in right if not sure_match(r)[0]]
print(f"Wrong matches stopped: {len(stopped)} of {len(wrong)}")
for r in wrong:
    if r not in stopped:
        print(f"  still applied: {r['scan_title'][:60]} -> {r['name_en']}")
print(f"Right matches held back for review: {len(held)} of {len(right)}")
for r in held:
    print(f"  held: {r['scan_title'][:60]} -> {r['name_en']} ({sure_match(r)[1]})")
if len(stopped) < MIN_WRONG_STOPPED or len(held) > MAX_RIGHT_HELD:
    sys.exit("The matching rule got worse; see above.")
