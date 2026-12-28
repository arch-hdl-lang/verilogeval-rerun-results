# TASK5 Part 5 addendum: what differs from the CVDP stack document

`00-stack.md` is the CVDP `runs/2026-09/00-stack.md` copied verbatim (same Claude Code 2.1.252, same
`claude-opus-4-8` / effort medium, same flags, same disabled tools, same sandbox rules, same reference
documents and token counts, same arch 0.72.2 asset). Everything below is VerilogEval-specific.

## Benchmark inputs

| Item | Value |
|---|---|
| Upstream | `upstream/verilog-eval` at `c498220d0a52248f8e3fdffe279075215bde2da6`; `dataset_spec-to-rtl/problems.txt` (156 problems, run in file order), SHA-256 `301e28ce3c9653a664b4fda2358202eafdaf0f1f8104e08f7a48085a80e6cf06` |
| Prompt generators (archived, unchanged) | `overlays/arch/scripts/arch-generate` `45d647a087294170b4e1c944a29f7bb3e8db6c4135d9443ef2b61945943d8d5c` (`--task=spec-to-rtl --model=manual-arch --examples=0 --rules`); `overlays/direct-verilog/scripts/sv-generate` `afc65f51aee4ef9006eb0d550723c40575463dc797eb2d8faddde44fafb85a0d` (`--model=manual-rtl-coder`, same flags) |
| Harness (archived, unchanged) | `overlays/arch/scripts/arch-blackbox-eval` `b29311df1503d70ebfc9adf3caf74058784e16873b105594a8823d939d5824e8` for Arch candidates (arch check, arch build, `iverilog -Wall -Winfloop -Wno-timescale -g2012 -gsupported-assertions -s tb`, `vvp`); for direct SV the archived coordinator command from `overlays/direct-verilog/VERILOG_PROMPTING.md` (`iverilog -Wall -Winfloop -Wno-timescale -g2012 -s tb`, `vvp`), implemented verbatim in `tools/run_lane.py: gate_attempt` |
| Gate | the harness verdict: pass iff every step exits 0 and the testbench prints `Mismatches: 0 in N samples`. Deterministic, so **no seed set** (re-verification on 0.72.0 and 0.72.2 showed zero outcome changes). Each gate runs in its own scratch cwd (the testbenches dump `wave.vcd` into cwd) |
| Budget | first pass + at most 4 repairs; **Prob066 rule**: a pass on a repair attempt > 4 is unrepaired (`run_problem` applies it to every lane) |
| Feedback to a repair attempt | exactly the archived data rule (ARCH_PROMPTING.md / VERILOG_PROMPTING.md): pass/fail, the failing compiler step's output, and the final `Mismatches: N in M samples` line. The testbench's per-output `Hint:` lines and any `_test.sv`/`_ref.sv` text are withheld (`feedback_text`, `scrub`) |
| Answer convention | as archived: the agent's final reply must be the code between `[BEGIN]` and `[DONE]`; the reply is saved as `<problem>_response.txt` and the candidate is extracted by re-running the archived generator (its `[BEGIN]/[DONE]` extraction, unchanged). The sandbox is for checking only |
| Lane preambles | `lane-A-arch-full.md` `3687e7e19622a8bbe4d1d01b3d2b20c1547a12cc5796a73dc6614693228c02ce`, `lane-B-sv-symmetrized.md` `230782714bdd83022735bf507523fe02e3f1674870b0c964fb3dc091eacc5ff8`, `lane-C-arch-noretrieval.md` `8bbb327250587e074721d712144d87fc9f47e720b3ce79794d1d87601a7ee185` |
| Prompt sent per attempt | preamble, then the archived system message, then the archived full prompt (`<problem>_fullprompt.txt`, regenerated per attempt), then on repairs the repair section |
| Archived results compared against | `reports/arch/*` (154/156 final under the max-4 budget), `reports/direct-verilog/*` (152/156) |
| Driver | `tools/run_lane.py` `d076fab1e2a27301c9652401b4f68995792cda8c6e47a4352648a0a1ab634874` (derived from the CVDP driver; `runs/2026-09/driver.diff` shows the derivation) |

## Prompt provenance check

All 156 regenerated direct-Verilog full prompts and system prompts are byte-identical to the archived
`artifacts/direct-verilog/runs/verilog/<problem>/<problem>_fullprompt.txt`. For the Arch lane, 116 of 156
are byte-identical; the other 40 archived files (listed in
`runs/2026-09/prompts/arch-fullprompt-differs-from-archive.txt`) lack the "Here are additional ARCH HDL
rules and coding conventions" block that `--rules` adds and that the other 116 archived prompts contain;
they contain nothing the regenerated prompt lacks. The 2026-09 runs use the documented command
(`--rules`) for every problem, so those 40 problems get the same rules block as the rest. The driver
records `fullprompt_identical_to_archive` per attempt. Archived first-pass status of the 40: 38 pass, 2 fail.

- Prob013_m2014_q4e
- Prob016_m2014_q4j
- Prob018_mux256to1
- Prob034_dff8
- Prob035_count1to10
- Prob037_review2015_count1k
- Prob042_vector4
- Prob044_vectorgates
- Prob046_dff8p
- Prob047_dff8ar
- Prob048_m2014_q4c
- Prob054_edgedetect
- Prob056_ece241_2013_q7
- Prob059_wire4
- Prob062_bugs_mux2
- Prob067_countslow
- Prob070_ece241_2013_q2
- Prob072_thermostat
- Prob086_lfsr5
- Prob090_circuit1
- Prob093_ece241_2014_q3
- Prob097_mux9to1v
- Prob100_fsm3comb
- Prob101_circuit4
- Prob106_always_nolatches
- Prob109_fsm1
- Prob113_2012_q1g
- Prob114_bugs_case
- Prob115_shift18
- Prob116_m2014_q3
- Prob117_circuit9
- Prob124_rule110
- Prob125_kmap3
- Prob126_circuit6
- Prob132_always_if2
- Prob134_2014_q3c
- Prob144_conwaylife
- Prob146_fsm_serialdata
- Prob154_fsm_ps2data
- Prob156_review2015_fancytimer

## Learning store

As in CVDP: Lane A's MCP server runs the pinned compiler through `runs/2026-09/stack/bin/arch-locked`
(flock per store; arch-com#1008) under a per-run `HOME=<run>/learn-home`; the agent shell and the gate
run with `ARCH_NO_LEARN=1`; `run.json` records a before/after fingerprint of the global `~/.arch/learn`.
