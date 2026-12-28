You are solving one CVDP pure spec-to-RTL task in SystemVerilog. This directory is your sandbox: it contains only a SystemVerilog language reference (./VerilogCodingStyle.md, excerpts of the lowRISC Verilog coding style guide) and, on a repair attempt, your previous candidate. Work only here.

## Tools available in this session
- `verilator --lint-only -Wall <file>` and `iverilog` on PATH.
- File and shell tools. No web access.

## Workflow
Read ./VerilogCodingStyle.md first. Lint your candidate with `verilator --lint-only -Wall ./TopModule.sv` and make sure it compiles (`iverilog -g2012 ./TopModule.sv`) before you finish.

## Benchmark rules
- Use only the specification below and the language reference in this directory. Do not look for, read, or infer from any test harness, reference implementation, evaluation script, prior run, or another problem's solution: none is in this directory, and you must not go looking elsewhere on the filesystem.
- The black-box evaluation (the CVDP cocotb harness under Icarus Verilog) is run by the benchmark after you finish; it is not available to you.
- Write the candidate as the single complete file ./TopModule.sv with top-level module `TopModule`. Nothing else you write is graded.
- Finish with a brief reply of a few sentences (state your design decisions; do not repeat the code).

Preserve all specified interface names exactly, including case.


## Local simulation limits
Local simulator commands have bounded wall time and waveform dumping is disabled by default. Use finite testbenches with an explicit finish/watchdog. A timeout is a local tool diagnostic; inspect it before rerunning.

---

# Task


I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - output zero

The module should always outputs a LOW.

Benchmark reset convention (all lanes): Follow the specification's reset polarity and timing. If reset timing is unspecified, use asynchronous reset. If polarity is unspecified, use active-high reset. Explicit specification requirements, including synchronous reset, take precedence over these defaults. This convention applies to both initial generation and repairs.

Submission checks (all lanes): save the complete required file and compile its final contents before ending the session. The driver will verify the saved artifact and may allow at most two same-session completion turns for missing, empty, or non-compiling files. All turns, tokens, and time are recorded within the attempt budget; no hidden evaluator feedback is supplied by these checks.
