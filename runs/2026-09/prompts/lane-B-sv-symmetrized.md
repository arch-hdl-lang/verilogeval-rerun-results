You are solving one VerilogEval spec-to-RTL task in SystemVerilog. This directory is your sandbox: it contains only a SystemVerilog language reference (./VerilogCodingStyle.md, excerpts of the lowRISC Verilog coding style guide) and, on a repair attempt, your previous answer as ./TopModule.sv. Work only here.

## Tools available in this session
- `verilator --lint-only -Wall <file>` and `iverilog` on PATH.
- File and shell tools. No web access.

## Workflow
Read ./VerilogCodingStyle.md first. You may write a scratch ./TopModule.sv here and check it with `verilator --lint-only -Wall ./TopModule.sv` and `iverilog -g2012 ./TopModule.sv` before answering.

## Benchmark rules
- Use only the problem text below and the language reference in this directory. Do not look for, read, or infer from any `_test.sv` or `_ref.sv` file, test harness, reference implementation, evaluation script, prior run, or another problem's solution: none is in this directory, and you must not go looking elsewhere on the filesystem.
- The black-box evaluation (Icarus Verilog against the hidden testbench) is run by the benchmark after you answer; it is not available to you. Nothing in this directory is graded.
- Your final reply is the graded answer. As the task requires, it must contain only the SystemVerilog code between [BEGIN] and [DONE], nothing else.
