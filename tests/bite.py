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
    ("dim text", C, "footer,.muted,dt,.id,#direction{color:#94a3b8}", "footer,.muted,dt,.id,#direction{color:#475569}", "P4"),
    ("long digests overflow", C, "dd{margin:0;overflow-wrap:anywhere}", "dd{margin:0;white-space:nowrap}", "P4"),
    ("a word unexplained", J, 'TIMEOUT:"The run hit its time limit.",', 'TIMEOUT:"",', "P5"),
    ("motto changed", H, "Specific observations of quantum relationships.", "Quantum results.", "U1"),
    ("builder skips file digests", T, 'need(sha(files[f"{folder}/{n}"]) == d,', "need(True,", "I2"),
    ("builder skips the manifest pin", T, "need(sha(m) == digest and len(want) == count,", "need(True,", "I2"),
    ("builder accepts any level", T, "need(found == expected,", "need(True,", "I3"),
    ("builder skips the audit rows", T, "need(r in text[doc].splitlines(),", "need(True,", "I3"),
    # correction 001: R1 to R5 put back, then the other new rules
    ("P3 linked to 002a again", T, '"P3": (B, (7, 8), ["*If (i) every cycle of weight ≤ 7", "| **F8** for the base complex, X sector"])', '"P3": (A, (4, 8), [])', "S1"),
    ("search audit linked to 002b again", T, '"E1": (A, (12,), ["**Independent execution audit of `790d45d`**", *AUDIT[A]])', '"E1": (B, (13,), [])', "S1"),
    ("two executions share a source", T, '"E1": (A, (12,), ["**Independent execution audit of `790d45d`**", *AUDIT[A]])', '"E1": (B, (13,), [])', "S4"),
    ("builder cites without looking", T, "need(any(l.startswith(row) for l in lines),", "need(True,", "S2"),
    ("level left off the page", J, '["Level in the source",s.level||""],', "", "S3"),
    ("level and status may differ", J, "&&LEVELS[p.level]===p.status);", ");", "S3"),
    ("open question without its statement", T, "P4 leaves 8, 9 and 10.", "It is 8, 9 or 10.", "S5"),
    ("status words said to be copied", T, "each status word is translated from", "each status word is copied from", "S6"),
    ("AI authorship left out", T, "Claude, an AI system by Anthropic, wrote", "Others wrote", "S6"),
    ("no word on missing observations", H, "No physical observation is recorded on this site yet.", "", "D1"),
    ("motto called a result", H, "names the direction of this research", "is what this page shows", "D1"),
    ("absence claimed beside an observation", J, "if(r.lanes.observation.length)", "if(false)", "D2"),
    ("large text overflows", C, "h2,h3{line-height:1.35;overflow-wrap:anywhere}", "h2,h3{line-height:1.35}", "V1"),
    ("low links", C, "#record a{display:inline-block;padding:3px 0}", "", "V2"),
    ("k unexplained", T, " Here k is the dimension of the space of cycles when boundaries count as zero.", "", "V3"),
    ("equality unmarked", J, 'exact:"Equality"', 'exact:""', "V3"),
    ("circles allowed", J, "!restsOn(i,p.id)&&", "", "V4"),
    ("parts hidden", J, '["Rests on",(s.combines||[]).join(", ")],', "", "V4"),
    ("written argument unlisted", T, ', "a short written argument, reviewed, that such a certificate rules out a boundary (section 4.3)"', "", "V5"),
    ("a second record admitted", J, "||index.records.length!==1", "", "G1")]
tmp = Path(tempfile.mkdtemp(prefix="qsn-bite-")); ok = True
for n, (name, f, old, new, only) in enumerate(CASES):
    d = tmp / str(n); shutil.copytree(ROOT, d, ignore=shutil.ignore_patterns(".git", "__pycache__", "docs"))
    t = (d / f).read_text(); assert t.count(old) == 1, (name, t.count(old)); (d / f).write_text(t.replace(old, new))
    if f == T and only[0] in "SV" and only != "S2": subprocess.run([sys.executable, "-I", str(d / T), "--source", sys.argv[sys.argv.index("--source") + 1]], check=True, capture_output=True)  # rebuild, so that the altered text reaches the record
    r = subprocess.run([sys.executable, str(ROOT / "tests/controls.py"), *sys.argv[1:], "--site", str(d), "--only", only], capture_output=True, text=True)
    m = re.search(rf"^{only} +(\w+) *(.*)", r.stdout, re.M); good = bool(m) and m[1] == "FAIL"; ok &= good
    print(f"{'caught' if good else 'MISSED'}  {name} ({only}): {(m[2] if m else r.stderr[-200:])[:110]}")
shutil.rmtree(tmp); print(f"{len(CASES)} altered copies\nQSN_001_BITE={'PASS' if ok else 'FAIL'}"); sys.exit(not ok)
