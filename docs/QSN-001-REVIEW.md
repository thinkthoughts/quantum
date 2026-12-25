# QSN-001: review page, correction 001

**Developer result 2026-12-24: 38 of 38 controls PASS,** the 23 registered ones and 15 new ones. **Awaiting review. Merging and deployment are held.**

| Pin | |
|---|---|
| **Corrected candidate** | `75dcf0f82feb3740d628153ded9184092e1915cf` |
| Previous candidate, unchanged | `fff30fb1c7fadd975c863e310f0b21c4fb07b080`, with its own [review page](https://github.com/thinkthoughts/quantum/blob/fff30fb1c7fadd975c863e310f0b21c4fb07b080/docs/QSN-001-REVIEW.md) |
| Review, and Dan's decision on it | [review](https://github.com/thinkthoughts/quantum/blob/86c651c89b1ed51b85685be79fd5cad21de708e3/reviews/QSN-001/REVIEW.md), [decision](https://github.com/thinkthoughts/quantum/blob/c9b65398d98b642d69d27ffde961c55f1ed23c12/reviews/QSN-001/ACCEPTANCE.md) |
| Registration of this correction | [correction 001](QSN-001-CORRECTION-001.md), committed before the code at `4b874ca` |
| Source of the record, RLT | `6514e29a59e2805b7feded176763318afe05b1d5`, the same as before |

The commit after the candidate adds only this page and the results.

## Who should review

**Somebody other than the session that wrote this correction.** That session also wrote the review of the first version, so it knows both sides and would be checking its own work. Dan can review it, or a fresh session, with the shared AI authorship recorded as before.

## What changed

| | Before | Now |
|---|---|---|
| R1 | P3 linked to 002a | 002b, sections 7 and 8 |
| R2 | one execution for two audits | E1 for `790d45d`, E2 for `444844c`, and E3 for the later replay, each with its source |
| R3 | "Status words are copied" | "translated"; each proof statement shows the level in its source |
| R4 | "It is 8, 9 or 10" | "P4 leaves 8, 9 and 10" |
| R5 | AI work undisclosed | the credit names Claude and ChatGPT with what each did |
| Motto | above an empty observation lane, unexplained | same words, followed by: "names the direction of this research. No physical observation is recorded on this site yet." |
| Readability | | cycle, boundary and k explained; ranks and k are their own statement, P6; "Rests on" is shown; higher links; large text wraps |

**Every earlier statement keeps its status, and the source pins are the same.** P6 holds what P1 said about ranks and k, at the same level.

## Review

1. `git clone https://github.com/thinkthoughts/quantum && cd quantum && git checkout 75dcf0f82feb3740d628153ded9184092e1915cf`
2. `git clone https://github.com/thinkthoughts/rlt ../rlt`, then `python3 -I tools/build_record.py --source ../rlt --check` ends with `RECORD_CHECK=MATCH`.
3. Open the page with `python3 -m http.server 8000 --bind 127.0.0.1`, on a desktop and if possible on a real phone.
4. For each statement, open its link and compare. New or changed sentences: C1, P1, P2, P3, P6, E1 to E3, the credit, "About this text", the first open question, and the note under the motto.
5. Optional: `python3 tests/controls.py --source ../rlt --kept DIR`. Its header lists what it needs.

The first review's `sources.py` knows only the old statements and stops at P6. Control S1 does its work now.

Record commit, date, reviewer, what was run, and either ACCEPT or the changes requested.

## Evidence

- [Controls on the candidate](../tests/results/correction-001.json), and [the same controls on the old candidate](../tests/results/correction-001-on-fff30fb.json): 23 old ones pass there, and 12 of the 15 new ones fail, among them those for R1 to R5. D2, G1 and W1 pass there too. D2 had nothing to contradict, and W1's fix is in the control program.
- [46 of 46 altered copies caught](../tests/results/correction-001-altered-copies.txt). They include R1 to R5 put back.
- Both QEC-002 reproductions passed again, with the upstream source.
- **Three amendments** are in the registration. One replaced a control that clashed with L3 and L4, one corrected a wrong expectation, and one sharpened two tests that the new level rule had blunted.

## Limits

- One session wrote the review, the correction and its controls.
- S1 finds registered text in the linked sections. Whether a sentence says the same as its source still takes a reader.
- Chromium only, with emulated phones.
- **Open before any further record:** the terminology questions [T1 to T4](QSN-001-CORRECTION-001.md#terminology-to-align-before-another-record).
- Open in the mathematics, as before: exact d_X, the Z sector, the code distance, the Lean rebuild, O-1 to O-8.

## Before a deployment

Needs a separate approval, the web root on the server, and free disk space. `tools/deploy.py` is unchanged.
