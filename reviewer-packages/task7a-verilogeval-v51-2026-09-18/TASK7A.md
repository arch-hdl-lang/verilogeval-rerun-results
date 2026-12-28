# TASK7A: VerilogEval on the v51 stack

Repo: `verilogeval-rerun-results`. This task calls the LLM. Single part.

Ground rules as in TASK5/6: branch per repo, plain commit messages with
no AI-authorship trailers, scripts committed where they run, every
number cites a file, ask before any run over ~15 minutes.

**The protocol is the frozen v51 package.** Use the v51 frozen inputs
byte-for-byte: `run_lane.py` and evaluator at the v51 hashes,
`task5_codex_backend.py`, the artifact-completion followup (<=2 local
retries before the first evaluated candidate), the five-seed gate
where stimulus is randomized, Codex CLI 0.142.5 +
gpt-5-mini-2025-08-07 high effort, arch 0.72.2, the three lane prompts
and reference documents. No prompt edits, no driver edits, no compiler
edits. If something cannot run without a change, stop and show me the
change; do not apply it.

## Steps

1.1 Pin. Copy v51 `00-stack.md` in; re-verify every hash in
    `provenance/input-verification.json` against the local files.
    Add the VerilogEval upstream commit `c498220d0` and the archived
    harness hash. Any mismatch: stop.

1.2 Harness. The archived VerilogEval reference testbenches, unchanged.
    No seed set (the harness is deterministic; re-verification showed
    zero outcome changes across compilers). The v51 evaluator's
    Icarus adapter for generated SV is used as-is; log every adapter
    transform that fires, per attempt. The evaluator's top-input zero
    initialization is applied as in v51 and disclosed. The two
    archived testbench-bug problems keep their archived classification;
    report what every lane did on them.

1.3 Lanes.
    - A: Arch, full tooling, **fresh empty store per run**
      (`ARCH_LEARN_DIR` pointed at a new directory per run; verify it
      is empty at run start and snapshot it at run end). NOT cumulative.
    - B: SV, symmetrized (style guide + Icarus + Verilator lint).
    - C: Arch, no retrieval (`ARCH_NO_LEARN=1`, no MCP).
    Same prompts as v51 with only the problem payload swapped; commit
    the rendered prompt for one problem per lane.

1.4 Runs. Three per lane, `runs/2026-09/gpt5-mini-v51-verilogeval/
    <lane>/run{1,2,3}/`, fresh worker and sandbox per problem. Budget:
    first pass + 4 repairs; the archived Prob066 rule (pass on attempt
    > 4 = unrepaired) in every lane. Order B, A, C; ask before each
    lane's first run. Lanes may run concurrently only if their stores
    and sandboxes are disjoint (they are, by 1.3); record concurrency.

1.5 Report `runs/2026-09/gpt5-mini-v51-verilogeval/10-results.md`,
    same sections as v51's 10-results.md: per-run first/final/repairs
    per lane, mean and range, never-pass sets, A−C table, token table
    (uncached / cache-read / output; cache-write NA), attempts and
    time, first-78/last-78 order table, A retrieval exposure per run,
    artifact-followup counts per lane, interruptions if any. Plus: the
    archived gpt-5.5 outcomes per problem versus each lane, and a
    one-line statement of whether Prob066 and the second archived
    failure passed in any lane/run. Package with `verify_package.py`
    the same way as v51.

## Deliverable

The report, nine `results.csv`, the run.json/final.json records, and a
`verify_package.py` that recomputes the headline from them, packaged
exactly like v51.
