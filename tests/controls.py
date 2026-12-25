#!/usr/bin/env python3
"""Run the 23 QSN-001 controls and the 15 of correction 001. Needs git, bash, Python 3.10+, the playwright package, Chrome or Chromium, and nginx for U3.

    python3 tests/controls.py --source RLT_CLONE --kept DIR [--browser PATH] [--site DIR] [--only ID,ID] [--out FILE]

--kept holds clones named rlt, rlt-rv and sister, for U2. --site names another copy of the site, for the runs that must fail.
P6 opens the source links over the network. All test records are made here, and live in temporary folders.
"""
import argparse, copy, hashlib, http.server, importlib.util, json, re, shutil, subprocess, sys, tempfile, threading, urllib.request
from functools import partial
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("--source", required=True); p.add_argument("--kept"); p.add_argument("--browser"); p.add_argument("--site", default=str(HERE.parent)); p.add_argument("--only"); p.add_argument("--out")
A = p.parse_args(); SITE = Path(A.site).resolve()
SHIPPED = ["index.html", "record.js", "style.css", "records/index.json", "records/rlt-qec-002.json"]
LIVE, LIVE_SHA = "64da582a3285b129c00a459c67b441b646552c26", "92dd7da2cfcee14338690d016a99c82b95057560babe4aea94bdfdf18f32ef1b"
sha = lambda b: hashlib.sha256(b).hexdigest()
CONTROLS = {}; control = lambda f: CONTROLS.setdefault(f.__name__, f)
LANES = ["convention", "proof", "execution", "observation"]
WORDS = re.compile(r"\b(STATED|KERNEL_CHECKED|CERTIFICATE_CHECKED|REVIEWED_ARGUMENT|REPORTED_BY_SOURCE|NONE_RECORDED|OBSERVED|PASS|FAIL|DEVIATION|UNSUPPORTED|TIMEOUT|INCONCLUSIVE|BLOCKED|INCOMPLETE|NOT_RUN|VERIFIED|ACCEPTED)\b")
UNREADABLE = "The record could not be read, so no status is shown."
spec = importlib.util.spec_from_file_location("build_record", SITE / "tools/build_record.py"); B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
FILES = B.read(A.source); RECORD = json.loads((SITE / "records/rlt-qec-002.json").read_text())


def refused(files, because):
    try:
        B.outputs(files)
    except B.Refused as e:
        assert because in str(e), f"refused for another reason: {e}"; return
    raise AssertionError(f"accepted; expected a refusal about {because}")


@control
def I1():
    made = B.outputs(B.read(A.source)); assert {f.name for f in (SITE / "records").iterdir()} == set(made)
    for n, b in made.items(): assert (SITE / "records" / n).read_bytes() == b, n
    return "both files identical"


@control
def I2():
    names = [n for n in FILES if n.startswith("research/") and not n.endswith("MANIFEST.sha256")]; assert len(names) == 12
    for n in names:
        b = bytearray(FILES[n]); b[len(b) // 2] ^= 1; refused(dict(FILES, **{n: bytes(b)}), "digest differs from the manifest")
    n = names[0]; folder = n.rsplit("/", 1)[0]; b = FILES[n] + b"\n"; m = FILES[f"{folder}/MANIFEST.sha256"].decode().replace(sha(FILES[n]), sha(b)).encode()
    refused(dict(FILES, **{n: b, f"{folder}/MANIFEST.sha256": m}), "manifest differs from the pin")
    return "12 files, and one manifest rewritten to match its altered file"


@control
def I3():
    n = 0
    for key, (doc, claim, lv) in B.LEVELS.items():
        t = FILES[doc].decode(); rows = [l for l in t.splitlines() if l.startswith("| " + claim) and len(l.strip("|").split(" | ")) == 4]; assert len(rows) == 1; row = rows[0]
        cells = row.split(" | "); other = "**V**" if lv != "V" else "**R**"; cells[2] = other
        refused(dict(FILES, **{doc: t.replace(row, " | ".join(cells)).encode()}), "has level"); refused(dict(FILES, **{doc: t.replace(row + "\n", "").encode()}), "0 level rows"); n += 2
    for doc, rows in B.AUDIT.items():
        for r in rows: refused(dict(FILES, **{doc: FILES[doc].decode().replace(r + "\n", "").encode()}), "audit row"); n += 1
    return f"{n} altered tables"


@control
def I4():
    d = Path(tempfile.mkdtemp()); shutil.copytree(SITE / "records", d / "records"); f = d / "records/rlt-qec-002.json"
    f.write_text(f.read_text().replace('"status": "REVIEWED_ARGUMENT"', '"status": "KERNEL_CHECKED"', 1))
    r = subprocess.run([sys.executable, "-I", str(SITE / "tools/build_record.py"), "--source", A.source, "--check", "--records", str(d / "records")], capture_output=True, text=True)
    shutil.rmtree(d); assert r.returncode == 1 and "differs from the rebuilt file" in r.stdout, r.stdout
    unreadable(Site(lambda d: (d / "records/rlt-qec-002.json").write_text((d / "records/rlt-qec-002.json").read_text().replace('"status": "CERTIFICATE_CHECKED",\n    "level": "V"', '"status": "KERNEL_CHECKED",\n    "level": "K"', 1))))


@control
def I5():
    d = Path(tempfile.mkdtemp())
    subprocess.run(f"git -C '{A.source}' archive {B.COMMIT} research/qec-002a research/qec-002b | tar -x -C '{d}'", shell=True, check=True)
    out = {}
    for m, want in {"002a": ["(46 masks)", "checker: ACCEPT", "tests: Ran"], "002b": ["files equal MANIFEST.sha256 (7 files)", "accepted RLT-QEC-002a evidence unchanged", "builder reproduces", "checker: ACCEPT", "tests: Ran"]}.items():
        r = subprocess.run(["bash", str(d / f"research/qec-{m}/reproduce.sh")], capture_output=True, text=True); assert r.returncode == 0, r.stdout[-400:]; out[m] = r.stdout
        for w in want: assert w in r.stdout, (m, w, r.stdout)
    shutil.rmtree(d); line = next(l for l in out["002b"].splitlines() if "checker:" in l)
    for w in ["rank d2 = 41, rank d1 = 41", "k = 8,", "cycle of weight 10 outside im d2"]: assert w in line, (w, line)
    return line.strip()[:240] + " | source comparisons SKIPPED, no upstream checkout given"


# ---- page
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


class Site:
    def __init__(self, edit=None, **context):
        self.dir = Path(tempfile.mkdtemp(prefix="qsn-")); self.options = context; (self.dir / "records").mkdir()
        for f in SHIPPED: shutil.copy(SITE / f, self.dir / f)
        if edit: edit(self.dir)
    def __enter__(self):
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(self.dir))); threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}/"; self.context = BROWSER.new_context(**self.options); self.page = self.context.new_page(); self.page.set_default_timeout(5000)
        self.requests, self.external, self.console = [], [], []; self.context.on("request", lambda r: self.requests.append(r.url)); self.page.on("console", lambda m: self.console.append(m.text))
        self.context.route(lambda u: not u.startswith(self.url), lambda r: (self.external.append(r.request.url), r.abort())); return self
    def __exit__(self, *a): self.context.close(); self.server.shutdown(); shutil.rmtree(self.dir)
    def open(self):
        self.page.goto(self.url); self.page.wait_for_selector("#record[data-ready]"); return self.page.inner_text("body")
    def lane(self, k): return self.page.locator(f'[data-lane="{k}"]')
    def row(self, i): return self.page.locator("ul.statements>li").filter(has=self.page.locator(".id", has_text=re.compile(f"^{i}$")))


def with_record(change, **k):
    """The site with a changed record and a matching index, so that only the record rules can refuse it."""
    r = copy.deepcopy(RECORD); change(r); b = json.dumps(r).encode()
    def edit(d): (d / "records/rlt-qec-002.json").write_bytes(b); (d / "records/index.json").write_text(json.dumps({"format": "quantum-records/1", "records": [{"file": "rlt-qec-002.json", "sha256": sha(b)}]}))
    return Site(edit, **k)


def unreadable(site):
    with site as s:
        t = s.open(); assert UNREADABLE in t, "a status was shown"; assert not WORDS.search(t), WORDS.search(t)


find = lambda r, i: next(s for l in r["lanes"].values() for s in l if s["id"] == i)
SOURCE = RECORD["lanes"]["proof"][0]["source"]
OBS = {"id": "T1", "status": "OBSERVED", "text": "A measured value.", "basis": "A test record.", "source": SOURCE, "origin": "device", "device": "Test chip A", "date": "2026-01-02", "raw_data_sha256": "a" * 64, "analysis": "Mean of 100 runs.", "uncertainty": "0.02, one standard deviation"}
def add_obs(**k):
    def f(r): r["lanes"]["observation"] = [{**OBS, **k}]; r["empty"] = {}
    return f


@control
def L1():
    with Site() as s:
        t = s.open(); assert UNREADABLE not in t, "unreadable"
        assert [e.get_attribute("data-lane") for e in s.page.locator("[data-lane]").all()] == LANES
        used = {k: set(s.lane(k).locator(".status").all_inner_texts()) for k in LANES}
        assert used == {"convention": {"STATED"}, "proof": {"CERTIFICATE_CHECKED", "REVIEWED_ARGUMENT", "REPORTED_BY_SOURCE"}, "execution": {"PASS"}, "observation": {"NONE_RECORDED"}}, used
        outside = s.page.evaluate("""()=>{const c=document.body.cloneNode(true);c.querySelectorAll('[data-lane]').forEach(e=>e.remove());return c.textContent}""")
        assert not WORDS.search(outside) and not re.search(r"\b\d+\s*(of|/)\s*\d+\b|overall|verdict|\bverified\b", outside, re.I), "a result outside the lanes"


@control
def L2():
    for i, w in [("P1", "PASS"), ("P2", "OBSERVED"), ("E1", "CERTIFICATE_CHECKED"), ("E1", "KERNEL_CHECKED"), ("C1", "PASS"), ("E1", "Pass"), ("P5", "NONE_RECORDED")]:
        unreadable(with_record(lambda r: find(r, i).update(status=w)))
    unreadable(with_record(lambda r: r["lanes"]["proof"].append(r["lanes"]["execution"].pop())))
    return "8 cases"


@control
def L3():
    for c in [dict(origin="simulator"), dict(origin="execution"), dict(device="Aer simulator"), dict(device="noise emulator")]: unreadable(with_record(add_obs(**c)))
    def move(r): r["lanes"]["observation"] = [{**r["lanes"]["execution"][0], "status": "OBSERVED"}]; r["lanes"]["execution"] = []; r["empty"] = {"execution": "None."}
    unreadable(with_record(move)); unreadable(with_record(lambda r: find(r, "E1").update(kind="simulation", status="OBSERVED")))
    with with_record(add_obs()) as s: assert "OBSERVED" in s.open()        # a complete observation is readable, so the refusals above mean something
    with with_record(lambda r: find(r, "E1").update(kind="simulation")) as s: s.open(); assert "Simulation, which is a computation" in s.lane("execution").inner_text()
    return "6 cases, 2 readable counterparts"


@control
def L4():
    for k in ["device", "date", "raw_data_sha256", "analysis", "uncertainty"]:
        unreadable(with_record(add_obs(**{k: ""}))); unreadable(with_record(lambda r: (add_obs()(r), r["lanes"]["observation"][0].pop(k))))
    with with_record(add_obs(status="REPORTED_BY_SOURCE", device="", raw_data_sha256="")) as s: assert UNREADABLE not in s.open()
    return "5 fields, each empty and each missing"


@control
def L5():
    for m in ["native_decide", "bv_decide"]:
        unreadable(with_record(lambda r: find(r, "P5").update(methods=[m])))
        with with_record(lambda r: find(r, "P5").update(methods=[m], trusts=["the Lean compiler"])) as s: s.open(); t = s.row("P5").inner_text(); assert m in t and "the Lean compiler" in t


@control
def L6():
    def change(r): r["contradictions"] = [{"proof": "P2", "execution": "E1", "text": "The program returned another value."}]
    with with_record(change) as s:
        s.open(); a, b = s.row("P2").inner_text(), s.row("E1").inner_text()
        assert "CERTIFICATE_CHECKED" in a and "Contradicted by E1: The program returned another value." in a and "PASS" in b and "Contradicted by P2" in b
    unreadable(with_record(lambda r: r.update(contradictions=[{"proof": "E1", "execution": "P2", "text": "x"}])))


@control
def L7():
    with Site() as s: s.open(); t = s.lane("observation").inner_text(); assert t.count("NONE_RECORDED") >= 1 and "No device, qubit or error rate was measured" in t
    for k in LANES: unreadable(with_record(lambda r: r["lanes"].pop(k)))
    unreadable(with_record(lambda r: r.update(empty={}))); unreadable(with_record(lambda r: r["empty"].update(proof="None.")))
    return "6 cases"


@control
def L8():
    with Site() as s:
        s.open(); low, up, both = (s.row(i).inner_text() for i in ("P3", "P2", "P4"))
        assert "d_X ≥ 8" in low and "REVIEWED_ARGUMENT" in low and "Lower bound" in low and "CERTIFICATE_CHECKED" in up and "Upper bound" in up and "REVIEWED_ARGUMENT" in both and "CERTIFICATE_CHECKED" not in both
    for w in ("CERTIFICATE_CHECKED", "KERNEL_CHECKED"): unreadable(with_record(lambda r: find(r, "P4").update(status=w, level=w[0].replace("C", "V"))))


@control
def L9():
    bad = re.compile(r"\b(code )?distance (is|of|=)|exact (value|minimum)|d_X = |hardware|\bqubits? (chip|device)|quantum computer", re.I)
    with Site() as s:
        s.open(); inside = s.page.inner_text(".open"); rest = s.page.evaluate("""()=>{const c=document.body.cloneNode(true);c.querySelectorAll('.open,details').forEach(e=>e.remove());return c.textContent}""")
        assert not bad.search(rest), bad.search(rest); assert all(x in inside for x in ["exact value of d_X", "distance of the 90-qubit code", "360-qubit", "RLT kernel", "O-1 to O-8"])


@control
def P1():
    with Site() as s:
        s.open(); [e.click() for e in s.page.locator("summary").all()]; s.page.mouse.wheel(0, 9000); s.page.wait_for_timeout(200)
        assert not s.external and all(u.startswith(s.url) for u in s.requests), s.external
        assert s.page.evaluate("async()=>[localStorage.length,sessionStorage.length,document.cookie.length,(await indexedDB.databases()).length,(await caches.keys()).length]") == [0] * 5 and not s.context.cookies()


@control
def P2():
    x = '<img src=x onerror="window.hit=1"><b>bold</b>'
    def change(r): r.update(title=x, summary=x); find(r, "P1").update(text=x, trusts=[x]); r["open"][0] = x
    with with_record(change) as s: t = s.open(); assert t.count(x) == 5 and s.page.locator("#record img,#record b").count() == 0 and s.page.evaluate("window.hit") is None
    def inject(d): f = d / "index.html"; f.write_text(f.read_text().replace("</body>", '<script>window.hit=1</script><img src="data:," onerror="window.hit=2"><script src="https://example.com/x.js"></script></body>'))
    with Site(inject) as s: s.open(); assert s.page.evaluate("window.hit") is None and not s.external and any("Content Security Policy" in c for c in s.console)


@control
def P3():
    for f in ("records/rlt-qec-002.json", "records/index.json", "record.js"):
        with Site(lambda d: (d / f).unlink()) as s: s.page.goto(s.url); s.page.wait_for_timeout(300); assert not WORDS.search(s.page.inner_text("body")), f
    unreadable(Site(lambda d: (d / "records/index.json").write_text("{"))); unreadable(Site(lambda d: (d / "records/rlt-qec-002.json").write_bytes((d / "records/rlt-qec-002.json").read_bytes() + b" ")))
    with Site(java_script_enabled=False) as s: s.page.goto(s.url); t = s.page.inner_text("body"); assert "needs JavaScript" in t and not WORDS.search(t)


CONTRAST = """()=>{const lum=c=>{const v=c.map(x=>{x/=255;return x<=.03928?x/12.92:((x+.055)/1.055)**2.4});return .2126*v[0]+.7152*v[1]+.0722*v[2]},rgb=s=>s.match(/[\\d.]+/g).map(Number);
const bad=[];const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);while(w.nextNode()){const e=w.currentNode.parentElement;if(!w.currentNode.data.trim()||!e.checkVisibility()||e.closest("script,noscript"))continue;
let b=e,bg=[0,0,0,0];while(b&&(bg=rgb(getComputedStyle(b).backgroundColor),bg[3]===0))b=b.parentElement;const x=lum(rgb(getComputedStyle(e).color)),y=lum(bg||[16,21,28]),r=(Math.max(x,y)+.05)/(Math.min(x,y)+.05);if(r<4.5)bad.push([w.currentNode.data.trim().slice(0,40),r]);}return bad}"""


@control
def P4():
    for width in (320, 390, 1280):
        with Site(viewport={"width": width, "height": 800}) as s:
            s.open(); s.page.evaluate("document.querySelectorAll('details').forEach(e=>e.open=true)")
            assert s.page.evaluate("document.documentElement.scrollWidth<=innerWidth"), f"sideways scrolling at {width}"
            bad = s.page.evaluate(CONTRAST); assert not bad, (width, bad)
            tops = [s.lane(k).bounding_box()["y"] for k in LANES]; assert tops == sorted(tops)
            want = s.page.evaluate("""()=>{let n=0;for(const e of document.querySelectorAll("a,summary"))e.dataset.t=n++;scrollTo(0,0);return n}"""); seen = []
            for _ in range(want):
                s.page.keyboard.press("Tab"); seen.append(s.page.evaluate("document.activeElement.dataset.t")); assert s.page.evaluate("getComputedStyle(document.activeElement).outlineStyle!=='none'"), "no focus outline"
            assert seen == [str(i) for i in range(want)], (width, seen)
    return "320, 390 and 1280, all details open"


@control
def P5():
    listed = dict(convention=["STATED"], proof=["KERNEL_CHECKED", "CERTIFICATE_CHECKED", "REVIEWED_ARGUMENT", "REPORTED_BY_SOURCE", "NONE_RECORDED"],
        execution=["PASS", "FAIL", "DEVIATION", "UNSUPPORTED", "TIMEOUT", "INCONCLUSIVE", "BLOCKED", "INCOMPLETE", "NOT_RUN", "NONE_RECORDED"], observation=["OBSERVED", "REPORTED_BY_SOURCE", "NONE_RECORDED"])
    with Site() as s:
        s.open(); [e.click() for e in s.page.locator("summary").all()]
        for k, w in listed.items():
            d = s.lane(k).locator("details dl"); assert d.locator("dt").all_inner_texts() == w, k; assert all(len(t) > 15 and t.endswith(".") for t in d.locator("dd").all_inner_texts())


@control
def P6():
    with Site() as s: s.open(); links = sorted({e.get_attribute("href") for e in s.page.locator("#record a").all()})
    ours = [u for u in links if u.startswith(B.REPO)]; review = getattr(B, "REVIEW", None); assert len(links) == len(ours) + 1 + bool(review) and B.UPSTREAM in links and (not review or review in links) and all(re.search(r"/(blob|tree)/[0-9a-f]{40}(/|$)", u) for u in links)
    for u in ours:
        path = u.split(B.COMMIT + "/")[1]; assert subprocess.run(["git", "-C", A.source, "cat-file", "-e", f"{B.COMMIT}:{path}"]).returncode == 0, path
    seen = json.loads((HERE / "links-opened.json").read_text()); assert set(links) == set(seen["links"]) and all(v == "opened" for v in seen["links"].values()), "links changed since they were last opened"
    return f"{len(links)} links opened signed out on {seen['date']}, recorded in links-opened.json"


@control
def U1():
    old = subprocess.run(["git", "-C", str(HERE.parent), "show", f"{LIVE}:index.html"], capture_output=True, check=True).stdout; assert sha(old) == LIVE_SHA
    with Site(lambda d: (d / "old.html").write_bytes(old)) as s:
        s.page.goto(s.url + "old.html"); want = [e.inner_text() for e in s.page.locator("body>*").all()]
        s.open(); got = [e.inner_text() for e in s.page.locator("body>*:not(main):not(script)").all()]; assert got == want, got
    return "heading, motto, both paragraphs and footer"


@control
def U2():
    kept = json.loads((HERE / "preserved.json").read_text())
    for repo, refs in kept.items():
        out = subprocess.run(["git", "-C", str(Path(A.kept) / repo), "ls-remote", "origin"], capture_output=True, text=True, check=True).stdout; now = {l.split("\t")[1]: l.split("\t")[0] for l in out.splitlines()}
        for ref, commit in refs.items(): assert now.get("refs/heads/" + ref) == commit, (repo, ref, now.get("refs/heads/" + ref))
    return f"{sum(map(len, kept.values()))} branches at their recorded commits"


@control
def U3():
    r = subprocess.run(["sh", str(SITE / "tests/deploy_rehearsal.sh")], capture_output=True, text=True); assert r.returncode == 0 and "DEPLOY_REHEARSAL=PASS" in r.stdout and "ok    the 779-byte page is back" in r.stdout, r.stdout[-900:] + r.stderr[-300:]
    return f"{r.stdout.count('ok    ')} checks on a private nginx"


# ---- correction 001
NEW = json.loads((HERE / "correction-001.json").read_text())
statements = lambda r: [s for l in r["lanes"].values() for s in l]


def cited(s):
    """The text of the sections that a statement's link names, read at the commit in the link."""
    repo, commit, path = re.fullmatch(r"https://github\.com/thinkthoughts/([a-z-]+)/blob/([0-9a-f]{40})/(.+)", s["source"]["url"]).groups()
    t = subprocess.run(["git", "-C", {"rlt": A.source, "quantum": str(HERE.parent)}[repo], "show", f"{commit}:{path}"], capture_output=True, check=True).stdout.decode()
    parts = {m[1]: m[2] for m in re.finditer(r"^## ((?:\d+)|(?:[^\n]+))(?:\. [^\n]*)?\n(.*?)(?=^## |\Z)", t, re.M | re.S)}; label = s["source"]["label"]
    names = re.findall(r"\d+", label.split("section")[1]) if "section" in label else [label.split(": ", 1)[1]]
    return "\n".join(parts[n] for n in names)


@control
def S1():
    have = {s["id"]: s for s in statements(RECORD)}; assert set(have) == set(NEW["sources"]), set(have) ^ set(NEW["sources"]); missing = []
    for i, rows in NEW["sources"].items():
        lines = cited(have[i]).splitlines(); missing += [(i, need[0]) for need in rows if not any(all(x in l for x in need) for l in lines)]
    assert not missing, missing
    return f"{sum(map(len, NEW['sources'].values()))} texts found for {len(have)} statements"


@control
def S2():
    n = 0
    for i, (doc, sections, rows) in B.CITES.items():
        t = FILES[doc].decode()
        for row in rows:
            line = next(l for l in t.splitlines() if l.startswith(row)); gone = t.replace(line + "\n", ""); moved = gone + "\n## 99. Elsewhere\n\n" + line + "\n"
            for x in (gone, moved):
                try: B.outputs(dict(FILES, **{doc: x.encode()}))
                except B.Refused: n += 1
                else: raise AssertionError(f"{i}: accepted without {row!r} in its sections")
        for other in [(B.A if doc == B.B else B.B, sections, rows), (doc, (3,), rows)]:
            keep = B.CITES[i]; B.CITES[i] = other
            try: refused(FILES, "is not in section")
            finally: B.CITES[i] = keep
            n += 1
    return f"{n} cases"


@control
def S3():
    want = {"P1": "V", "P2": "V", "P3": "R", "P4": "R", "P5": "K (Lean), reported", "P6": "V"}
    with Site() as s:
        s.open()
        for i, l in want.items(): assert f"Level in the source\n{l}\n" in s.row(i).inner_text() + "\n", (i, s.row(i).inner_text())
    for i, l in [("P1", "R"), ("P3", "V"), ("P5", "V"), ("P2", "")]: unreadable(with_record(lambda r: find(r, i).update(level=l)))
    unreadable(with_record(lambda r: find(r, "P3").update(status="CERTIFICATE_CHECKED")))
    return "6 levels, 5 refused pairs"


@control
def S4():
    runs = RECORD["lanes"]["execution"]; urls = [s["source"]["url"] + s["source"]["label"] for s in runs]; assert len(set(urls)) == len(runs) > 1, "executions share a source"
    for s in runs:
        ids = re.findall(r"\b[0-9a-f]{7}\b", s["basis"]); t = cited(s) if s["id"] != "E3" else subprocess.run(["git", "-C", str(HERE.parent), "show", s["source"]["url"].split("/blob/")[1].replace("/", ":", 1)], capture_output=True, text=True, check=True).stdout
        assert ids and all(x in t for x in ids), (s["id"], ids)


@control
def S5():
    for o in RECORD["open"]:
        if re.search(r"d_X", o) and re.search(r"\b(8|9|10)\b", o): assert re.search(r"\bP4\b", o), o


@control
def S6():
    t, c = RECORD["text_origin"], RECORD["credit"]; assert "copied" not in t and "translated" in t and "assigned" in t, t
    assert re.search(r"Claude[^.]*wrote", c) and re.search(r"ChatGPT[^.]*audit", c), c


NOTE = "No physical observation is recorded on this site yet."
MOTTO = "Specific observations of quantum relationships"


@control
def D1():
    broken = lambda d: (d / "records/index.json").write_text("{")
    for k in (dict(), dict(java_script_enabled=False), dict(edit=broken)):
        with Site(**k) as s:
            s.page.goto(s.url); s.page.wait_for_timeout(400); assert s.page.inner_text("h2 >> nth=0") == MOTTO + "."
            n = s.page.locator("#direction"); assert n.is_visible(); t = n.inner_text(); assert MOTTO in t and "direction" in t and NOTE in t, t
            assert s.page.evaluate("()=>{const m=document.querySelector('main');return m.firstElementChild.id==='direction'&&m.previousElementSibling.textContent.includes('Resist illiteracy')}")
    return "3 states"


@control
def D2():
    with with_record(add_obs()) as s: t = s.open(); assert UNREADABLE not in t and "OBSERVED" in t and NOTE not in t


@control
def V1():
    for width in (320, 390, 1280):
        with Site(viewport={"width": width, "height": 800}) as s:
            s.open(); s.page.evaluate("document.querySelectorAll('details').forEach(e=>e.open=true);document.body.style.fontSize='200%'"); w = s.page.evaluate("document.documentElement.scrollWidth"); assert w <= width, (width, w)


@control
def V2():
    for width in (320, 390, 1280):
        with Site(viewport={"width": width, "height": 800}) as s:
            s.open(); low = s.page.evaluate("[...document.querySelectorAll('a,summary')].map(e=>[e.textContent,e.getBoundingClientRect().height]).filter(x=>x[1]<24)"); assert not low, (width, low[:3])


@control
def V3():
    with Site() as s:
        s.open(); c = s.row("C1").inner_text(); assert "A cycle is" in c and "A boundary is" in c, c
        k = s.row("P6").inner_text(); assert "90 − 41 − 41 = 8" in k and "k is" in k and "Kind\nEquality" in k, k; assert "rank" not in s.row("P1").inner_text()


@control
def V4():
    with Site() as s:
        s.open(); assert "Rests on\nP1\n" in s.row("P3").inner_text() and "Rests on\nP2, P3\n" in s.row("P4").inner_text()
    for i, c in [("P1", ["P3"]), ("P3", ["P3"]), ("P3", ["P9"]), ("P3", ["E1"]), ("P2", ["P3"])]: unreadable(with_record(lambda r: find(r, i).update(combines=c)))
    return "5 refused"


@control
def V5():
    for i in ("P2", "P3", "P6"): assert any("written" in t and "argument" in t for t in find(RECORD, i)["trusts"]), i


@control
def G1():
    def edit(d): f = d / "records/index.json"; x = json.loads(f.read_text()); x["records"] *= 2; f.write_text(json.dumps(x))
    unreadable(Site(edit))


@control
def W1():
    d = Path(tempfile.mkdtemp()); c = d / "copy"; shutil.copytree(SITE, c, ignore=shutil.ignore_patterns(".git", "__pycache__")); shutil.copytree(HERE, c / "tests", dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__")); files = lambda: {str(f.relative_to(c)) for f in c.rglob("*")}
    before = files(); r = subprocess.run([sys.executable, str(c / "tests/controls.py"), "--source", str(Path(A.source).resolve()), "--only", "I1"], capture_output=True, text=True); left = files() - before; shutil.rmtree(d)
    assert re.search(r"^I1 +PASS", r.stdout, re.M), r.stdout + r.stderr[-300:]; assert not left, left


roster = json.loads((HERE / "controls.json").read_text())["controls"] | NEW["controls"]; assert set(CONTROLS) == set(roster), set(CONTROLS) ^ set(roster)
rows = {}
with sync_playwright() as pw:
    BROWSER = pw.chromium.launch(**({"executable_path": A.browser} if A.browser else {})); version = BROWSER.version
    for i in roster:
        if A.only and i not in A.only.split(","): rows[i] = {"result": "NOT_RUN"}; continue
        try: note = CONTROLS[i](); rows[i] = {"result": "PASS", **({"note": note} if note else {})}
        except (Exception, StopIteration) as e: rows[i] = {"result": "FAIL", "note": f"{type(e).__name__}: {e}"[:500]}
        print(f"{i:4}{rows[i]['result']:8}{'' if rows[i]['result'] == 'PASS' else rows[i].get('note', '')}")
    BROWSER.close()
r = [v["result"] for v in rows.values()]; verdict = "FAIL" if "FAIL" in r else "INCOMPLETE" if "NOT_RUN" in r else "PASS"
print(f"{r.count('PASS')} of {len(r)}\nQSN_001={verdict}")
if A.out: Path(A.out).write_text(json.dumps({"verdict": verdict, "kind": "developer run", "browser": version, "shipped": {f: sha((SITE / f).read_bytes()) for f in SHIPPED}, "controls": rows}, indent=1, ensure_ascii=False) + "\n")
sys.exit(verdict != "PASS")
