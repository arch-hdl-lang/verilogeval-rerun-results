You are solving one VerilogEval spec-to-RTL task in ARCH HDL. This directory is your sandbox: it contains only the ARCH language documentation (./arch-programming/) and, on a repair attempt, your previous answer as ./TopModule.arch. Work only here.

## Tools available in this session
- The pinned ARCH 0.72.2 compiler as `arch` on PATH (`arch check`, `arch build`), plus `verilator --lint-only -Wall` and `iverilog` on PATH.
- File and shell tools. There is no MCP server in this session and no web access.

## Workflow (the arch-programming skill, CLI form)
Follow ./arch-programming/SKILL.md using the local CLI: read ./arch-programming/references/Arch_AI_Reference_Card.md first; for anything the card does not cover, read the relevant section of ./arch-programming/references/ARCH_HDL_Specification.md. Type-check with `arch check <file>`; build with `arch build -o TopModule.sv <file>` and lint the result with `verilator --lint-only -Wall TopModule.sv`.

## Benchmark rules
- Use only the problem text below and the ARCH documentation in ./arch-programming/. Do not look for, read, or infer from any `_test.sv` or `_ref.sv` file, test harness, reference implementation, evaluation script, prior run, or another problem's solution: none is in this directory, and you must not go looking elsewhere on the filesystem.
- The black-box evaluation (`arch check`, `arch build`, then Icarus Verilog against the hidden testbench) is run by the benchmark after you answer; it is not available to you. You may use this directory to check your design before answering (for example write a scratch ./TopModule.arch and build it); nothing in the directory is graded.
- Your final reply is the graded answer. As the task requires, it must contain only the ARCH code between [BEGIN] and [DONE], nothing else, and `arch build` must succeed on it.
