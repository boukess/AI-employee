"""Offline ranking. stdin: JSON array of candidate objects; stdout: ranked JSON.
All percentile fields 0..1, measured within comparable cohorts. No network calls.
"""
import json
import math
import sys

WEIGHTS = {"velocity_pct": .25, "acceleration_pct": .15, "audience_fit": .20,
           "hook_quality": .20, "originality": .20}

def rank(items):
    out = []
    seen = set()
    for c in items:
        key = c.get("fingerprint")
        if not key or key in seen or c.get("rights_status") != "verified" or not c.get("rights_reference"):
            continue
        if c.get("editorial_qa") != "pass":
            continue
        vals = {k: c.get(k) for k in WEIGHTS}
        present = {k: v for k,v in vals.items() if isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and 0 <= v <= 1}
        coverage = sum(WEIGHTS[k] for k in present)
        if coverage < .6:
            continue
        score = sum(WEIGHTS[k]*v for k,v in present.items())
        seen.add(key)
        out.append(dict(c, score=round(100*score,2), coverage=round(coverage,2), missing=sorted(set(WEIGHTS)-set(present))))
    return sorted(out,key=lambda c:(-c["score"],c["fingerprint"]))

if __name__ == "__main__":
    print(json.dumps(rank(json.load(sys.stdin)),indent=2))
