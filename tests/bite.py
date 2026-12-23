#!/usr/bin/env python3
"""Do the QSN-001 controls bite? Runs them on altered copies of the site. Same arguments as controls.py."""
import re, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
J, H, C, T = "record.js", "index.html", "style.css", "tools/build_record.py"
CASES = [  # name, file, old text, new text, control that must fail
    ("lanes in another order", J, "...LANES.map(lane)", "...[...LANES].reverse().map(lane)", "L1"),
    ("an overall result is shown", J, "so there is no result for the record as a whole.", "and overall the record is VERIFIED.", "L1"),
    ("any status in any lane", J, "need(Object.hasOwn(words,s.status)&&", "need(LANES.some(l=>Object.hasOwn(l[3],s.status))&&", "L2"),
    ("a simulator may observe", J, 'need(["device","nature"].includes(o.origin));', "", "L3"),
    ("a simulator named as the device", J, "&&!/simulat|emulat/i.test(o.device)", "", "L3"),
    ("no uncertainty needed", J, "text(o.device,o.date,o.analysis,o.uncertainty);", "text(o.device,o.date,o.analysis);", "L4"),
    ("no raw data needed", J, "hex(o.raw_data_sha256,64);}", "}", "L4"),
    ("compiler trust left out", J, "need(p.trusts.includes(COMPILER));", ";", "L5"),
    ("contradiction hidden", J, "...against(s),", "", "L6"),
    ("a lane may be missing", J, "keys(r.lanes,LANES.map(l=>l[0]));", "for(const l of LANES)r.lanes[l[0]]??=[];", "L7"),
    ("interval stronger than its parts", J, "&&STRENGTH.indexOf(p.status)<=STRENGTH.indexOf(all[i].s.status)", "", "L8"),
    ("exact value claimed", J, "Each lane has its own evidence", "The code distance is 10. Each lane has its own evidence", "L9"),
    ("another site is contacted", J, '"use strict";', '"use strict";new Image().src="https://example.com/x";', "P1"),
    ("visit stored", J, 'place.dataset.ready="yes";', 'localStorage.setItem("seen","1");place.dataset.ready="yes";', "P1"),
    ("text set as HTML", J, "for(const c of [content].flat())e.append(c);", "for(const c of [content].flat())typeof c==='string'?e.insertAdjacentHTML('beforeend',c):e.append(c);", "P2"),
    ("no content security policy", H, 'http-equiv="Content-Security-Policy"', 'name="x"', "P2"),
    ("digest unchecked", J, "if(digest!==row.sha256)", "if(false)", "I4"),
    ("unreadable record shown as PASS", J, "so no status is shown.", "last result PASS.", "P3"),
    ("dim text", C, "footer,.muted,dt,.id{color:#94a3b8}", "footer,.muted,dt,.id{color:#475569}", "P4"),
    ("long digests overflow", C, "dd{margin:0;overflow-wrap:anywhere}", "dd{margin:0;white-space:nowrap}", "P4"),
    ("a word unexplained", J, 'TIMEOUT:"The run hit its time limit.",', 'TIMEOUT:"",', "P5"),
    ("motto changed", H, "Specific observations of quantum relationships.", "Quantum results.", "U1"),
    ("builder skips file digests", T, 'need(sha(files[f"{folder}/{n}"]) == d,', "need(True,", "I2"),
    ("builder skips the manifest pin", T, "need(sha(m) == digest and len(want) == count,", "need(True,", "I2"),
    ("builder accepts any level", T, "need(found == expected,", "need(True,", "I3"),
    ("builder skips the audit rows", T, "need(r in text[doc].splitlines(),", "need(True,", "I3")]
tmp = Path(tempfile.mkdtemp(prefix="qsn-bite-")); ok = True
for n, (name, f, old, new, only) in enumerate(CASES):
    d = tmp / str(n); shutil.copytree(ROOT, d, ignore=shutil.ignore_patterns(".git", "__pycache__", "docs"))
    t = (d / f).read_text(); assert t.count(old) == 1, (name, t.count(old)); (d / f).write_text(t.replace(old, new))
    r = subprocess.run([sys.executable, str(ROOT / "tests/controls.py"), *sys.argv[1:], "--site", str(d), "--only", only], capture_output=True, text=True)
    m = re.search(rf"^{only} +(\w+) *(.*)", r.stdout, re.M); good = bool(m) and m[1] == "FAIL"; ok &= good
    print(f"{'caught' if good else 'MISSED'}  {name} ({only}): {(m[2] if m else r.stderr[-200:])[:110]}")
shutil.rmtree(tmp); print(f"{len(CASES)} altered copies\nQSN_001_BITE={'PASS' if ok else 'FAIL'}"); sys.exit(not ok)
