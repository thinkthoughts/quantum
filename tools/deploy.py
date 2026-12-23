#!/usr/bin/env python3
"""Deploy one commit of quantum.sister.now on its server, with backup, nginx security headers, live checks and rollback.

    sudo python3 -I tools/deploy.py plan     --webroot DIR --commit 40_HEX                      shows what would change; changes nothing
    sudo python3 -I tools/deploy.py install  --webroot DIR --commit 40_HEX --backup NEW_DIR     on any failed check it rolls back by itself
    sudo python3 -I tools/deploy.py rollback --backup DIR

Run from a root-owned clone that holds the commit. It writes the five site files, one nginx snippet and one include line in the
server block of quantum.sister.now. sister.now and its record are fetched before and after, and any difference counts as a failure.
Give --webroot: the folder that serves quantum.sister.now. Needs Python 3.10, git, curl and nginx.
Adapted from sister's tools/deploy.py at 7fa57ee5630e.
"""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

SITE, OTHERS = "quantum.sister.now", {"sister.now": ["", "records.js", "records/index.json", "records/rlt-rl-001bd.json"]}
NEEDED = 50 * 2**20  # free bytes on each disk that is written
ASSETS = ["record.js", "style.css", "records/index.json", "records/rlt-qec-002.json"]
FILES = ASSETS + ["index.html"]  # index.html goes last on install and first on rollback
HERE = Path(__file__).resolve().parent
sha = lambda b: hashlib.sha256(b).hexdigest()


class Stop(Exception):
    pass


def need(ok, why):
    if not ok:
        raise Stop(why)


def run(*a, ok=True):
    r = subprocess.run([str(x) for x in a], capture_output=True)
    need(not ok or r.returncode == 0, f"{' '.join(map(str, a[:4]))}: {(r.stderr or r.stdout).decode(errors='replace').strip()[-600:]}")
    return r


def write(path, data, like):
    """Replace a file in one step, with the owner of `like`. A link is followed, so that sites-enabled links stay links."""
    path = Path(os.path.realpath(path)); st = os.stat(like)
    t = path.with_name(f".{path.name}.new-{os.getpid()}")
    try:
        t.write_bytes(data); os.chmod(t, 0o644 if not path.exists() else path.stat().st_mode & 0o777)
        if os.geteuid() == 0:
            os.chown(t, st.st_uid, st.st_gid)
        os.replace(t, path)
    finally:
        t.unlink(missing_ok=True)


# ---- nginx
TOKEN = re.compile(r'''#[^\n]*|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[{};]|(?:\\.|\$\{|[^\s{};"'#\\]|(?<=[^\s{};])#)(?:\\.|\$\{[^}]*\}|[^\s{};\\])*''', re.S)


def server_blocks(text):
    """(position after the opening brace, directives anywhere inside) for each server block."""
    out, stack, words, begun = [], [], [], None
    for m in TOKEN.finditer(text):
        t = m[0]
        if t[0] == "#":
            continue
        if t == "{":
            stack.append({"name": words[:1], "at": m.end(), "got": []}); words = []
        elif t == "}":
            need(stack, "unbalanced braces"); b = stack.pop(); words = []
            if b["name"] == ["server"]:
                out.append((b["at"], b["got"]))
            elif stack:
                stack[-1]["got"] += b["got"]
        elif t == ";":
            if stack:
                stack[-1]["got"].append(words)
            words = []
        else:
            words.append(t.strip("\"'"))
    need(not stack, "unbalanced braces")
    return out


def find_block(a):
    """The one server block that names this site and serves the web root."""
    dump = run(*a.nginx, "-T").stdout.decode()
    files = list(dict.fromkeys(re.findall(r"^# configuration file (.+):$", dump, re.M)))
    hits = []
    for f in files:
        text = Path(f).read_text()
        for at, got in server_blocks(text):
            names = [n for d in got if d[:1] == ["server_name"] for n in d[1:]]
            roots = {os.path.realpath(d[1]) for d in got if d[:1] == ["root"]}
            if SITE in names and a.webroot in roots:
                hits.append((f, at, names, got, text))
    need(len(hits) == 1, f"{len(hits)} server blocks name {SITE} and serve {a.webroot}; expected one")
    f, at, names, got, text = hits[0]
    need(not set(names) & set(OTHERS), f"the server block is shared with {list(OTHERS)}")
    return f, at, got, text


def with_include(a, block):
    f, at, got, text = block
    if ["include", str(a.snippet)] in got:
        return text
    return text[:at] + f"\n    include {a.snippet};" + text[at:]


def reload(a):
    run(*a.nginx, "-t"); run(*a.reload)


# ---- live checks
def fetch(a, host, path=""):
    """Status, headers and body as nginx on this machine serves them, with the certificate checked."""
    r = run("curl", "-sS", "-m", "20", "-D", "/dev/stderr", *a.curl, f"{a.scheme}://{host}{a.port}/{path}")
    head = r.stderr.decode(errors="replace").replace("\r", "").strip().split("\n\n")[-1].split("\n")
    return head[0].split()[1], sorted(h for h in head[1:] if not h.lower().startswith("date:")), sha(r.stdout)


def others(a):
    return {f"{h}/{f}": json.loads(json.dumps(fetch(a, h, f))) for h, fs in OTHERS.items() for f in fs}


def expected_headers():
    return {k.lower(): v for k, v in re.findall(r'^add_header (\S+) "(.*)" always;$', (HERE / "quantum-headers.conf").read_text(), re.M)}


def verify(a, files, before):
    want = expected_headers()
    for attempt in range(20):  # nginx finishes a reload in the background
        try:
            for f in ["", *files]:
                status, head, body = fetch(a, SITE, f); h = {}
                for x in head:
                    k, _, v = x.partition(":"); h.setdefault(k.lower(), []).append(v.strip())
                need(status == "200" and body == sha(files[f or "index.html"]), f"live /{f} differs from the commit ({status})")
                for k, v in want.items():
                    need(h.get(k) == [v], f"live /{f}: header {k} is {h.get(k)}")
            break
        except Stop:
            if attempt == 19:
                raise
            time.sleep(.5)
    need(others(a) == before, f"{list(OTHERS)} changed")


# ---- commands
def prepare(a):
    need(re.fullmatch(r"[0-9a-f]{40}", a.commit or ""), "give the full 40-character commit")
    git = ["git", "-C", HERE.parent]
    need(run(*git, "rev-parse", "HEAD").stdout.decode().strip() == a.commit and not run(*git, "status", "--porcelain").stdout, "this clone is at another commit, or has changes")
    files = {f: run(*git, "show", f"{a.commit}:{f}").stdout for f in FILES}
    index = Path(a.webroot, "index.html")
    need(index.is_file() and b"<title>quantum.sister.now</title>" in index.read_bytes(), f"{index} is missing or belongs to another site")
    for f in FILES:
        need(not Path(a.webroot, f).is_symlink(), f"{f} is a link in the web root")
    block = find_block(a)
    return files, block


def plan(a):
    files, block = prepare(a); now = fetch(a, SITE)
    print(f"commit        {a.commit}\nweb root      {a.webroot}\nnginx file    {block[0]}\ninclude line  {'present already' if with_include(a, block) == block[3] else 'to be added at the top of the server block'}\nsnippet       {a.snippet}")
    for f in FILES:
        p = Path(a.webroot, f); print(f"{'same   ' if p.is_file() and p.read_bytes() == files[f] else 'replace' if p.exists() else 'add    '}       {f}")
    print(f"live page     HTTP {now[0]}, {'equal to' if now[2] == sha(Path(a.webroot, 'index.html').read_bytes()) else 'DIFFERENT FROM'} the file in the web root")
    for h, v in others(a).items():
        print(f"left alone    {h}: HTTP {v[0]}, page {v[2][:12]}")
    print("PLAN ONLY, nothing changed")


def install(a):
    files, block = prepare(a); before = others(a)
    need(fetch(a, SITE)[2] == sha(Path(a.webroot, "index.html").read_bytes()), "the live page is served from somewhere else")
    b = Path(a.backup).absolute()
    need(not b.exists(), f"{b} exists already"); need(not str(os.path.realpath(b.parent)).startswith(a.webroot), "keep the backup outside the web root")
    for d in (a.webroot, next(x for x in b.parents if x.exists())):
        free = shutil.disk_usage(d).free
        need(free >= NEEDED, f"only {free // 2**20} MiB free at {d}; {NEEDED // 2**20} needed")
    b.mkdir(parents=True, mode=0o700); (b / "files/records").mkdir(parents=True)
    kept = {}
    for f in FILES:
        p = Path(a.webroot, f)
        if p.is_file():
            shutil.copy2(p, b / "files" / f); kept[f] = sha((b / "files" / f).read_bytes())
    (b / "nginx.conf.before").write_text(block[3])
    snippet = Path(a.snippet); old = snippet.read_text() if snippet.exists() else None
    after = with_include(a, block)
    state = {"commit": a.commit, "webroot": a.webroot, "files": kept, "nginx_file": block[0], "nginx_before": sha(block[3].encode()), "nginx_after": sha(after.encode()),
             "snippet": str(snippet), "snippet_before": old, "others": before}
    (b / "state.json").write_text(json.dumps(state, indent=1)); print(f"backup        {b}")
    try:
        Path(a.webroot, "records").mkdir(exist_ok=True); st = os.stat(Path(a.webroot, "index.html"))
        os.chmod(Path(a.webroot, "records"), 0o755)
        if os.geteuid() == 0:
            os.chown(Path(a.webroot, "records"), st.st_uid, st.st_gid)
        for f in FILES:
            write(Path(a.webroot, f), files[f], Path(a.webroot, "index.html"))
        snippet.parent.mkdir(exist_ok=True); write(snippet, (HERE / "quantum-headers.conf").read_bytes(), snippet.parent)
        if after != block[3]:
            write(block[0], after.encode(), os.path.realpath(block[0]))
        reload(a); verify(a, files, before)
    except (Stop, OSError, KeyboardInterrupt) as e:
        print(f"FAILED: {e or type(e).__name__}\nrolling back"); restore(a, b); raise Stop("the previous deployment is back")
    print(f"live files    {len(files)} match the commit, each with {len(expected_headers())} security headers\nleft alone    {', '.join(OTHERS)}: identical before and after\nDEPLOYED {a.commit}")


def restore(a, b):
    s = json.loads((b / "state.json").read_text()); root = s["webroot"]; text = (b / "nginx.conf.before").read_text()
    need(sha(text.encode()) == s["nginx_before"] and all(sha((b / "files" / f).read_bytes()) == d for f, d in s["files"].items()), "the backup has changed")
    now = sha(Path(s["nginx_file"]).read_bytes())
    need(now in (s["nginx_before"], s["nginx_after"]), f"{s['nginx_file']} was edited after the deployment; remove its line `include {s['snippet']};` by hand")
    for f in ["index.html", *ASSETS]:
        p = Path(root, f)
        if f in s["files"]:
            write(p, (b / "files" / f).read_bytes(), Path(root, "index.html")); shutil.copystat(b / "files" / f, p)
        else:
            p.unlink(missing_ok=True)
    try:
        Path(root, "records").rmdir()
    except OSError:
        pass
    if now != s["nginx_before"]:
        write(s["nginx_file"], text.encode(), os.path.realpath(s["nginx_file"]))
    if s["snippet_before"] is None:
        Path(s["snippet"]).unlink(missing_ok=True)
    else:
        write(s["snippet"], s["snippet_before"].encode(), Path(s["snippet"]).parent)
    reload(a)
    for attempt in range(20):
        if fetch(a, SITE)[2] == s["files"]["index.html"]:
            break
        time.sleep(.5)
    else:
        raise Stop("the previous page is in place, and nginx serves something else")
    print(f"ROLLED BACK   live page {s['files']['index.html']}\nleft alone    {', '.join(OTHERS)}: {'as before the deployment' if others(a) == s['others'] else 'DIFFERS from before the deployment, please look'}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=["plan", "install", "rollback"]); p.add_argument("--commit"); p.add_argument("--backup")
    p.add_argument("--webroot", required=True); p.add_argument("--snippet", default="/etc/nginx/snippets/quantum-headers.conf")
    p.add_argument("--nginx", default="nginx"); p.add_argument("--reload", default="systemctl reload nginx")   # these four are for the rehearsal
    p.add_argument("--scheme", default="https"); p.add_argument("--port", default="")
    a = p.parse_args(); a.nginx, a.reload = a.nginx.split(), a.reload.split()
    a.webroot = os.path.realpath(a.webroot); port = a.port.strip(":") or "443"
    a.curl = [x for h in [SITE, *OTHERS] for x in ("--resolve", f"{h}:{port}:127.0.0.1")]
    try:
        need(a.action == "plan" or a.backup, "give --backup")
        {"plan": plan, "install": install, "rollback": lambda a: restore(a, Path(a.backup).absolute())}[a.action](a)
    except Stop as e:
        print(f"STOPPED: {e}"); return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
