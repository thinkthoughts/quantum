# QSN-001: independent review

2026-12-24. **Result: CHANGES REQUESTED.** The mathematics, the evidence levels and the four lanes hold. Five short text or link corrections are needed first. Merge and deployment stay with Dan, and nothing was merged or deployed.

| Pinned before testing | |
|---|---|
| Candidate | `fff30fb1c7fadd975c863e310f0b21c4fb07b080`, tree `d0c91bae53963e3da7db0ab14365220978267357` |
| Source of the record, RLT | `6514e29a59e2805b7feded176763318afe05b1d5` |
| Upstream Lean source | `a83cafad4d041427af4ddb54085493d3f9dd02d2` |
| RLT-RV-007B, registered | `ae3a71b0374bf987f66d84e61c463893a068e43d` |
| RLT-RV-008, amendment 001 and approval | `ee249cdba80bc5c4cdcef62027737b0bf2bdb3c3`, `43d62b1f47a010e211741a99872182251edf5b2d` |

**Reviewer.** A Claude session that did not build the page. The page, the QEC-002 programs and this review were all written by Claude, in separate sessions. This session also read notes from the project before it began, so it was not blind. Whether that counts as independent is for Dan to record.

## Required changes

| | Finding | Change |
|---|---|---|
| **R1** | **P3, d_X ≥ 8, links to a document that never states it.** RLT-QEC-002a does not contain "d_X", and its section 12 says that it makes no claim about the logical floor. The builder reads the level from 002b and links to 002a. Step 3 of the review page therefore fails for P3 | Link to `RLT-QEC-002b, sections 7 and 8`. The basis can name 002a, section 4, for the completeness argument |
| **R2** | **E1 merges two audits and links to one.** The searches were audited in 002a, section 12 (`790d45d`). The linked section, 002b section 13, covers `444844c` and says that the census was *not* enumerated again | Split E1 into two executions, one per audit, each with its own source |
| **R3** | **"Status words are copied from the tables of the linked documents" is inaccurate.** The tables say V, R and "K (Lean), reported". The builder translates them. `STATED`, `PASS` and `NONE_RECORDED` come from no level table | For example: "In the proof lane, V in the linked tables is shown as CERTIFICATE_CHECKED, R as REVIEWED_ARGUMENT, and K (Lean), reported, as REPORTED_BY_SOURCE. The other status words were assigned by the page's author." |
| **R4** | **An open question states a result without its status.** "It is 8, 9 or 10" has the strength of P4, a reviewed argument, and stands outside every lane | "The exact value of d_X. P4 leaves 8, 9 and 10." |
| **R5** | **AI assistance is not disclosed.** RLT's policy at the pinned commit asks for the tools and their contributions. Git names Claude as author of the QEC-002 programs and of this page. The page mentions only ChatGPT's audit | Add it to the credit |

All 23 developer controls passed with R1 and R2 present, because P6 checks that a link opens and never what it supports. [sources.py](programs/sources.py) reports both. A control of that kind would keep them from returning.

## Each statement

| | Claim and lane | Level | Wording and source |
|---|---|---|---|
| C1 | Convention, correct. The minimum was defined in revision 1 of 002b, before the programs existed | `STATED`, correct | supported |
| P1 | Proof, correct | `CERTIFICATE_CHECKED`, correct; see N1 | supported; k is never explained (N2) |
| P2 | Proof, correct, an upper bound | `CERTIFICATE_CHECKED`, correct | supported |
| P3 | Proof, correct, a lower bound | `REVIEWED_ARGUMENT`, correct | **wrong source, R1** |
| P4 | Proof, correct, an interval | `REVIEWED_ARGUMENT`, correct: the weaker part | supported |
| P5 | Proof, correct, a report | `REPORTED_BY_SOURCE`, correct | supported; the theorem is in the upstream file as described |
| E1 | Execution, correct | `PASS`, correct | **incomplete source, R2** |
| none | Observation, correctly empty | `NONE_RECORDED`, correct | supported |

**Proof, execution and observation stay distinct.** No status crosses a lane, there is no overall result, and no sentence claims an exact minimum, a code distance or a measurement. The one phrase to weigh is the site's motto (D1).

## What was reproduced, and by which means

**1. Recomputed with the reviewer's own programs, which import nothing from RLT**

| Result | Method |
|---|---|
| Exactly 46 cycles of weight 7 or less, the same as `Z7.txt` | all 8,140,616,224 subsets of up to 7 of the 90 qubits were tried, with no splitting or symmetry; a second search by another method agrees |
| All 46 are boundaries; both ranks are 41; k = 90 − 41 − 41 = 8 | own boundary maps and elimination |
| The recorded weight-10 cycle is outside the boundaries | by rank, and by its certificate |

Five altered inputs were [rejected](programs/negatives.sh): a dropped mask, a false certificate, a boundary in place of the weight-10 cycle, a shortened search result and an incomplete count.

**This leaves P3 at `REVIEWED_ARGUMENT`.** An enumeration has that level under 007B, and nobody has reviewed these programs. 002a lists an independently authored enumerator as missing. This one is offered for that place, and accepting it is a separate decision.

**2. Developer programs run again by this session.** A replay in the same kind of environment (Python 3.13.18, Chromium 159):

| Run | Result |
|---|---|
| Record rebuilt from the pin | `RECORD_CHECK=MATCH`, both files |
| QEC-002a | exit 0; 46 masks, checker ACCEPT, 21 tests |
| QEC-002b | exit 0; ranks 41 and 41, k = 8, weight 10, checker ACCEPT, 34 tests |
| **Both against the upstream source**, skipped in the developer run | mask sets EQUAL; 45 columns EQUAL; 46 of 46 source witnesses VERIFIED |
| Registered controls; altered copies | 23 of 23 PASS; 26 of 26 caught |

P6 passes on the developer's saved list of opened links. This review opened all four again, signed out, at the pinned commits.

**3. Taken from others, and not repeated here:** the November audits in ChatGPT's environment, the upstream Lean proof, and the reviews of the completeness argument.

## Desktop and mobile

Checked at 1440, 1280, 768, 390 and 320 pixels, and in phone landscape: [desktop](screens/desktop-1280-full.png), [phone](screens/phone-390-full.png), [measurements](results/presentation.json).

- The lanes appear in order, each with its status words. Nothing is cut off, there is no sideways scrolling, and the browser reports no errors.
- At 320 pixels with text enlarged to 200%, the page scrolls sideways by 25 pixels.
- Source links are 20 pixels high, which is small for a finger.
- **Phones were emulated, in Chromium only.** A real phone, Safari and Firefox remain unchecked.

## Terminology

Both registrations are unimplemented, so this compares words and rules only.

| Word or rule | RLT-RV-007B | RLT-RV-008 | On the page |
|---|---|---|---|
| Four strength words | the same words | not used | agree |
| Weakest part decides | B6 | | agrees, P4 |
| Bounds; computations never prove one | B1, B8 | | agree |
| Existence of the minimum | B4 asks for it | | true through P2, unstated; `≥ 8` alone could be empty |
| `KERNEL_CHECKED` with `native_decide` | lowered to `CERTIFICATE_CHECKED` | | **differs:** kept, if the compiler is listed |
| Reported proof as part of a result | listed, never counted | | **differs:** ranked lowest, and may be combined |
| `NONE_RECORDED`; simulation is an execution | | the same | agree |
| `OBSERVED` | | means documented or corroborated: independent inspection of raw data and an independent recomputation, with measurer, specimen, calibration and conditions | **weaker:** five filled-in details suffice |
| `REPORTED_BY_SOURCE` for a measurement | a strength of proof | `MEASUREMENT_REPORTED` | **one word in two lanes** |

No statement in this record uses a differing rule, so none blocks it. **Settle all four before a second record, and `OBSERVED` before any observation.** In a test, the page's reader accepted invented data as `OBSERVED` from a device named "Aer", a simulator, dated 2026-99-99. The review page already names this kind of limit. The builder, which writes only this record, is the present safeguard.

## Recommended, not required

- **N1.** Apply one rule to "Trusts". P1 lists its reviewed dimension argument. P2 and P3 also rest on short written arguments (002b, sections 4.3 and 7.1), which are not listed. P1 staying `CERTIFICATE_CHECKED` follows 007B's decision 3, whose approval is not recorded in that file.
- **N2.** Explain k, for example: "k = 90 − 41 − 41 = 8, the dimension of the space of cycles modulo boundaries". "Cycle" and "boundary" would each profit from a few words. P1 states exact values, and its bound type is `none`; the format has `exact`.
- **N3.** Show that P3 rests on P1. The format refuses that link today, since P4 already combines P3.
- **N4.** `tests/controls.py` leaves `tools/__pycache__/` behind. `tools/deploy.py` refuses a clone with untracked files, so use a fresh clone for each.

## For Dan to decide

- **D1. The motto.** "Specific observations of quantum relationships." now stands above a record with no observation. Control U1 requires the text unchanged. Either keep it, since the summary says that no device was involved, or change it by an amendment.
- **D2.** Whether this review satisfies "a person or session that did not build this page".
- **D3.** Whether the new enumerator goes into QEC-002's own review.

## Still open

- The exact value of d_X. **The search stopped at weight 7 on purpose;** weights 8 to 10 belong to RLT-QEC-002c.
- The Z sector, the distance of the 90-qubit code, and any result here about the 360-qubit code.
- A proof in the RLT kernel. The upstream theorem was read, and was neither rebuilt nor were its axioms listed.
- Obligations O-1 to O-8, all eight.
- Any physical observation: none is held (RV-DEV-014-M1).

## Gate

**The review stops here.** After R1 to R5, a new candidate needs a rebuild, the controls, `sources.py`, and a reading of the changed sentences. The mathematics needs no second run if the RLT pin stays the same. Merge and deployment are separate decisions by Dan.

On 2026-12-24 the public site still showed only its heading, motto and footer. The candidate, registration and `main` branches are unchanged, and no server was used.

## Reproduce

```sh
git clone https://github.com/thinkthoughts/quantum q && git clone https://github.com/thinkthoughts/rlt
git clone https://github.com/QECLean/bb-distance-lean bb
git clone q site && git -C site checkout fff30fb1c7fadd975c863e310f0b21c4fb07b080
git -C q checkout qsn-001-review && git -C rlt checkout 6514e29a59e2805b7feded176763318afe05b1d5
P=q/reviews/QSN-001/programs
python3 -I site/tools/build_record.py --source rlt --check
for m in a b; do bash rlt/research/qec-002$m/reproduce.sh "$PWD/bb"; done
gcc -O3 -march=native -o exhaustive $P/exhaustive.c && ./exhaustive 7 0 1 > found.txt 2> counts.txt     # seconds
python3 -I $P/check.py rlt/research found.txt counts.txt      # INDEPENDENT_CHECK=PASS
bash $P/negatives.sh rlt/research found.txt counts.txt         # NEGATIVES=PASS
python3 -I $P/sources.py site rlt                             # 2 missing: R1 and R2
node $P/lanes.mjs site                                        # LANES=PASS, and the probes
python3 $P/look.py site look                                  # needs playwright and Chromium
```

[results](results/) holds the output of every run. `developer-controls-rerun.json` says "developer run" because the developer's program writes those words; this session ran it.
