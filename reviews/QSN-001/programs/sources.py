"""QSN-001 review: does the section that each statement links to hold what it is cited for?
usage: python3 -I sources.py SITE RLT_CLONE"""
import json, re, subprocess, sys
site, rlt = sys.argv[1:3]; r = json.load(open(site + "/records/rlt-qec-002.json")); commit = r["identity"]["commit"]
def section(url, label):
    path = url.split(commit + "/")[1]; t = subprocess.run(["git", "-C", rlt, "show", f"{commit}:{path}"], capture_output=True, check=True).stdout.decode()
    parts = dict(re.findall(r"^## (\d+)\. .*?\n(.*?)(?=^## \d+\. |\Z)", t, re.M | re.S)); return path, "\n".join(parts[n] for n in re.findall(r"\d+", label.split("section")[1]))
LEVEL = {"CERTIFICATE_CHECKED": "**V**", "REVIEWED_ARGUMENT": "**R**", "REPORTED_BY_SOURCE": "K (Lean), reported"}
WANT = {"C1": [["d_X"], ["x¹⁰"]], "P1": [["| Z₇ ⊆ B₁"], ["| rank ∂2 = 41"], ["| k = 8"]], "P2": [["| **d_X ≤ 10**"]], "P3": [["| **F8**", "| **d_X ≥ 8"]], "P4": [["| **8 ≤ d_X ≤ 10**"]], "P5": [["| `base_logical_floor` (Lean)"]],
        "E1": [["Census routes 1 and 2"], ["| Builder |"], ["Standalone checker"], ["| Regression tests |"]]}
bad = 0
for lane, rows in r["lanes"].items():
    for s in rows:
        path, text = section(s["source"]["url"], s["source"]["label"])
        for any_of in WANT[s["id"]]:
            hit = [l for l in text.splitlines() if any(a in l for a in any_of)]
            good = bool(hit) and (lane != "proof" or LEVEL[s["status"]] in " ".join(hit)); bad += not good
            print(f"{'found  ' if good else 'MISSING'} {s['id']} {any_of[0]!r} in {s['source']['label']}")
print(f"{bad} missing"); sys.exit(bad != 0)
