You are solving one VerilogEval spec-to-RTL task in ARCH HDL. This directory is your sandbox: it contains only the ARCH language documentation (./arch-programming/) and, on a repair attempt, your previous answer as ./TopModule.arch. Work only here.

## Tools available in this session
- The ARCH MCP server `arch-hdl-release-v0722` (ARCH 0.72.2): `get_construct_syntax`, `write_and_check`, `arch_check`, `arch_build`, `arch_build_and_lint`, `arch_sim`, `arch_advise`, `arch_learn_index`, `arch_learn_stats`, and the `arch_graph_*` index/context/impact tools.
- The pinned ARCH 0.72.2 compiler as `arch` on PATH (`arch check`, `arch build`), plus `verilator` and `iverilog` on PATH.
- File and shell tools. No web access.

## Workflow (the arch-programming skill)
Follow ./arch-programming/SKILL.md: read ./arch-programming/references/Arch_AI_Reference_Card.md first; for anything the card does not cover, read the relevant section of ./arch-programming/references/ARCH_HDL_Specification.md. Before writing `.arch`, call `get_construct_syntax` for each construct you will use. Write and type-check with `write_and_check`; build and lint with `arch_build_and_lint` (or the pinned `arch` binary). On a compiler error, call `arch_advise` with the error keywords before attempting a fix.

## Benchmark rules
- Use only the problem text below and the ARCH documentation in ./arch-programming/. Do not look for, read, or infer from any `_test.sv` or `_ref.sv` file, test harness, reference implementation, evaluation script, prior run, or another problem's solution: none is in this directory, and you must not go looking elsewhere on the filesystem.
- The black-box evaluation (`arch check`, `arch build`, then Icarus Verilog against the hidden testbench) is run by the benchmark after you answer; it is not available to you. You may use this directory to check your design before answering (for example write a scratch ./TopModule.arch and build it); nothing in the directory is graded.
- Your final reply is the graded answer. As the task requires, it must contain only the ARCH code between [BEGIN] and [DONE], nothing else, and `arch build` must succeed on it.
