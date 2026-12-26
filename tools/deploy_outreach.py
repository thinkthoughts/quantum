#!/usr/bin/env python3
"""Install only the outreach page and one link in the existing quantum homepage.
Run from the outreach candidate checkout. No nginx changes or QSN-001 deployment.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import tempfile

HERE = Path(__file__).resolve().parents[1]
FILES = ("outreach/index.html", "outreach/style.css")
INDEX = "index.html"
LEGACY_LINK = b'<p><a href="/outreach/">quantum sister outreach</a></p>\n'
LINK = b'<p><a href="/outreach/" style="display:inline-block;padding:9px 15px;border:1px solid #9ac9cc;border-radius:7px;color:#9ac9cc;text-decoration:none;font-weight:600">quantum sister outreach</a></p>\n'

def digest(data):
    return hashlib.sha256(data).hexdigest()

def require(ok, message):
    if not ok:
        raise SystemExit(message)

def read(p):
    require(not p.is_symlink(), f"Refusing symlink: {p}")
    if not p.exists():
        return None
    require(p.is_file(), f"Not a regular file: {p}")
    return p.read_bytes()

def write(p, data, like):
    original = p.stat() if p.exists() else like.stat()
    fd, name = tempfile.mkstemp(prefix=".outreach-", dir=p.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.chmod(name, stat.S_IMODE(original.st_mode) if p.exists() else 0o644)
        if os.geteuid() == 0:
            os.chown(name, original.st_uid, original.st_gid)
        os.replace(name, p)
    finally:
        if os.path.exists(name):
            os.unlink(name)

def changes(root):
    require(root.is_dir() and not root.is_symlink(), "Expected a real webroot directory")
    home = read(root / INDEX)
    require(home is not None and b"<title>quantum.sister.now</title>" in home,
            "Homepage does not identify quantum.sister.now")
    require(home.count(b"</body>") == 1, "Expected one closing body tag")
    require(home.count(LINK) + home.count(LEGACY_LINK) <= 1, "Duplicate outreach links")
    home = home.replace(LEGACY_LINK, LINK)
    require(b"/outreach/" not in home.replace(LINK, b""), "Existing outreach link differs; review manually")
    folder = root / "outreach"
    require(not folder.is_symlink() and (not folder.exists() or folder.is_dir()), "Invalid outreach directory")
    if folder.exists():
        require(set(p.name for p in folder.iterdir()) <= {"index.html", "style.css"}, "Unknown files in outreach directory")
    desired = {f: (HERE / f).read_bytes() for f in FILES}
    desired[INDEX] = home if LINK in home else home.replace(b"</body>", LINK + b"</body>")
    return {f: (read(root / f), data) for f, data in desired.items()}

def restore(root, backup):
    state = json.loads((backup / "manifest.json").read_text())
    require(state["webroot"] == str(root), "Backup belongs to a different webroot")
    for f, entry in state["files"].items():
        now = read(root / f)
        require((None if now is None else digest(now)) in (entry["before"], entry["after"]),
                f"Refusing to overwrite later changes: {f}")
        if entry["before"] is not None:
            require(digest((backup / f).read_bytes()) == entry["before"], f"Backup changed: {f}")
    for f in (INDEX, *FILES):
        p = root / f
        if state["files"][f]["before"] is None:
            p.unlink(missing_ok=True)
        else:
            write(p, (backup / f).read_bytes(), root / INDEX)
            shutil.copystat(backup / f, p)
    if not state["had_outreach"]:
        (root / "outreach").rmdir()
    print("ROLLED BACK")

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=("plan", "install", "rollback"))
    ap.add_argument("--webroot", type=Path, required=True)
    ap.add_argument("--backup", type=Path)
    a = ap.parse_args()
    root = a.webroot.absolute()
    if a.action == "rollback":
        require(a.backup is not None, "Specify --backup")
        restore(root, a.backup.absolute())
        return
    items = changes(root)
    for f, (before, after) in items.items():
        print(f"{'same' if before == after else 'add' if before is None else 'update'}: {f}")
    if a.action == "plan":
        print("PLAN ONLY — nothing changed")
        return
    require(a.backup is not None, "Specify --backup")
    backup = a.backup.absolute()
    require(not backup.exists() and not backup.resolve().is_relative_to(root.resolve()), "Use a new backup outside the webroot")
    had = (root / "outreach").exists()
    backup.mkdir(mode=0o700, parents=True)
    state = {"webroot": str(root), "had_outreach": had, "files": {}}
    for f, (before, after) in items.items():
        state["files"][f] = {"before": None if before is None else digest(before), "after": digest(after)}
        if before is not None:
            dst = backup / f
            dst.parent.mkdir(exist_ok=True)
            shutil.copy2(root / f, dst)
    (backup / "manifest.json").write_text(json.dumps(state, indent=2))
    require(all(read(root / f) == before for f, (before, _) in items.items()), "Files changed since backup; stopping")
    try:
        (root / "outreach").mkdir(mode=0o755, exist_ok=True)
        for f in (*FILES, INDEX):
            before, after = items[f]
            if before != after:
                write(root / f, after, root / INDEX)
        require(all(read(root / f) == after for f, (_, after) in items.items()), "Post-write verification failed")
    except (OSError, SystemExit, KeyboardInterrupt):
        restore(root, backup)
        raise
    print("INSTALLED — bytes verified locally; check live HTTPS endpoints")

if __name__ == "__main__":
    main()
