# TASK7A: VerilogEval on the frozen v51 stack

Completed GPT-5-mini-2025-08-07, high-effort experiment: 156 problems × 3 lanes × 3 repetitions = 1,404 completed cases. A is ARCH with MCP and a fresh private learning store per repetition; B is SystemVerilog with the symmetrized style/lint setup; C is ARCH without MCP/retrieval.

## Results

| Lane | Repetition | First /156 | Final /156 | Repairs | Artifact followups |
|---|---|---|---|---|---|
| A | 1 | 127 | 143 | 74 | 1 |
| A | 2 | 124 | 141 | 82 | 2 |
| A | 3 | 124 | 141 | 85 | 0 |
| B | 1 | 123 | 143 | 90 | 0 |
| B | 2 | 129 | 143 | 72 | 1 |
| B | 3 | 124 | 144 | 79 | 2 |
| C | 1 | 130 | 144 | 70 | 0 |
| C | 2 | 128 | 143 | 75 | 0 |
| C | 3 | 125 | 145 | 81 | 0 |

Source: [per-run table](../../../reviewer-packages/task7a-verilogeval-v51-2026-09-18/tables/runs.csv), the nine linked results.csv files in its source column, and [all case records](../../../reviewer-packages/task7a-verilogeval-v51-2026-09-18/tables/cases.csv). First pass means the first evaluated candidate, after any bounded artifact completion; it is not necessarily the first model turn.

## Lane aggregates

| Lane | First /468 | Final /468 | Mean first [range] | Mean final [range] | Repairs | Mean repairs [range] | Mean attempts/case |
|---|---|---|---|---|---|---|---|
| A | 375 | 425 | 125.00 [124–127] | 141.67 [141–143] | 241 | 80.33 [74–85] | 1.515 |
| B | 376 | 430 | 125.33 [123–129] | 143.33 [143–144] | 241 | 80.33 [72–90] | 1.515 |
| C | 383 | 432 | 127.67 [125–130] | 144.00 [143–145] | 226 | 75.33 [70–81] | 1.483 |

C has 7 more first-pass successes, 2 more final passes, and 15 fewer repairs than B. A has 1 fewer first-pass success, 5 fewer final passes, and the same repair count as B. These are small descriptive differences, not evidence of statistical superiority. The A configuration does not show an aggregate benefit in this experiment. Sources: [runs](../../../reviewer-packages/task7a-verilogeval-v51-2026-09-18/tables/runs.csv), [cases](../../../reviewer-packages/task7a-verilogeval-v51-2026-09-18/tables/cases.csv).

## Tokens, attempts and time

| Lane | Uncached input | Cache-read input | Output | Cache-write | Evaluated attempts | Agent+gate hours | Seconds/case |
|---|---|---|---|---|---|---|---|
| A | 17,632,090 | 193,014,400 | 4,200,638 | NA | 709 | 16.29 | 125.3 |
| B | 10,424,472 | 113,763,968 | 2,893,685 | NA | 709 | 12.17 | 93.6 |
| C | 18,173,733 | 180,546,944 | 2,953,036 | NA | 694 | 13.00 | 100.0 |

Sources: [attempts](../../../reviewer-packages/task7a-verilogeval-v51-2026-09-18/tables/attempts.csv), [runs](../../../reviewer-packages/task7a-verilogeval-v51-2026-09-18/tables/runs.csv). Output includes reasoning tokens; do not add reasoning again. Normalized uncached input and cache-read input are disjoint. Cache-write is unreported, not zero. Usage includes recorded artifact followups. Agent+gate time is summed measured time, not calendar duration; concurrent lanes overlap. Per-run start/end times are in runs.csv. No billing cost is inferred.

## A versus C

| Repetition | A−C first | A−C final | A−C repairs |
|---|---|---|---|
| 1 | -3 | -1 | 4 |
| 2 | -4 | -2 | 7 |
| 3 | -1 | -4 | 4 |

Source: [delta](../../../reviewer-packages/task7a-verilogeval-v51-2026-09-18/tables/delta.csv). A−C combines MCP availability, tool interactions, prompt/tool schemas, and learning retrieval; it does not isolate the causal contribution of learning. Stores start empty for each repetition and accumulate only within that repetition.

## Never passed in any repetition

- A: Prob093_ece241_2014_q3, Prob098_circuit7, Prob099_m2014_q6c, Prob139_2013_q2bfsm, Prob149_ece241_2013_q4, Prob155_lemmings4

- B: Prob062_bugs_mux2, Prob093_ece241_2014_q3, Prob099_m2014_q6c, Prob133_2014_q3fsm, Prob139_2013_q2bfsm, Prob149_ece241_2013_q4, Prob151_review2015_fsm

- C: Prob093_ece241_2014_q3, Prob099_m2014_q6c, Prob117_circuit9, Prob139_2013_q2bfsm, Prob149_ece241_2013_q4, Prob156_review2015_fancytimer


Source: [never-pass sets](../../../reviewer-packages/task7a-verilogeval-v51-2026-09-18/tables/never.csv), derived from all final.json records.

## First 78 versus last 78

| Lane | Rep | Order half | N | First | Final | Repairs |
|---|---|---|---|---|---|---|
| A | 1 | first78 | 78 | 69 | 77 | 17 |
| A | 1 | last78 | 78 | 58 | 66 | 57 |
| A | 2 | first78 | 78 | 66 | 76 | 21 |
| A | 2 | last78 | 78 | 58 | 65 | 61 |
| A | 3 | first78 | 78 | 70 | 76 | 19 |
| A | 3 | last78 | 78 | 54 | 65 | 66 |
| B | 1 | first78 | 78 | 69 | 76 | 19 |
| B | 1 | last78 | 78 | 54 | 67 | 71 |
| B | 2 | first78 | 78 | 71 | 77 | 12 |
| B | 2 | last78 | 78 | 58 | 66 | 60 |
| B | 3 | first78 | 78 | 69 | 76 | 20 |
| B | 3 | last78 | 78 | 55 | 68 | 59 |
| C | 1 | first78 | 78 | 70 | 75 | 20 |
| C | 1 | last78 | 78 | 60 | 69 | 50 |
| C | 2 | first78 | 78 | 71 | 76 | 17 |
| C | 2 | last78 | 78 | 57 | 67 | 58 |
| C | 3 | first78 | 78 | 68 | 76 | 24 |
| C | 3 | last78 | 78 | 57 | 69 | 57 |

Source: [order](../../../reviewer-packages/task7a-verilogeval-v51-2026-09-18/tables/order.csv). Fixed benchmark order is confounded with problem difficulty; this is not a causal learning-effect estimate.

## A retrieval exposure

| Rep | Empty start | Advice calls | Responses | Queries with matches | Matches returned | Cases exposed | Initial cases exposed | End events | Feature events | Fix events |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | True | 209 | 209 | 194 | 566 | 140 | 136 | 176 | 161 | 15 |
| 2 | True | 231 | 231 | 209 | 624 | 137 | 130 | 175 | 160 | 15 |
| 3 | True | 222 | 222 | 210 | 624 | 138 | 133 | 174 | 161 | 13 |

Sources: [exposure](../../../reviewer-packages/task7a-verilogeval-v51-2026-09-18/tables/exposure.csv), [retrieval](../../../reviewer-packages/task7a-verilogeval-v51-2026-09-18/tables/retrieval.csv), raw per-attempt arch_advise.json responses, and [learning snapshots](../../../reviewer-packages/task7a-verilogeval-v51-2026-09-18/learning/). Exposure means a tool response contained a `match #N` entry; it does not establish that the model used it or benefited. Counts are return occurrences, not unique learn-store entries. Feature insertion can occur before a successful compiler/evaluator result, so the store is not a verified-success library. No feature filtering or later proposed store fixes were applied. The global store fingerprint was unchanged in all nine run records.

## Artifact completion and interruptions

| Lane | Extra turns | Affected attempts | Raw artifact non-pass | Agent timeouts | Nonzero agent RC |
|---|---|---|---|---|---|
| A | 3 | 3 | 3 | 0 | 0 |
| B | 3 | 2 | 2 | 0 | 0 |
| C | 0 | 0 | 0 | 0 | 0 |

Source: [attempts](../../../reviewer-packages/task7a-verilogeval-v51-2026-09-18/tables/attempts.csv), raw artifact-completion.json and [batch/run logs](../../../reviewer-packages/task7a-verilogeval-v51-2026-09-18/provenance/logs/). Up to two local followups per evaluated attempt were permitted in every lane, with time/tokens charged. Missing or structurally incomplete artifacts are checked locally; this is not full functional repair. No coordinator restart or manual candidate replacement occurred. C repetition 3, Prob137 attempt 4 took 1,509 seconds but completed within the 1,800-second model-attempt timeout. No automatic recovery policy was added.

## Archived comparison and sentinel problems

[Per-problem comparison](../../../reviewer-packages/task7a-verilogeval-v51-2026-09-18/tables/comparison.csv) contains current A/B/C first/final counts and repairs for every problem. The requested historical GPT-5.5 result records were not found in the original worktree, repository result files, or Downloads search. Its column is explicitly unavailable. Older ARCH/SV archives are not established as GPT-5.5 and are not substituted. This is the remaining historical-evidence limitation; current nine-run results are complete.

| Problem | Lane | Rep | First | Final | Repairs |
|---|---|---|---|---|---|
| Prob066_edgecapture | A | 1 | False | True | 3 |
| Prob099_m2014_q6c | A | 1 | False | False | 4 |
| Prob066_edgecapture | A | 2 | False | False | 4 |
| Prob099_m2014_q6c | A | 2 | False | False | 4 |
| Prob066_edgecapture | A | 3 | False | False | 4 |
| Prob099_m2014_q6c | A | 3 | False | False | 4 |
| Prob066_edgecapture | B | 1 | False | False | 4 |
| Prob099_m2014_q6c | B | 1 | False | False | 4 |
| Prob066_edgecapture | B | 2 | False | True | 1 |
| Prob099_m2014_q6c | B | 2 | False | False | 4 |
| Prob066_edgecapture | B | 3 | False | False | 4 |
| Prob099_m2014_q6c | B | 3 | False | False | 4 |
| Prob066_edgecapture | C | 1 | False | False | 4 |
| Prob099_m2014_q6c | C | 1 | False | False | 4 |
| Prob066_edgecapture | C | 2 | False | False | 4 |
| Prob099_m2014_q6c | C | 2 | False | False | 4 |
| Prob066_edgecapture | C | 3 | False | True | 3 |
| Prob099_m2014_q6c | C | 3 | False | False | 4 |

Prob066 passed in A r1, B r2, C r3; Prob099 passed in no lane/repetition. Source: [cases](../../../reviewer-packages/task7a-verilogeval-v51-2026-09-18/tables/cases.csv).

Prob066 retains the archived **out-of-budget repair** classification: the historical seventh repair is not a success under a four-repair budget. It is not a demonstrated harness bug. This experiment allows initial candidate plus four repairs (five evaluated candidates); CSV `passing_attempt` is zero-based repair index. Prob099 retains the archived harness/reference interface inconsistency: the reference itself fails compilation. Both remain in every denominator; no post-hoc rescoring. See [native reference controls](../../../reviewer-packages/task7a-verilogeval-v51-2026-09-18/provenance/preflight/native-reference-controls.json).

## Protocol and provenance

See [20-harness-and-provenance.md](../../../reviewer-packages/task7a-verilogeval-v51-2026-09-18/20-harness-and-provenance.md) for approved deviations, exact compiler pin, native initialization exception, frozen wording limitations, concurrent execution, and package contents. The copied [00-stack.md](../../../reviewer-packages/task7a-verilogeval-v51-2026-09-18/00-stack.md) is the original CVDP stack document; the addendum governs this VerilogEval report. [SHA256SUMS.json](../../../reviewer-packages/task7a-verilogeval-v51-2026-09-18/SHA256SUMS.json) covers every packaged file except itself. Run `python3 verify_package.py` for a dependency-free integrity and headline recomputation.
