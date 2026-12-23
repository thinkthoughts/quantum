# QSN-001 — One quantum record in four lanes: registration

Prepared 2026-12-23. **State: APPROVED by Dan and built on 2026-12-23. Nothing is deployed.** See the [amendments](#amendments) and the [review page](QSN-001-REVIEW.md). First bounded implementation candidate of the [quantum workspace roadmap](https://github.com/thinkthoughts/rlt/blob/rlt-priority-register-001/plans/QUANTUM-WORKSPACE-ROADMAP.md) (step Q1). Implementation starts when Dan approves it; later changes are logged as amendments.

## Aim

Show one accepted quantum result on quantum.sister.now, read-only, so that a reader can see **which kind of evidence carries which statement**. The page has no overall verdict, because one word would hide exactly the difference this site is for.

## The four lanes

| Lane | What belongs there | Status words |
|---|---|---|
| **Convention** | definitions, coordinates, model and assumptions, with their source | `STATED` |
| **Mathematical proof** | an argument for all cases | `KERNEL_CHECKED`, `CERTIFICATE_CHECKED`, `REVIEWED_ARGUMENT`, `REPORTED_BY_SOURCE`, `NONE_RECORDED` |
| **Computational execution** | a program that ran, with its inputs, outputs and logs | `PASS`, `FAIL`, `DEVIATION`, `UNSUPPORTED`, `TIMEOUT`, `INCONCLUSIVE`, `BLOCKED`, `INCOMPLETE`, `NOT_RUN` |
| **Physical observation** | a measurement of a device or of nature | `OBSERVED`, `REPORTED_BY_SOURCE`, `NONE_RECORDED` |

Rules:

1. **Every statement names one lane** and its own status. Nothing is summed across lanes.
2. **A lane never lends its status to another.** A simulation is an execution, whatever hardware it imitates. Running a proof checker is an execution; the proof it checked is a statement in the proof lane.
3. **An empty lane is shown as empty**, with `NONE_RECORDED` and a sentence saying so.
4. **A proof lists what it trusts:** axioms, reviewed arguments, and the compiler where a proof uses `native_decide` or `bv_decide`.
5. **`OBSERVED` needs** a device or sample, a date, the digest of the raw data, the analysis, and a stated uncertainty. A published figure without them is `REPORTED_BY_SOURCE`.
6. **A bound is shown as a bound.** Lower bound, upper bound and exact value are different statements.

The words "physical record" in our December 15 roadmaps mean execution logs. Here they belong to the execution lane.

## The record

**RLT-QEC-002**, the 90-qubit base complex of the Bravyi360 construction, X sector only. Accepted 2026-11-25 and merged into `thinkthoughts/rlt` main.

| Pin | |
|---|---|
| Repository and commit | `https://github.com/thinkthoughts/rlt` at `6514e29a59e2805b7feded176763318afe05b1d5` |
| 002a manifest, `research/qec-002a/MANIFEST.sha256` | `839cb14e5a04a5f12b7adc2ea4829b5fe7a013c57102c6fd7a2837befc3ff8dd` |
| 002b manifest, `research/qec-002b/MANIFEST.sha256` | `edbef6f89ff2e4fb2cd4bbf5b61fc4d81bc75016d685d1e61d90251eee64273d` |
| Upstream source studied | `QECLean/bb-distance-lean` at `a83cafad4d041427af4ddb54085493d3f9dd02d2` |

| Statement | Lane | Status | From |
|---|---|---|---|
| The complex, coordinates and maps, X sector | Convention | `STATED` | QEC-001 §2.1, QEC-002b §1 |
| Every listed cycle is a boundary; both ranks are 41; k = 8 | Mathematical proof | `CERTIFICATE_CHECKED` | level V |
| d_X ≤ 10 | Mathematical proof | `CERTIFICATE_CHECKED` | level V |
| d_X ≥ 8, hence 8 ≤ d_X ≤ 10 | Mathematical proof | `REVIEWED_ARGUMENT` | level R: the completeness of the census rests on a reviewed argument run by a program |
| `base_logical_floor` in Lean | Mathematical proof | `REPORTED_BY_SOURCE` | not replayed by us, obligation O-6 |
| Two search routes give the same 46 cycles; checkers accept; tests pass | Computational execution | `PASS` | `reproduce.sh` in both folders |
| Any device, qubit or error rate | Physical observation | `NONE_RECORDED` | |

**Shown as open:** the exact minimum d_X; the Z sector; the code distance; the 360-qubit code; obligations O-1 to O-8; a proof in the RLT kernel.

**Why this record first.** It is accepted and merged, everything needed is in one public repository, and both reproductions passed again on 2026-12-23 in under a minute with Python alone. It also tests the rules hardest: its headline mixes two levels of proof, and its last lane is empty.

## Deliverables

1. **The live page brought into this repository.** The page served today (779 bytes, SHA-256 `92dd7da2cfcee14338690d016a99c82b95057560babe4aea94bdfdf18f32ef1b`) exists only on the server. It is committed first, unchanged, as the rollback source.
2. **A record builder** that reads the pinned commit, checks both manifests, and writes one record file. Status words come from the level tables of the pinned documents. Titles and explanations are written summaries, marked as such.
3. **One page** that keeps the present heading, motto and footer, and adds the record in four lanes.
4. **The safety measures of sister.now phase 1:** content security policy, digest-checked record, no third-party request, no storage.
5. **A deployment plan** using sister's tool, extended to name its site. It is tested on a private server only.

## Controls

A control that did not run makes the result INCOMPLETE. Ids are in [controls.json](../tests/controls.json).

### Integrity

| Id | Case | Required result |
|---|---|---|
| I1 | rebuild from the pin | byte-identical to the committed record |
| I2 | one byte changed in any file named by either manifest | builder refuses |
| I3 | a level in the pinned table changed from R to V, or a table row missing | builder refuses |
| I4 | a status edited in the record file | rebuild check fails, and the page shows no status |
| I5 | both `reproduce.sh` scripts at the pin | exit 0 with the registered counts: 46 masks, ranks 41 and 41, k = 8, weight 10 |

### Separation of lanes

| Id | Case | Required result |
|---|---|---|
| L1 | the page as a whole | four lanes in fixed order, each with its own status words; no overall verdict or count across lanes |
| L2 | an execution status in the proof lane, or a proof status in the execution lane | record unreadable, no status shown |
| L3 | a simulator, or an execution record, offered as `OBSERVED` | record unreadable |
| L4 | `OBSERVED` without device, date, raw-data digest, analysis or uncertainty, each tried alone | record unreadable |
| L5 | a proof that uses `native_decide`, without the compiler in its trust list | record unreadable |
| L6 | an execution that contradicts a proof, like Velvet C16 | both statuses shown unchanged, with the contradiction stated beside each |
| L7 | an empty lane; a lane left out | shown as `NONE_RECORDED`; unreadable |
| L8 | `d_X ≥ 8` | shown as `REVIEWED_ARGUMENT`; the interval carries its weaker status |
| L9 | wording that claims more: a stated code distance, an exact minimum, or a hardware result | appears only in the list of open questions |

### Privacy and presentation

| Id | Case | Required result |
|---|---|---|
| P1 | open and read the page | requests go to its own origin only; storage and cookies stay empty |
| P2 | injected script; HTML in a text field | blocked; shown as text |
| P3 | record absent, altered, or JavaScript off | no status shown |
| P4 | widths 320, 390 and 1280 | no sideways scrolling; lanes readable in order; contrast at least 4.5:1; reachable by keyboard |
| P5 | each status word | explained in one sentence on the page |
| P6 | source links | open signed out, at the pinned commit |

### Preserved

| Id | Case | Required result |
|---|---|---|
| U1 | heading, motto and footer of the present page | unchanged text |
| U2 | sister.now, RLT, RLT-RV, Studio and all accepted evidence | unchanged |
| U3 | rehearsed rollback on a private server | restores the 779-byte page exactly |

Altered copies of the page and builder must be caught by L1 to L5, L8, I2, I3 and P1.

## Outside this candidate

A second record; new quantum computation or proof; Stim runs; a change to RLT-RV, the SDK or Studio; a workspace editor on this site; deployment; upstream contact; hosted Studio, O4, SDK-004D, Veil and CSLib.

## Gate

Dan reviews the wording and the lane of every statement, rebuilds the record, and reads the page on a phone and a desktop. Merging and deployment are separate decisions.

## Amendments

Logged during implementation, 2026-12-23. The 23 controls and their required results are unchanged.

1. The row "d_X ≥ 8, hence 8 ≤ d_X ≤ 10" is shown as two statements, P3 and P4, because L8 asks for the interval's own status.
2. P6 checks links in two parts: the test confirms that every path exists at the pinned commit, and `tests/links-opened.json` records when each link was opened in a signed-out browser. A changed link fails the control until it is opened again.
3. The deployment tool is a copy of sister's in this repository, so the sister repository stays unchanged. It also refuses to start with under 50 MiB free.
