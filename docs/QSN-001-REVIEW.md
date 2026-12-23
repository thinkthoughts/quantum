# QSN-001: review page

**Developer result 2026-12-23: 23 of 23 registered controls PASS.** Dan approved the wording and evidence lanes in principle on 2026-12-23. **Merging and deployment are held until an independent review.**

## What to look at

1. **Wording and lane of each statement.** Open the page locally:
   ```bash
   git clone -b qsn-001-candidate https://github.com/thinkthoughts/quantum && cd quantum
   python3 -m http.server 8000 --bind 127.0.0.1      # then open http://127.0.0.1:8000
   ```
2. **The record is rebuilt from its source:**
   ```bash
   git clone https://github.com/thinkthoughts/rlt ../rlt
   python3 -I tools/build_record.py --source ../rlt --check      # ends with RECORD_CHECK=MATCH
   ```
3. Read it once on a phone and once on a desktop.

| Statement | Lane | Status |
|---|---|---|
| C1 the 90-qubit complex, X sector | Convention | `STATED` |
| P1 46 listed cycles are boundaries; ranks 41 and 41; k = 8 | Proof | `CERTIFICATE_CHECKED` |
| P2 d_X ≤ 10 | Proof | `CERTIFICATE_CHECKED` |
| P3 d_X ≥ 8 | Proof | `REVIEWED_ARGUMENT` |
| P4 8 ≤ d_X ≤ 10 | Proof | `REVIEWED_ARGUMENT`, the weaker of the two |
| P5 the upstream Lean theorem | Proof | `REPORTED_BY_SOURCE` |
| E1 searches, checkers and tests | Execution | `PASS` |
| none | Observation | `NONE_RECORDED` |

## Independent review

By a person or session that did not build this page. No server is needed.

1. Note the commit you review: `git rev-parse HEAD`.
2. Run the rebuild above, and both `reproduce.sh` scripts in `../rlt/research/qec-002a` and `qec-002b` with `bash`.
3. For each statement P1 to P5, open the linked section and check the level in its table: `V` is `CERTIFICATE_CHECKED`, `R` is `REVIEWED_ARGUMENT`, `K (Lean), reported` is `REPORTED_BY_SOURCE`.
4. Read every sentence against its source. Status words are copied by a program; the sentences were written by the developer, and no test can judge them.
5. Check that nothing suggests a code distance, an exact minimum or a measurement outside the open questions.
6. Optional: `python3 tests/controls.py --source ../rlt --kept DIR` (its header lists what it needs).

Record commit, date, reviewer, what was run, and either ACCEPT or the changes requested.

## Evidence

- [Control results](../tests/results/controls.json), with browser version and file digests.
- 26 altered copies of the page and builder were all caught (`tests/bite.py`).
- The deployment and its rollback were rehearsed on a private nginx. The rollback restored the 779-byte page exactly.
- The page live today is commit `64da582a3285b129c00a459c67b441b646552c26` of this branch, SHA-256 `92dd7da2…ef1b`.

## Limits

- Chrome only. The phone view is emulated.
- The page can refuse a record that breaks the lane rules. It cannot tell whether a truthful-looking record is true: a simulation labelled as a named device, with invented data, would pass the format. The builder and your review guard against that.
- The source comparisons inside the two reproductions were skipped here, because no upstream checkout was supplied. The November audit ran them.
- The same developer wrote the page and its tests.

## Before a deployment

Needs a separate approval, the web root of quantum.sister.now on the server, and free disk space ([RLT-OPS-001](https://github.com/thinkthoughts/rlt/blob/rlt-priority-register-001/plans/RLT-OPS-001-WORKSPACE-LIFECYCLE.md)). `tools/deploy.py plan` shows the changes without making any.
