# TASK5 Phase 0: the generation stack (runs/2026-09)

Stack for every 2026-09 run: **Claude Code 2.1.252 + `claude-opus-4-8`, effort medium, everything
else at Claude Code's defaults.** This differs from the archived run (Codex CLI 0.142.5 / `gpt-5.5`,
README "AI Agent Pin"); nothing in the archived `runs/arch` and `runs/direct-verilog` trees is modified.

## Claude Code and the model

| Item | Value |
|---|---|
| `claude --version` | `2.1.252 (Claude Code)` |
| Model requested | `--model claude-opus-4-8` and `"model": "claude-opus-4-8"` in the settings file |
| Model id returned by the API (test call, `result.modelUsage`) | `claude-opus-4-8` (`canonicalModel: claude-opus-4-8`, `provider: firstParty`, `contextWindow: 1000000`) |
| Effort | `medium`, set twice: `--effort medium` on every invocation and `"effortLevel": "medium"` in the settings file below. The user profile's own `effortLevel: high` is not loaded (`--setting-sources ""`). |
| Temperature | not user-configurable in Claude Code; whatever the CLI sends is part of the harness |
| Auth | the user's Claude Code login (OAuth); no API key in the environment |

Settings file passed with `--settings` (`runs/2026-09/stack/claude-settings.json`, SHA-256 `2b8dd82aa7581aedfc66e26fba4cae566453899634172ecc3c69a0b607b6b9b2`), verbatim:

```json
{
  "effortLevel": "medium",
  "model": "claude-opus-4-8"
}
```

**Helper-model disclosure.** Every non-interactive call also shows a small `claude-haiku-4-5-20251001`
entry in `result.modelUsage` (about 900 input tokens in the test call). Claude Code uses it internally
(it is not selectable and does no design work). The `usage` object that the driver records is the
main-model usage only; the raw `result.json` keeps `modelUsage` for both.

## Invocation (identical in every lane except the MCP flag)

```
claude -p --model claude-opus-4-8 --effort medium
       --settings runs/2026-09/stack/claude-settings.json --setting-sources ""
       --output-format stream-json --verbose --no-session-persistence
       --dangerously-skip-permissions
       --tools Bash,Read,Write,Edit,Glob,Grep --disallowedTools WebSearch,WebFetch,Agent
       --strict-mcp-config [--mcp-config <attempt>/mcp.json   # Lane A only]
       --max-budget-usd 15
```

The prompt is piped on stdin. `runs/2026-09/<lane>/run<N>/<problem>/attempt_<K>/command.json` records
the exact argv, cwd and environment of every attempt.

- **Permission mode**: `--dangerously-skip-permissions`, verbatim, in every lane (`permissionMode:
  bypassPermissions` in the session's init event). Because this removes the approval gate, each
  attempt runs in a disposable sandbox that holds only that problem's inputs (see below), and the
  tool list is what bounds the agent.
- **Output format**: TASK5 names `--output-format json`; the driver uses `stream-json --verbose`
  instead because it emits the same final `result` object (same `usage`, `duration_ms`,
  `total_cost_usd`, `modelUsage` fields, saved as `result.json`) *and* every assistant/tool event, which
  is where the tool-call names come from. Nothing is scraped from a terminal.
- **Fresh session per attempt**: `--no-session-persistence`; no `-c`/`--resume` anywhere.
- **Tools**: built-ins limited to `Bash, Read, Write, Edit, Glob, Grep`. `WebSearch` and `WebFetch`
  are disabled (black-box rule) and also absent from the allow-list; `Agent` (subagents) is disabled.
  **Subagent / dynamic-workflow policy, all lanes: none** (no `Agent` tool, no `Workflow`; the
  per-attempt `usage` therefore covers the whole attempt).
- **Clean profile**: `--setting-sources ""` loads no user/project/local settings (no user
  preferences, plugins, hooks, or user skills); `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` disables
  auto-memory; the environment is rebuilt from scratch (`HOME, USER, SHELL, TERM, LANG, TMPDIR, PATH`
  plus the lane's `ARCH_*` variables). Claude Code's own bundled skills/slash commands
  (`deep-research, code-review, debug, verify, …`) remain listed in the init event; they are part of the
  harness (see below) and none was invoked in the test call.
- **No `CLAUDE.md`**: the user's home directory carries a `CLAUDE.md`, and Claude Code reads
  `CLAUDE.md` from the ancestors of its cwd, so sandboxes live **outside `$HOME`** at
  `/private/tmp/cvdp-2026-09/<lane>/run<N>/<problem>/` (no `CLAUDE.md` exists on `/`, `/private`,
  `/private/tmp`); no `CLAUDE.md` is written anywhere under `runs/2026-09/`.
- **Harness caveat**: Claude Code's built-in system prompt, built-in tools, bundled skills and helper
  model are part of the harness in every lane and are not user-inspectable.
- **MCP**: `--strict-mcp-config` in every lane; Lanes B and C pass no `--mcp-config` (init event
  `mcp_servers: []`). Lane A's config, written per attempt from this template
  (`<sandbox>` and `<run>` filled in; one real instance is kept in every `attempt_<K>/mcp.json`):

```json
{
  "mcpServers": {
    "arch-hdl-release-v0722": {
      "command": "/Users/shuqingzhao/github/arch-com/mcp/.venv/bin/python3",
      "args": ["/Users/shuqingzhao/.local/arch-v0.72.2/arch-com-v0.72.2-skill-mcp/mcp/arch_mcp_server.py"],
      "env": {
        "ARCH_BIN": "/Users/shuqingzhao/.local/arch-v0.72.2/arch-aarch64-apple-darwin/arch",
        "ARCH_MCP_WORKSPACE_ROOTS": "<sandbox>",
        "HOME": "<run>/learn-home",
        "ARCH_NO_LEARN": "0",
        "PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
      }
    }
  }
}
```

  The MCP server file, the `arch-programming` skill, and the `doc/` tree the server reads at start-up
  (reference card, specification, compiler status, doc-comment plan; the `doc/` card is byte-identical to
  the skill's copy) are `git archive`d from arch-com tag `v0.72.2` (commit
  `3a3744e05af7d739f83528187cf0f77ac475cb1a`) into `~/.local/arch-v0.72.2/arch-com-v0.72.2-skill-mcp/`;
  the server's Python interpreter is the existing `mcp` 1.26.0 venv (the tag's `mcp/requirements.txt` is
  `mcp>=1.0`). `arch_mcp_server.py` is byte-identical between the tag and arch-com `main`. Inside the
  server, `ARCH_BIN` is the flock wrapper `runs/2026-09/stack/bin/arch-locked` (`ARCH_REAL_BIN` = the
  pinned binary), see "Learning store" below and arch-com#1008. Pre-run check: a no-tool `claude -p`
  with this config reports the server `connected` in the session's init event.

## Sandbox contents per attempt

| Lane | Files in the sandbox (agent cwd) |
|---|---|
| A `arch-full`, C `arch-noretrieval` | `arch-programming/SKILL.md`, `arch-programming/references/*` (the reference card, specification, README, compiler status, cocotb note, MCP docs), and on a repair attempt the previous candidate `<top>.arch` |
| B `sv-symmetrized` | `VerilogCodingStyle.md` (lowRISC excerpt, below) and on a repair attempt the previous candidate `<top>.sv` |

Never in the sandbox or the prompt: the seed list, the evaluator and its shims, the CVDP harness or
reference RTL, any archived or earlier run output. The driver runs the gate outside the sandbox and
feeds back only the black-box verdict plus the evaluator's output tail with seed/shim lines withheld
(`tools/run_lane.py: scrub`).

## Reference documents (prompt context, reported separately from generation tokens)

Measured on this stack by the difference method: the same no-tool `claude -p` call with and without
the document, summing `input_tokens + cache_creation_input_tokens + cache_read_input_tokens`.

| Document | Bytes / words | Tokens | SHA-256 |
|---|---|---|---|
| Arch reference card `Arch_AI_Reference_Card.md` (tag v0.72.2), Lanes A and C | 80,760 / 11,327 | **33,584** | `8e6dadea31e27282a00342b47b9b321407eca9748ac2fa1999e5e8296ff7d9bd` |
| lowRISC Verilog style guide excerpt `runs/2026-09/stack/VerilogCodingStyle.md`, Lane B | 76,524 / 10,532 | **29,864** (89 % of the card) | `c5307e408b3d394a83173d85ffe3b7b5e4ed4e6336bb8108ef290b2353305782` |

The excerpt keeps Basics, Naming, Language Features, Design Conventions and the Appendix verbatim and
omits only the formatting-only "Verilog/SystemVerilog Conventions" section of
lowRISC/style-guides `VerilogCodingStyle.md` at commit `9c15ff5dce23eef969e00ab3715153967419eadd`
(2026-07-08; full text in `stack/VerilogCodingStyle.full.md`, SHA-256 `f16c75f95ddca539c179057f9e6ea732574478d7000d8ddcf7787ecec1c79833`).
Baseline of the test call without a document: 1,873 tokens (Claude Code system prompt).

## Compiler, evaluator, gate

| Item | Value |
|---|---|
| ARCH release | `arch 0.72.2`, asset `arch-aarch64-apple-darwin.tar.xz` SHA-256 `e4eb0952f5adc8af9eb22983251219aef2b6b5e2da75da9264a398e78bcd9b5c` (2,462,740 bytes); installed binary SHA-256 `709f5160d2c3880665a9d063d60c80f9a29545506142a1da915e2fc08c066e8a`; the driver refuses any other `arch --version` |
| `arch` on PATH (Lanes A, C) | `runs/2026-09/stack/bin/arch` → that binary (`/usr/bin/arch` is macOS's unrelated command) |
| Learning store | Lane A: fresh empty `<run>/learn-home/.arch/learn/` per run, written only by the MCP server process (its env sets `HOME` and `ARCH_NO_LEARN=0`) through `stack/bin/arch-locked`, a wrapper that holds an exclusive flock on `<learn_dir>/.lock` while the pinned binary runs (arch-com's store rewrite is not concurrency-safe, arch-com#1008 / PR #1009; the wrapper does not change the compiler); the agent's shell env and the gate carry `ARCH_NO_LEARN=1` so no other `arch` process writes any store. Lane C: `ARCH_NO_LEARN=1` everywhere, no MCP. Every run records a before/after fingerprint of the global `~/.arch/learn` in `run.json` (`global_learn_store_unchanged`); a `NOTES.md` beside `run.json` explains any change. |
| Simulator runtime | `ghcr.io/hdl/sim/osvb@sha256:6fc999d943f1b8f8c49e7221459ae01e57afd33f7e73c3734b9a65be25e7f434` (as archived) |
| Evaluator | `scripts/evaluate_candidate.py` at this branch (`task5-2026-09`); undriven-input shim commits `a619786`, `45c0928`; deterministic-seed shim `f2a1894`; `CVDP_ARCH_PREBUILT` (parallel seeds) added in this task |
| Gate | `tools/reverify.py --lane <lane> --runtime osvb-docker --seeds 1,2,3,4,5 --jobs 5 --candidate-root …`: a candidate passes only if it passes on every seed; first-pass and every repair attempt are gated the same way |
| Budget | first pass + at most 4 repairs (unchanged); per-attempt wall cap 1800 s (a timed-out attempt counts as a failed attempt, recorded as `agent_timed_out`); `--max-budget-usd 15` per attempt as a runaway guard only (dollars are never reported) |
| Prompts | archived per-problem prompts re-exported to `runs/2026-09/prompts/`: `direct-verilog.jsonl` byte-identical to `prompts/direct-verilog.jsonl` (SHA-256 `4ed151608267b4373a3726fc99444150c17de5a25e48bc0494151fda488eec5d`); `arch.jsonl` (SHA-256 `938815210cf860602e6459d5baa6a858956d951d7f59a4698aa1b0d7b13762b7`) differs from the archived `prompts/arch.jsonl` (`54fd4ba61737908107dc715d9047a8a8c98183c60c4c3017bd4a87900737299d`) only in the compiler-pin sentence (`ARCH 0.70.6` / `arch-hdl-release-v0706` → `ARCH 0.72.2` / `arch-hdl-release-v0722`, one line per record) |
| Archived run-level prompts (unchanged, for reference) | `prompts/arch-codex-run-fullprompt.md` `223807f41420806797760e2745154d428c4b3bed3cfd6e17fe393a36a37a0e4f`, `prompts/direct-verilog-codex-run-fullprompt.md` `0772c30981b9c2188ab496f94cbe8e981c75df84cacd601bb7584440d458be54` |
| Lane preambles | `lane-A-arch-full.md` `c5c00f6c191b9280a7fb4facf83e2d31cccf8b1d33b8a8ee0b395d1e9d0e0222`, `lane-B-sv-symmetrized.md` `7d59f619cc2af8e48f53438c949d1583d0c34454b657aebc7b05a3d33138af6a`, `lane-C-arch-noretrieval.md` `46fa03a53e712b5c0d505e51774f65e07dfb5391ea967254c405d6c4645f1a20` |
| Manifest | `manifests/cvdp_spec_icarus.json` `dc24272aa61ced382312491650891d41698bfa9be833d78aec140a7f591e6e2c` (50 problems, run in manifest order) |
| Simulators | Icarus Verilog 12.0 (inside the image and on the host), Verilator 5.048 (host, `verilator --lint-only`) |

## Test call (Phase 0)

`claude -p` with the flags above, `--tools ""`, prompt "Reply with exactly the single word OK.":
result `OK`, `subtype: success`, `usage = {input_tokens: 2, cache_creation_input_tokens: 1869,
cache_read_input_tokens: 0, output_tokens: 4}`, `duration_ms: 1323`, `num_turns: 1`,
`modelUsage: {claude-haiku-4-5-20251001: 900 in / 11 out, claude-opus-4-8: 2 in / 4 out / 1869 cache-write}`,
init event `model: claude-opus-4-8`, `mcp_servers: []`, `tools: []`, `claude_code_version: 2.1.252`.

## How runs are launched

The driver (`tools/run_lane.py`) must be started from the user's own terminal: Claude Code's auto-mode
classifier blocks a nested `claude -p --dangerously-skip-permissions` from an agent session.
