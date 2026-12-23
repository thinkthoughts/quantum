#!/usr/bin/env python3
"""Build the RLT-QEC-002 record shown on quantum.sister.now from one pinned public commit, or check the committed one.

    python3 -I tools/build_record.py --source RLT_CLONE [--check]

The clone is only read. Status words come from the level tables and audit tables of the pinned documents. The sentences come from
the texts below and are written summaries. This program runs no checker. --check builds in memory and compares.
Needs git and Python 3.10 or later, and nothing else.
"""
import argparse, hashlib, json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "https://github.com/thinkthoughts/rlt"
COMMIT = "6514e29a59e2805b7feded176763318afe05b1d5"
UPSTREAM = "https://github.com/QECLean/bb-distance-lean/tree/a83cafad4d041427af4ddb54085493d3f9dd02d2"
MANIFESTS = {"research/qec-002a": ("839cb14e5a04a5f12b7adc2ea4829b5fe7a013c57102c6fd7a2837befc3ff8dd", 5),
             "research/qec-002b": ("edbef6f89ff2e4fb2cd4bbf5b61fc4d81bc75016d685d1e61d90251eee64273d", 7)}
A, B = "docs/RLT-QEC-002a.md", "docs/RLT-QEC-002b.md"
WORD = {"V": "CERTIFICATE_CHECKED", "R": "REVIEWED_ARGUMENT", "K (Lean), reported": "REPORTED_BY_SOURCE"}
WEAKEST = ["REPORTED_BY_SOURCE", "REVIEWED_ARGUMENT", "CERTIFICATE_CHECKED"]
LEVELS = {  # document, claim as written in its table, level that these texts were written for
    "soundness": (A, "Soundness of `Z7.txt`", "V"), "completeness": (A, "Completeness of `Z7.txt`", "R"),
    "boundaries": (B, "Z₇ ⊆ B₁", "V"), "ranks": (B, "rank ∂2 = 41, rank ∂1 = 41", "V"), "classes": (B, "k = 8, 256 classes", "V"),
    "upper": (B, "**d_X ≤ 10**", "V"), "lower": (B, "**F8** for the base complex, X sector", "R"),
    "interval": (B, "**8 ≤ d_X ≤ 10**", "R"), "lean": (B, "`base_logical_floor` (Lean)", "K (Lean), reported")}
AUDIT = {A: ["| Census routes 1 and 2 | both reproduce `Z7.txt` |", "| Soundness checker | ACCEPT |", "| Test suite with source, Python 3.13.5 | 21 tests pass, none skipped |"],
         B: ["| Builder | reproduces `W.txt`, `ranks.json`, `structure.txt` |", "| Standalone checker | ACCEPT |", "| Regression tests | all 29 test methods pass, across split execution invocations |"]}
OPEN = [
    "The exact value of d_X. It is 8, 9 or 10, and this record does not say which.",
    "The second sector, called Z, and so the distance of the 90-qubit code. The code distance is the smaller of d_X and d_Z.",
    "The 360-qubit code built from this one. No hardware result exists here for either code.",
    "A proof checked by the RLT kernel.",
    "Obligations O-1 to O-8 of the research plan. They include a rebuild of the Lean theorem and a list of its axioms."]


class Refused(Exception):
    pass


def need(ok, why):
    if not ok:
        raise Refused(why)


sha = lambda b: hashlib.sha256(b).hexdigest()


def git(repo, path):
    r = subprocess.run(["git", "-C", str(repo), "show", f"{COMMIT}:{path}"], capture_output=True)
    need(r.returncode == 0, f"{path} at {COMMIT[:12]} is unavailable")
    return r.stdout


def manifest(data, folder):
    want = {}
    for line in data.decode().splitlines():
        m = re.fullmatch(r"([0-9a-f]{64})  ([A-Za-z0-9_.-]+)", line)
        need(m and m[2] not in want, f"{folder}: manifest line {line!r}")
        want[m[2]] = m[1]
    return want


def read(repo):
    """Every file this record rests on, as bytes."""
    files = {p: git(repo, p) for p in (A, B)}
    for folder in MANIFESTS:
        files[f"{folder}/MANIFEST.sha256"] = m = git(repo, f"{folder}/MANIFEST.sha256")
        files |= {f"{folder}/{n}": git(repo, f"{folder}/{n}") for n in manifest(m, folder)}
    return files


def level(text, claim):
    """The level column of the one table row for this claim."""
    rows = [[c.strip() for c in l.strip("|").split(" | ")] for l in text.splitlines() if l.startswith("| " + claim)]
    rows = [r for r in rows if len(r) == 4]
    need(len(rows) == 1, f"{len(rows)} level rows for {claim!r}")
    m = re.fullmatch(r"\*\*([VR])\*\*.*|(K \(Lean\), reported)", rows[0][2])
    need(m, f"level of {claim!r}: {rows[0][2]!r}")
    return m[1] or m[2]


def build(files):
    for folder, (digest, count) in MANIFESTS.items():
        m = files[f"{folder}/MANIFEST.sha256"]; want = manifest(m, folder)
        for n, d in want.items():
            need(sha(files[f"{folder}/{n}"]) == d, f"{folder}/{n}: digest differs from the manifest")
        need(sha(m) == digest and len(want) == count, f"{folder}: manifest differs from the pin")
    text = {p: files[p].decode() for p in (A, B)}
    got = {}
    for key, (doc, claim, expected) in LEVELS.items():
        found = level(text[doc], claim)
        need(found == expected, f"{claim!r} has level {found}, and the texts were written for {expected}")
        got[key] = WORD[found]
    weakest = lambda *k: min((got[x] for x in k), key=WEAKEST.index)
    need(got["lower"] == weakest("completeness", "soundness", "boundaries", "lower"), "the lower bound is stronger than its parts")
    need(got["interval"] == weakest("lower", "upper"), "the interval is stronger than its parts")
    for doc, rows in AUDIT.items():
        need("**Status.** Accepted, 2026-11-25." in text[doc], f"{doc}: acceptance line")
        for r in rows:
            need(r in text[doc].splitlines(), f"{doc}: audit row {r!r}")
    link = lambda p, label: {"label": label, "url": f"{REPO}/blob/{COMMIT}/{p}"}
    proof = lambda i, status, body, basis, trusts, src, bound="none", combines=(), methods=(): {
        "id": i, "status": status, "text": body, "bound": bound, "basis": basis, "trusts": trusts, "methods": list(methods), "combines": list(combines), "source": src}
    lanes = {
        "convention": [{"id": "C1", "status": "STATED",
            "text": "The object is a 90-qubit complex over the group Z15 × Z3, given by A = x⁹ + y + y² and B = 1 + x¹⁰ + x¹¹, with arithmetic modulo 2. Only one of its two sectors, X, is studied. d_X means the smallest number of qubits in an X cycle that is not a boundary.",
            "basis": "Definitions chosen before the calculation, following the upstream Lean source.", "source": link(B, "RLT-QEC-002b, sections 1 and 2")}],
        "proof": [
            proof("P1", weakest("boundaries", "ranks", "classes"), "A search listed 46 cycles, and all of them are boundaries. Both boundary maps have rank 41. So the X sector has k = 8.",
                  "Certificates that a separate short program checks.", ["the checking program and Python", "a reviewed dimension argument, for k"], link(B, "RLT-QEC-002b, section 8")),
            proof("P2", got["upper"], "d_X ≤ 10", "One explicit cycle of weight 10, with a certificate that it is not a boundary.", ["the checking program and Python"], link(B, "RLT-QEC-002b, section 8"), "upper"),
            proof("P3", got["lower"], "d_X ≥ 8", "Every cycle of weight 7 or less is on the list of 46 from P1, and each of those is a boundary. That the list is complete rests on a written argument that was reviewed, and on the program that carries it out.",
                  ["the reviewed completeness argument", "a match between that argument and the program, confirmed by review", "the checking program and Python"], link(A, "RLT-QEC-002a, sections 4 and 8"), "lower"),
            proof("P4", got["interval"], "8 ≤ d_X ≤ 10", "P2 and P3 together. It takes the weaker of their two statuses.", ["everything that P2 and P3 trust"], link(B, "RLT-QEC-002b, section 8"), "interval", ["P2", "P3"]),
            proof("P5", got["lean"], "The upstream project states the lower bound 8 as a Lean theorem, base_logical_floor.", "Read in the source. We have not rebuilt it or listed its axioms.", ["the upstream report"], link(B, "RLT-QEC-002b, sections 8 and 12"), "lower")],
        "execution": [{"id": "E1", "status": "PASS",
            "text": "Two search routes gave the same 46 cycles. The builder reproduced its files. Both checkers accepted, and the tests passed.",
            "basis": "An execution audit of 2026-11-25, run in ChatGPT's environment, apart from the development runs. The checking program was tightened afterwards. Both reproductions at the linked commit passed again in a developer run on 2026-12-23.", "kind": "program",
            "source": link(B, "RLT-QEC-002b, section 13")}],
        "observation": []}
    return {
        "format": "quantum-record/1", "id": "RLT-QEC-002", "title": "How small can a hidden error be? A 90-qubit base complex",
        "summary": "An error-correcting code can miss an error that looks like nothing happened. This record is about the smallest such error in one half of one small construction. It is mathematics and computation; no device was involved.",
        "text_origin": "Status words are copied from the tables of the linked documents. All other text is a written summary.",
        "lanes": lanes, "empty": {"observation": "No device, qubit or error rate was measured for this record."}, "contradictions": [], "open": OPEN,
        "identity": {"commit": COMMIT, "manifests": [{"folder": f, "sha256": d} for f, (d, _) in MANIFESTS.items()]},
        "links": [{"label": "Reports and programs", "url": f"{REPO}/tree/{COMMIT}/research"}, {"label": "Upstream Lean source", "url": UPSTREAM}],
        "credit": "The construction and the Lean theorem are the work of the QECLean bb-distance-lean project. Dan Hawkley directed the RLT study of it. No endorsement by the upstream authors is implied."}


def outputs(files):
    record = (json.dumps(build(files), indent=1, ensure_ascii=False) + "\n").encode()
    index = (json.dumps({"format": "quantum-records/1", "records": [{"file": "rlt-qec-002.json", "sha256": sha(record)}]}, indent=1) + "\n").encode()
    return {"rlt-qec-002.json": record, "index.json": index}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--source", required=True); p.add_argument("--check", action="store_true"); p.add_argument("--records", default=str(ROOT / "records"))
    a = p.parse_args(); out = Path(a.records)
    try:
        made = outputs(read(a.source))
        if a.check:
            need({f.name for f in out.iterdir()} == set(made), "the records folder holds other files")
            for n, b in made.items():
                need((out / n).read_bytes() == b, f"{n} differs from the rebuilt file")
    except Refused as e:
        print(f"REFUSED: {e}"); return 1
    if not a.check:
        for n, b in made.items():
            (out / n).write_bytes(b)
    for n, b in made.items():
        print(sha(b), n)
    print("RECORD_CHECK=MATCH" if a.check else "written"); return 0


if __name__ == "__main__":
    sys.exit(main())
