# VerilogEval protocol addendum and disclosures

This addendum supersedes historical preparation/approval-pending wording in provenance/ADAPTER_REVIEW.md and CONCURRENT_AC.md. All three lanes were explicitly approved, launched, and completed. Original evidence documents and run.json files are preserved byte-for-byte, including stale coordinator concurrency wording; actual concurrent launch is recorded in provenance/concurrent-launch.json and batch/run logs.

## Frozen stack and approved integration

The 112 v51 inputs were checked byte-for-byte before launch and packaging. The package includes 111; the platform-specific compiler binary is omitted, with its required SHA-256 retained in provenance/input-verification.json. Compiler commit: 165841f187ae6c26349ee59b23b4b63bc8ecf60d. Binary SHA-256: d081282bb149a2db15dfc532331f3437d00616114a8c79c1b774bacb4550cedd. Historical v0.72.2 path labels do not denote an unmodified release. Codex CLI 0.142.5; gpt-5-mini-2025-08-07 high; native Icarus 12.0. Frozen v51 source, backend, prompts, skill/docs and SV transformations are unchanged.

The authorized adapter imports frozen generation/repair functions but substitutes VerilogEval dataset, native gate, bookkeeping, saved-feedback loading and private-store routing. See analysis/adapter.py and provenance/ADAPTER_REVIEW.md. Frozen preambles still contain CVDP/cocotb labels; this known wording mismatch was deliberately retained. Tool schemas are part of A's treatment, so A−C is not a pure retrieval ablation.

Upstream commit c498220d0a52248f8e3fdffe279075215bde2da6. All 470 dataset/evaluator pins and bytes are included in benchmark/ and provenance/verilogeval-pins.json. Archived test/reference files were unchanged. This is one deterministic native-SV gate per candidate, no randomized seed set. Legacy CSV multiseed column names contain a single deterministic verdict.

## Initialization and assertions

The user approved omitting the CVDP cocotb top-input zero shim for all lanes: the native-SV harness owns concurrent stimulus and deliberate X values. The rejected experimental VPI initializer changed 14 reference-control outcomes (10 false failures and 4 unsupported driver mappings). Production does not load it. Native reference controls match the baseline in all 156 cases: 155 pass and Prob099 fails compilation. See provenance/preflight/native-reference-controls.json and reference-controls.json. No harness was patched or excluded. Native vvp uses -none to suppress waveforms.

The unchanged v51 SV pipeline applies strip_translate_off_regions, strip_unsupported_if_qualifiers, adapt_packed_array_reads, and apply_sv_compatibility_shims. Every executed transformation has before/after hashes and a fired flag in raw/.../gate/transforms.json and tables/transforms.csv. A compiler failure before SV generation has no transformation record. Auto-emitted assertions in stripped translate_off regions are not checked by this experiment; this is not an assertion-enabled ARCH evaluation.

## Store, budget and concurrency

A's private store starts empty per repetition and accumulates only within it. Actual supported routing uses ARCH_LEARN_HOME, not the requested unsupported ARCH_LEARN_DIR. Start/end snapshots are in learning/r1–r3; raw/A/r*/run.json pins them. B/C use ARCH_NO_LEARN=1; C has no MCP. Global ~/.arch/learn fingerprint remained unchanged.

Initial evaluated candidate plus at most four repairs, with up to two local artifact-completion turns per evaluated attempt, identical across lanes. Repair index 0 is initial, 1–4 are repairs. Artifact turns are separately counted and their usage/time included. Prob066's historical seventh repair remains out of budget; do not reinterpret one-based evaluated attempt 5 as a fifth repair. Prob099 is the archived interface inconsistency. All 156 problems remain in every denominator.

B began first; after separate explicit approval A and C ran concurrently with B. One worker per lane, repetitions sequential within each lane, disjoint workers/sandboxes/stores. No duplicate launch, coordinator restart, manual candidate replacement, or mid-run prompt/compiler change was made. C r3 Prob137 attempt4 had a long response wait but completed before the existing timeout. All batches exited normally. Run metadata time stamps and logs provide calendar boundaries.

## Evidence and limits

Package includes nine original results.csv/run.json files, all 1,404 final.json records and 2,112 attempt.json records, saved candidates, rendered per-attempt prompts, artifact-completion records, model usage records, evaluator logs/feedback/transforms, advice responses and learning snapshots. Tables are derived from these originals. Expensive raw streaming app-server logs, worker sandboxes, API credentials and compiler binary are excluded. Full streaming logs remain at the original local run directory. Absolute paths inside historical records are provenance only; verify_package.py resolves portable package paths instead.

Historical GPT-5.5 results are absent from the old /private/tmp/task5-codex-gpt55-verilogeval worktree and were not found in repository result files or Downloads. tables/comparison.csv marks the archive column unavailable for all 156 problems. Older existing ARCH/SV archives are not relabeled GPT-5.5. This prevents completing that historical comparison, but not independently verifying the nine new runs.

The original archive checksums had one preexisting stale .gitignore entry, recorded in provenance/preflight/archive-audit.json; other archived input checks passed. The report is descriptive: no formal significance or causal learn-store benefit is claimed, and a fixed first-half/last-half comparison is confounded by problem difficulty.
