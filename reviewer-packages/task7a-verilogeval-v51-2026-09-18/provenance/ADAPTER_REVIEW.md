# TASK7A adapter review — preparation only

**No model calls. Native-harness validation is complete; lane B launch approval is pending.**
The user approved preparation and then explicitly approved omitting the CVDP zero-input shim for all lanes. No lane launch has been approved yet.

## Files and preservation

The separate coordinator is `tools/task7a/adapter.py`. `frozen-v51/` contains the 112
verified inputs from the v51 reviewer package. Their bytes are unchanged, including
`run_lane.py`, evaluator, transport/backend, MCP server, prompts, reference documents,
artifact-completion checks, and compiler. `00-stack.md` is copied unchanged; it describes
CVDP v51, not a claim that VerilogEval has already run. `TASK7A.md` is the requested task.

`v51-input-verification.json` pins those inputs; `verilogeval-pins.json` pins the
problem list, 156 prompt/test/reference triplets, and archived black-box evaluator.
The compiler binary is locally copied but excluded from Git; restore it only if its
SHA-256 is d081282bb149a2db15dfc532331f3437d00616114a8c79c1b774bacb4550cedd.
Its actual compiler commit is 165841f187ae6c26349ee59b23b4b63bc8ecf60d, not an
unmodified 0.72.2 release. Historical directory labels are preserved.

The archive's original `checksums.sha256` is unchanged. Its `.gitignore` entry was
already stale at task start. `preflight/archive-audit.json` records that exception
and verifies every other archived entry. TASK7A adds generated-file exclusions.

## Explicit integration differences from CVDP v51

1. Import the frozen generation, prompt, artifact-followup, sandbox, repair-history,
   `run_attempt`, `run_problem`, and CSV functions unchanged. Replace coordinator
   dataset/run bookkeeping, `learning_home`, gate, and saved-feedback loader.
2. Load the pinned VerilogEval spec-to-RTL prompts in `problems.txt` order, with
   top `TopModule`. Keep v51 preambles and prompt builder byte-for-byte. They still
   contain CVDP/cocotb labels; this known wording mismatch is retained under the
   instruction to change only the problem payload. Three rendered initial prompts
   and exact dry-run command/config records are in `preflight/rendered/`.
3. Run one deterministic archived SV test/reference pair with native Icarus 12.0.
   No seed repetitions. Preserve the frozen SV transformation functions and order;
   compare adapter output byte-for-byte to the frozen `copy_sv_for_sim` output.
   Record before/after hashes and `fired` for every transformation per attempt.
   Candidate originals and archived test/reference files are not rewritten.
4. Use a fresh private store per A repetition. The unchanged `arch-a-store` router
   is copied into the experiment root; `stack` is a relative link to the frozen
   stack. Set `ARCH_LEARN_HOME` through the existing router/MCP environment; the
   compiler does not support the requested `ARCH_LEARN_DIR`. Snapshot the store
   at start/end; refuse a nonempty new store. B/C retain `ARCH_NO_LEARN=1`.
5. Reuse first candidate plus four repairs, up to two local artifact followups
   per evaluated attempt, and all recorded time/token usage. Compatibility CSV
   columns named `*_multiseed`/`seed_results` contain one deterministic status;
   `seeds` is empty. No additional model retry policy has been introduced.
6. Native gate output replaces cocotb JSON feedback. Preserve compiler/runtime
   diagnostics, except hidden test/reference source lines, output-specific `Hint:`
   lines, and initialization bookkeeping; then apply frozen feedback redactions.
   Full evaluator logs remain coordinator-only. Bound gate subprocess groups at
   60 seconds, disable waveforms with vvp `-none`, and delete local executables.
7. New metadata records the adapter and pins, correct store policy, initialization
   policy (archived native-SV stimulus, no zero shim), and interruptions. CSV is checkpointed after each completed problem.
   A coordinator lock prevents two runs from writing concurrently. Resume preserves
   completed attempts and rejects changed adapter/selection. No automatic restart.

## Initialization exception — approved and implemented

The v51 initializer writes top-level inputs at the start of each cocotb test.
VerilogEval instead owns stimulus in concurrent SV processes. An experimental
`input_init.c` VPI hook was tested without changing archived test/reference files.
It deposits values before `initial` blocks and never uses force/release or repeated
writes. It resolves ordinary stimulus variables, direct aliases, and inversions.

The full reference-as-candidate control sweep found:

- Native archived evaluation: 155 pass; Prob099 fails compilation against its own
  reference interface. No candidate generation was involved.
- With the experimental initializer: 14 cases differ from the baseline: ten false
  failures, four unsupported input-driver mappings. These are adapter problems,
  not model failures or benchmark scores.
- Prob075 is a concrete semantic conflict: the archived stimulus defines
  `train_taken = train_valid ? train_taken_r : 1'bx`. With `train_valid=0`, requiring
  `train_taken=0` overrides that deliberate X behavior. A faithful all-zero input
  initialization cannot be obtained merely by initializing the underlying driver.
- Early VPI deposits also produce false comparison results in ten reference-against-
  reference cases. Therefore this hook is **not approved for benchmark use**.

All control outcomes and initialization paths are in `preflight/reference-controls.json`.
Evidence logs for the incompatible cases are in `preflight/initialization-evidence/`.
The failed experimental hook remains only as historical source/evidence; the production gate no longer imports or loads it. `readiness.json` records technical readiness, and the launch path separately requires explicit lane approval.

**Approved exception:** omit CVDP's input-initialization shim for VerilogEval, letting the unchanged archived native-SV harness control initialization in all three lanes. No tests were patched and no problems were excluded. The new gate was rechecked against the native baseline across all 156 problems: every outcome matched (155 pass, Prob099 compilation failure). Results and the exact adapter hash are in `preflight/native-reference-controls.json`. These are reference controls, not model benchmark scores.

## Other checks and classifications

`preflight/unit-tests.log` records five local tests: repair cap/resume and charged
artifact followups, separate store paths plus rejection of the global home, archived
ARCH candidate compilation/evaluation, frozen prompt rendering, and transformation
logging/compilation. `preflight/mcp-smoke.json` records frozen MCP initialization and
`arch_check` on an archived candidate, with the global store fingerprint unchanged.
No API key was read or copied by these preparation checks.

Prob066 remains an archived out-of-budget repair (repair 7 is not a max-four success),
not a demonstrated testbench bug. Prob099 is the documented interface inconsistency.
Keep both in all denominators and report each lane's actual outcome.

The existing repository contains older ARCH/direct-Verilog archives. The historical
GPT-5.5 worktree path exists but its results are absent locally after cleanup; no
GPT-5.5 comparison numbers have been substituted from another model. That comparison
requires locating the actual GPT-5.5 results before the final paper package.

## Local commands (no model calls)

```
python3 tools/task7a/prepare.py
python3 tools/task7a/preflight.py
python3 tools/task7a/test_adapter.py
/Users/shuqingzhao/github/arch-com/mcp/.venv/bin/python3 tools/task7a/mcp_smoke.py
python3 tools/task7a/verify_preparation.py
```

`preflight.py` now tests the approved native gate, not the rejected initializer. Both deliberately wrong-output and invalid-syntax controls must fail. Actual run commands require explicit lane approval. No complete-results `verify_package.py`
or headline report is claimed at this preparation stage.

## Proposed lane B launch (requires approval)

Three sequential repetitions of all 156 problems, gpt-5-mini-2025-08-07 high,
first candidate plus at most four repairs, with the frozen local artifact followups.
That is 468 problem runs, with a maximum of 2,340 evaluated candidates; local
followups are additional recorded turns, not additional repair slots. This is a
multi-hour paid API run. No A/C lane launches are included in lane B approval.

For N=1, then 2, then 3 (stop on any driver/infrastructure error):

```
python3 tools/task7a/adapter.py --lane sv-symmetrized --run N --approved-lane sv-symmetrized
```
