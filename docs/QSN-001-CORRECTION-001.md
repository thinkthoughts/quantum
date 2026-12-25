# QSN-001 correction 001: registration

2026-12-24. **Registered before the code changes.** Approved by Dan after the [review](https://github.com/thinkthoughts/quantum/blob/86c651c89b1ed51b85685be79fd5cad21de708e3/reviews/QSN-001/REVIEW.md) of `fff30fb1c7fadd975c863e310f0b21c4fb07b080`. That candidate, its registration and its results stay as they are.

## Changes

| | Change |
|---|---|
| R1 | P3 links to 002b, sections 7 and 8 |
| R2 | One execution per audit: E1 for `790d45d`, E2 for `444844c`. The later runs become E3, with the review as their source, since neither audit section mentions them |
| R3 | The page says which status words are translated and which its author assigned. Each proof statement shows the level its source gives |
| R4 | The open question on d_X points to P4 |
| R5 | The credit names the AI tools and what each did |
| Motto | Text unchanged. A sentence below it calls it a direction of research, and says that no physical observation is recorded |
| Readability | "Cycle", "boundary" and k explained; the ranks and k move from P1 to their own statement P6, marked as an equality; P3 shows that it rests on P1; written arguments listed under "Trusts"; wrapping and link height |
| Clean run | the controls leave no files behind |

P1 to P5 keep their ids. **No mathematical status changes,** and no new mathematical result is added. The record format becomes `quantum-record/2`, because proof statements gain the field `level`.

## Controls

Fifteen new ones are in [correction-001.json](../tests/correction-001.json), with the text that each linked section must contain. The 23 registered controls and their required results stay as they are. **The new controls are first run on the old candidate,** where those for R1 to R5 must fail.

P6's harness changes in one point: it will also accept the pinned link to the review.

## Terminology to align before another record

Registered here, unresolved on purpose. This record uses none of the four.

| | Difference | Question to settle |
|---|---|---|
| **T1** | A kernel proof with `native_decide` or `bv_decide` keeps `KERNEL_CHECKED` here, if it lists the compiler. RLT-RV-007B lowers it to `CERTIFICATE_CHECKED` | adopt the lower word? |
| **T2** | `REPORTED_BY_SOURCE` is ranked lowest here and can be part of a combined result. 007B lists a report and never counts it | refuse reports as parts? |
| **T3** | `OBSERVED` needs five filled-in details here. RLT-RV-008 asks for independent inspection of the raw data and an independent recomputation, with measurer, specimen, calibration and conditions | take over 008's grades? |
| **T4** | `REPORTED_BY_SOURCE` serves two lanes. 008 calls a reported measurement `MEASUREMENT_REPORTED` | use 008's word in the observation lane? |

**Gate:** no second record and no observation until Dan has settled T1 to T4 against the pins `ae3a71b0374bf987f66d84e61c463893a068e43d` (007B) and `43d62b1f47a010e211741a99872182251edf5b2d` (008). The page refuses a second record (G1), and the builder writes an empty observation lane.

## Amendments

1. **Before any code, 2026-12-24.** D2 first asked that a record with an observation be unreadable. The registered controls L3 and L4 need a complete test observation to be readable, or their refusals would prove nothing. D2 now asks that the words about absence disappear beside an observation.

2. **After the first run, 2026-12-24.** The entry for C1 asked for d_X and the polynomials on one line, and the source has them on two. The entry now names both lines. The page and builder were right, and the expectation was wrong.

3. **After the first run of the altered copies, 2026-12-24.** The new rule that level and status must match also caught what I4 and L8 try, so two altered copies went unnoticed by them. Both controls now change the level together with the status. Their registered cases and required results are the same.

## Outside

New mathematics, d_X beyond the present interval, any change to RLT's accepted QEC-002 files, merge, deployment and server work.

## Gate

Stop at a pinned candidate and return it to review. The session that writes this correction also wrote the review, so **it cannot review its own correction.** A different session or person is needed.
