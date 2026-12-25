#!/usr/bin/env python3
"""Build the RLT-QEC-002 record shown on quantum.sister.now from one pinned public commit, or check the committed one.

    python3 -I tools/build_record.py --source RLT_CLONE [--check]

The clone is only read. Status words come from the level tables and audit tables of the pinned documents. The sentences come from
the texts below and are written summaries. A statement is refused unless the sections that it links to contain what it is cited for. This program runs no checker. --check builds in memory and compares.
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
CITES = {  # statement: document, sections named in its link, starts of the lines that must stand there
    "C1": (B, (1, 2), ["Throughout, G = Z15 × Z3", "| Minimum logical weight d_X |"]), "P1": (B, (8,), ["| Z₇ ⊆ B₁"]), "P2": (B, (8,), ["| **d_X ≤ 10**"]),
    "P3": (B, (7, 8), ["*If (i) every cycle of weight ≤ 7", "| **F8** for the base complex, X sector"]), "P4": (B, (8,), ["| **8 ≤ d_X ≤ 10**"]),
    "P5": (B, (8, 12), ["| `base_logical_floor` (Lean)", "| O-6 |"]), "P6": (B, (8,), ["| rank ∂2 = 41, rank ∂1 = 41", "| k = 8, 256 classes"]),
    "E1": (A, (12,), ["**Independent execution audit of `790d45d`**", *AUDIT[A]]), "E2": (B, (13,), ["**Independent execution audit of `444844c`**", *AUDIT[B]])}
REVIEW = "https://github.com/thinkthoughts/quantum/blob/86c651c89b1ed51b85685be79fd5cad21de708e3/reviews/QSN-001/REVIEW.md"
OPEN = [
    "The exact value of d_X. P4 leaves 8, 9 and 10.",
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


def cite(text, i):
    """The link of one statement, given only if every cited line stands in the sections that the link names."""
    doc, sections, rows = CITES[i]
    parts = dict(re.findall(r"^## (\d+)\. [^\n]*\n(.*?)(?=^## |\Z)", text[doc], re.M | re.S))
    lines = [l for n in sections for l in parts.get(str(n), "").splitlines()]
    for row in rows:
        need(any(l.startswith(row) for l in lines), f"{i}: {row!r} is not in section {sections} of {doc}")
    return {"label": f"{Path(doc).stem}, section{'s' * (len(sections) > 1)} {' and '.join(map(str, sections))}", "url": f"{REPO}/blob/{COMMIT}/{doc}"}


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
    link = {i: cite(text, i) for i in CITES}
    proof = lambda i, key, body, basis, trusts, bound="none", combines=(): {
        "id": i, "status": got[key], "level": LEVELS[key][2], "text": body, "bound": bound, "basis": basis, "trusts": trusts, "methods": [], "combines": list(combines), "source": link[i]}
    ran = lambda i, body, basis, source: {"id": i, "status": "PASS", "text": body, "basis": basis, "kind": "program", "source": source}
    need(got["boundaries"] == got["ranks"] == got["classes"] == weakest("boundaries", "ranks", "classes"), "the levels behind P1 and P6 differ")
    checker = "the checking program and Python"
    lanes = {
        "convention": [{"id": "C1", "status": "STATED",
            "text": "The object is a 90-qubit complex over the group Z15 × Z3, given by A = x⁹ + y + y² and B = 1 + x¹⁰ + x¹¹, with arithmetic modulo 2. It has two linear maps: ∂2 takes sets of 45 faces to sets of qubits, and ∂1 takes sets of qubits to sets of 45 checks. A cycle is a set of qubits that ∂1 sends to nothing. A boundary is a set of qubits that ∂2 produces; every boundary is a cycle. Only one of the two sectors, X, is studied. d_X means the smallest number of qubits in an X cycle that is not a boundary.",
            "basis": "Definitions chosen before the calculation, following the upstream Lean source.", "source": link["C1"]}],
        "proof": [
            proof("P1", "boundaries", "A search listed 46 cycles, the empty one included. All of them are boundaries.", "One certificate for each cycle, which a separate short program checks.", [checker]),
            proof("P2", "upper", "d_X ≤ 10", "One explicit cycle of weight 10, with a certificate that it is not a boundary. This cycle also shows that d_X exists.",
                  [checker, "a short written argument, reviewed, that such a certificate rules out a boundary (section 4.3)"], "upper"),
            proof("P3", "lower", "d_X ≥ 8", "Every cycle of weight 7 or less is on the list of 46 from P1, and each of those is a boundary. That the list is complete rests on a written argument that was reviewed (RLT-QEC-002a, section 4), and on the program that carries it out.",
                  ["the reviewed completeness argument", "a match between that argument and the program, confirmed by review", "a short written argument, reviewed, from the complete list to the bound (section 7.1)", checker], "lower", ["P1"]),
            proof("P4", "interval", "8 ≤ d_X ≤ 10", "P2 and P3 together. It takes the weaker of their two statuses.", ["everything that P2 and P3 trust"], "interval", ["P2", "P3"]),
            proof("P5", "lean", "The upstream project states the lower bound 8 as a Lean theorem, base_logical_floor.", "Read in the source. We have not rebuilt it or listed its axioms.", ["the upstream report"], "lower"),
            proof("P6", "classes", "Both maps, ∂1 and ∂2, have rank 41. So k = 90 − 41 − 41 = 8 in the X sector. Here k is the dimension of the space of cycles when boundaries count as zero.", "Certificates for both ranks, which the same short program checks.",
                  [checker, "a short written dimension argument, reviewed, from the ranks to k (section 4.3)"], "exact")],
        "execution": [
            ran("E1", "Two search routes gave the same 46 cycles. The checking program accepted the list, and all 21 tests passed.", "An execution audit of commit 790d45d on 2026-11-25, run in ChatGPT's environment, apart from the development runs.", link["E1"]),
            ran("E2", "The builder reproduced its files. The checking program accepted the certificates, and all 29 tests passed.", "An execution audit of commit 444844c on 2026-11-25, run in ChatGPT's environment. It took the list of 46 cycles as given. The checking program was tightened afterwards.", link["E2"]),
            ran("E3", "Both reproductions passed at the pinned commit, also when compared with the upstream source.", "Run on 2026-12-24 at commit 6514e29 by the Claude session that reviewed the first version of this page. It is a replay in the same kind of environment as the development runs, and no independent reproduction.",
                {"label": "QSN-001 review: What was reproduced, and by which means", "url": REVIEW})],
        "observation": []}
    return {
        "format": "quantum-record/2", "id": "RLT-QEC-002", "title": "How small can a hidden error be? A 90-qubit base complex",
        "summary": "An error-correcting code can miss an error that looks like nothing happened. This record is about the smallest such error in one half of one small construction. It is mathematics and computation; no device was involved.",
        "text_origin": "In the proof lane, each status word is translated from the level that the linked table gives, and that level is shown beside it. The other status words were assigned by the author of this page. All other text is a written summary.",
        "lanes": lanes, "empty": {"observation": "No device, qubit or error rate was measured for this record."}, "contradictions": [], "open": OPEN,
        "identity": {"commit": COMMIT, "manifests": [{"folder": f, "sha256": d} for f, (d, _) in MANIFESTS.items()]},
        "links": [{"label": "Reports and programs", "url": f"{REPO}/tree/{COMMIT}/research"}, {"label": "Upstream Lean source", "url": UPSTREAM}],
        "credit": "The construction and the Lean theorem are the work of the QECLean bb-distance-lean project. Dan Hawkley directed the RLT study of it. Claude, an AI system by Anthropic, wrote the programs and reports of that study, and this page with its tests. A second Claude session reviewed the first version of the page and then corrected it. ChatGPT, an AI system by OpenAI, ran the two execution audits of November 2026. No endorsement by the upstream authors is implied."}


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
