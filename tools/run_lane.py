#!/usr/bin/env python3
"""TASK5 Part 5 lane driver: regenerate the 156 VerilogEval spec-to-RTL problems with Claude Code,
one fresh non-interactive session per attempt, gated by the archived black-box harness.

Reused unchanged from the archived protocol (overlays/*/ARCH_PROMPTING.md, VERILOG_PROMPTING.md):
the prompt generators (overlays/arch/scripts/arch-generate, overlays/direct-verilog/scripts/sv-generate,
manual model, --rules --examples=0: the full prompt is byte-identical to the archived
<problem>_fullprompt.txt), their [BEGIN]/[DONE] extraction, the harness
(overlays/arch/scripts/arch-blackbox-eval for Arch candidates; the archived coordinator's iverilog/vvp
command for direct SV), the first-pass + max-4-repairs budget, the black-box data rules (the agent sees
compiler output and the final `Mismatches: N in M samples` line only), and the Prob066 rule (a pass on a
repair attempt > 4 is unrepaired). The harness is deterministic: no seeds.
New (same as the CVDP driver, tools/run_lane.py in cvdp-spec-rtl-eval): each attempt is `claude -p` in a
disposable sandbox, and the driver runs the gate and feeds back only the archived-protocol feedback.

Layout (repo):  runs/2026-09/<lane>/run<N>/<problem>/attempt_<K>/{prompt.md, <problem>_fullprompt.txt,
                <problem>_systemprompt.txt, <problem>_response.txt, <problem>.<ext>, stream.jsonl,
                result.json, attempt.json, gate/}
                runs/2026-09/<lane>/run<N>/{results.csv, run.json, learn-home/ (Lane A)}
Sandbox (agent cwd, outside $HOME): $VE_SANDBOX_ROOT/<lane>/run<N>/<problem>/ (reference docs + candidate).

Usage: tools/run_lane.py --lane sv-symmetrized --run 1 [--problems P ...] [--jobs 4] [--dry-run] [--resume]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs" / "2026-09"
STACK = RUNS / "stack"
PROMPTS = RUNS / "prompts"
UPSTREAM = ROOT / "upstream" / "verilog-eval"
DATASET = UPSTREAM / "dataset_spec-to-rtl"
ARCH_GENERATE = ROOT / "overlays" / "arch" / "scripts" / "arch-generate"
SV_GENERATE = ROOT / "overlays" / "direct-verilog" / "scripts" / "sv-generate"
ARCH_HARNESS = ROOT / "overlays" / "arch" / "scripts" / "arch-blackbox-eval"
ARCHIVE = {"arch": ROOT / "artifacts" / "arch" / "runs" / "arch", "verilog": ROOT / "artifacts" / "direct-verilog" / "runs" / "verilog"}
SANDBOX_ROOT = Path(os.environ.get("VE_SANDBOX_ROOT", "/private/tmp/verilogeval-2026-09"))

ARCH_HOME = Path.home() / ".local" / "arch-v0.72.2"
ARCH_BIN = os.environ.get("ARCH_BIN", str(ARCH_HOME / "arch-aarch64-apple-darwin" / "arch"))
ARCH_EXPORT = ARCH_HOME / "arch-com-v0.72.2-skill-mcp"
MCP_SERVER = ARCH_EXPORT / "mcp" / "arch_mcp_server.py"
MCP_PYTHON = Path.home() / "github" / "arch-com" / "mcp" / ".venv" / "bin" / "python3"
SKILL_DIR = ARCH_EXPORT / "skills" / "arch-programming"
MCP_NAME = "arch-hdl-release-v0722"

MODEL = "claude-opus-4-8"
EFFORT = "medium"
MAX_REPAIRS = 4
ATTEMPT_TIMEOUT_S = int(os.environ.get("VE_ATTEMPT_TIMEOUT_S", "1800"))
ATTEMPT_BUDGET_USD = os.environ.get("VE_ATTEMPT_BUDGET_USD", "15")
CLAUDE_TOOLS = "Bash,Read,Write,Edit,Glob,Grep"
CLAUDE_DISALLOWED = "WebSearch,WebFetch,Agent"

LANES = {
    "arch-full":        dict(ve_lane="arch",    ext=".arch", preamble="lane-A-arch-full.md",        docs="skill",      mcp=True,  learn="store"),
    "sv-symmetrized":   dict(ve_lane="verilog", ext=".sv",   preamble="lane-B-sv-symmetrized.md",   docs="styleguide", mcp=False, learn="none"),
    "arch-noretrieval": dict(ve_lane="arch",    ext=".arch", preamble="lane-C-arch-noretrieval.md", docs="skill",      mcp=False, learn="off"),
}

# Same columns as reverify/v0.72.2/results.csv, then the TASK5 columns.
REVERIFY_COLUMNS = ["problem", "candidate", "is_final", "archived_status", "archived_mismatches", "arch_build_ok",
                    "sim_result", "mismatches", "samples", "wall_time_s", "sv_identical", "outcome_changed"]
EXTRA_COLUMNS = ["lane", "first_pass_result", "final_result", "passing_attempt", "attempts",
                 "tokens_in", "tokens_out", "cache_write", "cache_read", "wall_s"]

_print_lock = threading.Lock()
STOP = threading.Event()


def log(msg: str) -> None:
    with _print_lock:
        print(time.strftime("%H:%M:%S"), msg, flush=True)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class DriverError(RuntimeError):
    pass


# ── inputs ─────────────────────────────────────────────────────────────────────

def problems() -> list[str]:
    return [l.strip() for l in (DATASET / "problems.txt").read_text().splitlines() if l.strip()]


def archived_final(ve_lane: str) -> dict[str, dict]:
    """problem -> {status, mismatches, passing_attempt} of the archived gpt-5.5 run under the
    max-4 budget (first pass if it passed, else the first passing repair <= 4, else fail)."""
    out = {}
    if ve_lane == "arch":
        fp = json.loads((ROOT / "reports" / "arch" / "first_pass_accounting_summary.json").read_text())
        rp = json.loads((ROOT / "reports" / "arch" / "repair_accounting_summary.json").read_text())
        for r in fp["results"]:
            out[r["problem"]] = {"status": r["status"], "mismatches": r.get("mismatches"), "passing_attempt": 0 if r["status"] == "pass" else ""}
        for r in sorted(rp["results"], key=lambda r: r["source"]):
            m = re.search(r"repair_attempt_(\d+)", r["source"])
            k = int(m.group(1)) if m else 0
            o = out[r["problem"]]
            if o["status"] != "pass" and r["status"] == "pass" and k <= MAX_REPAIRS:
                o.update(status="pass", mismatches=r.get("mismatches"), passing_attempt=k)
    else:
        fp = json.loads((ROOT / "reports" / "direct-verilog" / "first_pass_accounting_summary.json").read_text())
        rp = json.loads((ROOT / "reports" / "direct-verilog" / "repair_accounting_summary.json").read_text())
        failed = set(fp["failed"])
        for p in problems():
            out[p] = {"status": "fail" if p in failed else "pass", "mismatches": None, "passing_attempt": "" if p in failed else 0}
        for r in rp["rows"]:
            o = out[r["problem"]]
            k = r.get("pass_attempt")
            if r.get("repair_status") == "pass" and k and int(k) <= MAX_REPAIRS:
                o.update(status="pass", mismatches=r.get("final_mismatches"), passing_attempt=int(k))
    return out


def learn_store_fingerprint() -> dict:
    d = Path.home() / ".arch" / "learn"
    fp = {"dir": str(d), "exists": d.exists()}
    if d.exists():
        ev = d / "events.jsonl"
        fp["events_size"] = ev.stat().st_size if ev.exists() else None
        fp["events_mtime"] = ev.stat().st_mtime if ev.exists() else None
        fp["pending_count"] = len(list((d / "pending").glob("*"))) if (d / "pending").exists() else None
    return fp


# ── sandbox + environment (identical to the CVDP driver) ────────────────────────

def make_sandbox(lane: dict, sandbox: Path, prob: str, candidate: Path | None) -> None:
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True)
    if lane["docs"] == "skill":
        dst = sandbox / "arch-programming"
        dst.mkdir()
        shutil.copyfile(SKILL_DIR / "SKILL.md", dst / "SKILL.md")
        shutil.copytree(SKILL_DIR / "references", dst / "references")
    else:
        shutil.copyfile(STACK / "VerilogCodingStyle.md", sandbox / "VerilogCodingStyle.md")
    if candidate is not None:
        shutil.copyfile(candidate, sandbox / f"TopModule{lane['ext']}")


def clean_env(lane: dict) -> dict[str, str]:
    keep = {"HOME", "USER", "LOGNAME", "SHELL", "TERM", "LANG", "LC_ALL", "TMPDIR", "CLAUDE_CONFIG_DIR"}
    env = {k: v for k, v in os.environ.items() if k in keep}
    env.setdefault("TERM", "dumb")
    env.setdefault("LANG", "en_US.UTF-8")
    path = ["/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin", str(Path.home() / ".local" / "bin")]
    if lane["docs"] == "skill":
        path.insert(0, str(STACK / "bin"))
    env["PATH"] = os.pathsep.join(path)
    env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
    env["ARCH_NO_LEARN"] = "1"
    if lane["docs"] == "skill":
        env["ARCH_BIN"] = ARCH_BIN
    return env


def mcp_config(run_dir: Path, sandbox: Path) -> dict:
    return {"mcpServers": {MCP_NAME: {
        "command": str(MCP_PYTHON),
        "args": [str(MCP_SERVER)],
        "env": {
            "ARCH_BIN": str(STACK / "bin" / "arch-locked"),
            "ARCH_REAL_BIN": ARCH_BIN,
            "ARCH_MCP_WORKSPACE_ROOTS": str(sandbox),
            "HOME": str(run_dir / "learn-home"),
            "ARCH_NO_LEARN": "0",
            "PATH": os.pathsep.join(["/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin"]),
        },
    }}}


def claude_cmd(lane: dict, attempt_dir: Path) -> list[str]:
    cmd = ["claude", "-p", "--model", MODEL, "--effort", EFFORT,
           "--settings", str(STACK / "claude-settings.json"), "--setting-sources", "",
           "--output-format", "stream-json", "--verbose", "--no-session-persistence",
           "--dangerously-skip-permissions",
           "--tools", CLAUDE_TOOLS, "--disallowedTools", CLAUDE_DISALLOWED,
           "--strict-mcp-config", "--max-budget-usd", ATTEMPT_BUDGET_USD]
    if lane["mcp"]:
        cmd += ["--mcp-config", str(attempt_dir / "mcp.json")]
    return cmd


# ── prompt (archived generator, verbatim) ───────────────────────────────────────

def generator(lane: dict) -> list[str]:
    if lane["ve_lane"] == "arch":
        return [sys.executable, str(ARCH_GENERATE), "--task=spec-to-rtl", "--model=manual-arch", "--examples=0", "--rules"]
    return [sys.executable, str(SV_GENERATE), "--task=spec-to-rtl", "--model=manual-rtl-coder", "--examples=0", "--rules"]


def run_generator(lane: dict, prob: str, attempt_dir: Path) -> Path:
    """Run the archived prompt generator with --output <attempt_dir>/<prob>.<ext>. Without a
    <prob>_response.txt it writes the full/system prompt (and a placeholder candidate); with one
    it extracts the candidate from the response exactly as the archived run did."""
    out = attempt_dir / f"{prob}{lane['ext']}"
    proc = subprocess.run(generator(lane) + ["--output", str(out), str(DATASET / f"{prob}_prompt.txt")],
                          cwd=ROOT, text=True, capture_output=True)
    if proc.returncode != 0:
        raise DriverError(f"{prob}: prompt generator failed: {proc.stderr[-500:]}")
    return out


def build_prompt(lane: dict, prob: str, attempt_dir: Path, attempt: int, feedback: str | None) -> str:
    preamble = (PROMPTS / lane["preamble"]).read_text().rstrip()
    full = (attempt_dir / f"{prob}_fullprompt.txt").read_text().rstrip()
    system = (attempt_dir / f"{prob}_systemprompt.txt").read_text().strip()
    body = [preamble, "\n---\n", system, "", full]
    if attempt > 1:
        body.append(f"\n---\n\n# Repair (attempt {attempt - 1} of {MAX_REPAIRS} repair attempts)\n")
        body.append(f"Your previous answer is in this directory as ./TopModule{lane['ext']}; it failed the black-box "
                    "evaluation. Diagnose using that source"
                    + (", the SystemVerilog it builds to (run the build yourself)" if lane["ext"] == ".arch" else "")
                    + " and the evaluator output below. Make targeted changes based on an explicit hypothesis; "
                    "then answer again with the complete corrected code between [BEGIN] and [DONE], as required above.\n")
        body.append(feedback or "")
    return "\n".join(body).rstrip() + "\n"


# ── gate (archived harness) ─────────────────────────────────────────────────────

def _run(argv: list[str], cwd: Path) -> dict:
    proc = subprocess.run(argv, cwd=cwd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    return {"argv": argv, "returncode": proc.returncode, "output": proc.stdout}


def gate_attempt(lane: dict, prob: str, attempt_dir: Path) -> dict:
    """Arch lane: overlays/arch/scripts/arch-blackbox-eval (arch check, arch build, iverilog, vvp).
    Direct lane: the archived coordinator's command shape (VERILOG_PROMPTING.md). Each gate runs in
    its own scratch cwd with a dataset symlink, because the testbenches dump wave.vcd into cwd."""
    src = attempt_dir / f"{prob}{lane['ext']}"
    gate_dir = attempt_dir / "gate"
    if gate_dir.exists():
        shutil.rmtree(gate_dir)
    gate_dir.mkdir()
    t0 = time.time()
    scratch = Path(tempfile.mkdtemp(prefix="ve-gate-"))
    try:
        (scratch / "dataset_spec-to-rtl").symlink_to(DATASET)
        env = dict(os.environ, ARCH_BIN=ARCH_BIN, ARCH_NO_LEARN="1")
        if lane["ve_lane"] == "arch":
            res_path = gate_dir / "result.json"
            log_path = gate_dir / "harness.log"
            subprocess.run([sys.executable, str(ARCH_HARNESS), prob, "--source", str(src), "--run-dir", str(gate_dir),
                            "--log", str(log_path), "--json", str(res_path)], cwd=scratch, env=env, text=True, capture_output=True)
            if not res_path.exists():
                raise DriverError(f"{prob}: arch-blackbox-eval produced no result; see {gate_dir}")
            r = json.loads(res_path.read_text())
            steps = {s["name"]: s["returncode"] for s in r.get("steps", [])}
            build_ok = steps.get("ARCH check") == 0 and steps.get("ARCH build") == 0
            log_text = log_path.read_text()
        else:
            steps_out = []
            if not src.exists():
                r = {"status": "fail", "mismatches": None, "samples": None, "steps": []}
                log_text = "No candidate file was produced.\n"
                build_ok = False
            else:
                ivvp = gate_dir / f"{prob}.ivvp"
                steps_out.append(("Icarus compile", _run(["iverilog", "-Wall", "-Winfloop", "-Wno-timescale", "-g2012", "-s", "tb",
                                                          "-o", str(ivvp), str(src), str(DATASET / f"{prob}_test.sv"), str(DATASET / f"{prob}_ref.sv")], scratch)))
                if steps_out[-1][1]["returncode"] == 0:
                    steps_out.append(("Icarus run", _run(["vvp", str(ivvp)], scratch)))
                status = "fail" if any(s["returncode"] != 0 for _, s in steps_out) else "pass"
                last = steps_out[-1][1]["output"]
                m = re.search(r"Mismatches:\s+(\d+)\s+in\s+(\d+)\s+samples", last)
                mism, samp = (int(m.group(1)), int(m.group(2))) if m else (None, None)
                if mism:
                    status = "fail"
                if status == "pass" and m is None:
                    status = "fail"          # no verdict line (timeout / crash) is a failure
                r = {"status": status, "mismatches": mism, "samples": samp,
                     "steps": [{"name": n, "returncode": s["returncode"], "argv": s["argv"]} for n, s in steps_out]}
                log_text = "\n".join(f"{n}:\n{s['output'].rstrip()}\n" for n, s in steps_out)
                build_ok = steps_out[0][1]["returncode"] == 0
            (gate_dir / "result.json").write_text(json.dumps(r, indent=2, sort_keys=True) + "\n")
            (gate_dir / "harness.log").write_text(log_text)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    if lane["ve_lane"] == "arch" and (gate_dir / f"{prob}.sv").exists():
        shutil.copyfile(gate_dir / f"{prob}.sv", attempt_dir / f"{prob}.sv")
    return {"status": r["status"], "mismatches": r.get("mismatches"), "samples": r.get("samples"), "build_ok": build_ok,
            "steps": {s["name"]: s["returncode"] for s in r.get("steps", [])},
            "gate_wall_s": round(time.time() - t0, 1), "log": log_text}


def feedback_text(gate: dict, lane: dict) -> str:
    """Archived data rule: pass/fail, compiler stdout/stderr, and the final total mismatch line only.
    No per-sample hints, no testbench text."""
    parts = [f"Result: FAIL."]
    log_text = gate.get("log", "")
    steps = gate.get("steps", {})
    sections = {}
    cur = None
    for line in log_text.splitlines():
        m = re.match(r"^(ARCH check|ARCH build|Icarus compile|Icarus run):$", line)
        if m:
            cur = m.group(1)
            sections[cur] = []
        elif cur:
            sections[cur].append(line)
    shown = False
    for name in ("ARCH check", "ARCH build", "Icarus compile"):
        if steps.get(name, 0) != 0:
            text = "\n".join(sections.get(name, [])).strip()
            parts.append(f"{name} failed:\n```\n{scrub(text)[-6000:]}\n```")
            shown = True
            break
    if not shown:
        run = "\n".join(sections.get("Icarus run", []))
        verdict = [l for l in run.splitlines() if l.startswith("Mismatches:") or l.strip() in ("TIMEOUT",)]
        if steps.get("Icarus run", 0) != 0 and not verdict:
            parts.append("Simulation did not finish normally (non-zero exit, no mismatch summary).")
        elif verdict:
            parts.append("Simulation result: " + "; ".join(verdict))
        else:
            parts.append("Simulation produced no mismatch summary.")
    return "\n\n".join(parts)


def scrub(text: str) -> str:
    out = []
    for line in text.splitlines():
        line = re.sub(r"/(?:private/)?(?:var/folders/\S+?/T|tmp)/ve-gate-\S+?/", "<workdir>/", line)
        line = line.replace(str(ROOT), "<repo>")
        if re.search(r"_test\.sv|_ref\.sv|Hint:", line):
            continue
        out.append(line)
    return "\n".join(out)


# ── stream parsing (identical to the CVDP driver) ───────────────────────────────

def parse_stream(stream_path: Path) -> dict:
    events = []
    for line in stream_path.read_text().splitlines():
        line = line.strip()
        if line:
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), {})
    result = next((e for e in events if e.get("type") == "result"), None)
    tool_calls, tool_uses = [], {}
    for e in events:
        if e.get("type") == "assistant":
            for c in e.get("message", {}).get("content", []):
                if c.get("type") == "tool_use":
                    tool_calls.append(c["name"])
                    tool_uses[c["id"]] = {"name": c["name"], "input": c.get("input")}
    advise = []
    for e in events:
        if e.get("type") == "user":
            content = e.get("message", {}).get("content")
            for c in content if isinstance(content, list) else []:
                if c.get("type") == "tool_result" and c.get("tool_use_id") in tool_uses:
                    tu = tool_uses[c["tool_use_id"]]
                    if tu["name"].endswith("arch_advise"):
                        cc = c.get("content")
                        if isinstance(cc, list):
                            cc = "\n".join(x.get("text", "") for x in cc if isinstance(x, dict))
                        advise.append({"query": tu["input"], "result": cc})
    return {"init": {k: init.get(k) for k in ("model", "permissionMode", "tools", "mcp_servers", "claude_code_version", "cwd")},
            "result": result, "tool_calls": tool_calls, "arch_advise": advise}


# ── one attempt ─────────────────────────────────────────────────────────────────

def run_attempt(lane: dict, run_dir: Path, prob: str, attempt: int, sandbox: Path, feedback: str | None, dry_run: bool) -> dict:
    if STOP.is_set():
        raise DriverError(f"{prob} attempt {attempt}: not started, the run is stopping after an earlier driver error")
    attempt_dir = run_dir / prob / f"attempt_{attempt:02d}"
    if attempt_dir.exists() and not (attempt_dir / "attempt.json").exists() and any(attempt_dir.iterdir()):
        aside = attempt_dir.with_name(f"{attempt_dir.name}.aborted-{time.strftime('%Y%m%dT%H%M%S')}")
        attempt_dir.rename(aside)
        log(f"{prob} attempt {attempt}: previous unfinished attempt moved to {aside.name}")
    attempt_dir.mkdir(parents=True, exist_ok=True)
    run_generator(lane, prob, attempt_dir)                       # writes <prob>_fullprompt.txt / _systemprompt.txt
    archived_fp = ARCHIVE[lane["ve_lane"]] / prob / f"{prob}_fullprompt.txt"
    prompt_identical = archived_fp.exists() and archived_fp.read_bytes() == (attempt_dir / f"{prob}_fullprompt.txt").read_bytes()
    prompt = build_prompt(lane, prob, attempt_dir, attempt, feedback)
    (attempt_dir / "prompt.md").write_text(prompt)
    if lane["mcp"]:
        (attempt_dir / "mcp.json").write_text(json.dumps(mcp_config(run_dir, sandbox), indent=2) + "\n")
    cmd = claude_cmd(lane, attempt_dir)
    env = clean_env(lane)
    (attempt_dir / "command.json").write_text(json.dumps({"argv": cmd, "cwd": str(sandbox), "env": env, "stdin": "prompt.md",
                                                          "timeout_s": ATTEMPT_TIMEOUT_S}, indent=2) + "\n")
    if dry_run:
        return {"attempt": attempt, "dry_run": True, "attempt_dir": str(attempt_dir), "fullprompt_identical_to_archive": prompt_identical}

    t0 = time.time()
    stream_path = attempt_dir / "stream.jsonl"
    timed_out = False
    with open(stream_path, "w") as out, open(attempt_dir / "stderr.txt", "w") as err:
        proc = subprocess.Popen(cmd, cwd=sandbox, env=env, stdin=subprocess.PIPE, stdout=out, stderr=err, text=True, start_new_session=True)
        try:
            proc.communicate(prompt, timeout=ATTEMPT_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            timed_out = True
            os.killpg(os.getpgid(proc.pid), 15)
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                os.killpg(os.getpgid(proc.pid), 9)
                proc.wait()
    agent_wall = time.time() - t0
    parsed = parse_stream(stream_path)
    result = parsed["result"]
    if result is not None:
        (attempt_dir / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    if parsed["arch_advise"]:
        (attempt_dir / "arch_advise.json").write_text(json.dumps(parsed["arch_advise"], indent=2) + "\n")
    if not timed_out and (proc.returncode != 0 or result is None or result.get("subtype") != "success" or result.get("is_error")):
        STOP.set()
        raise DriverError(f"{prob} attempt {attempt}: claude rc={proc.returncode}, result subtype="
                          f"{None if result is None else result.get('subtype')}, is_error={None if result is None else result.get('is_error')}: "
                          f"{'' if result is None else str(result.get('result'))[:200]!r}; see {attempt_dir}")
    # The agent's final reply is the graded answer (archived convention): save it as the response
    # and extract the candidate with the archived generator.
    (attempt_dir / f"{prob}_response.txt").write_text(str((result or {}).get("result", "")))
    cand = run_generator(lane, prob, attempt_dir)
    usage = (result or {}).get("usage", {}) or {}
    record = {
        "problem": prob, "attempt": attempt, "kind": "first_pass" if attempt == 1 else f"repair_{attempt - 1}",
        "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "fullprompt_identical_to_archive": prompt_identical,
        "agent_timed_out": timed_out, "claude_rc": proc.returncode,
        "init": parsed["init"], "num_turns": (result or {}).get("num_turns"),
        "duration_ms": (result or {}).get("duration_ms"), "duration_api_ms": (result or {}).get("duration_api_ms"),
        "agent_wall_s": round(agent_wall, 1),
        "usage": {k: usage.get(k) for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")},
        "model_usage_models": sorted(((result or {}).get("modelUsage") or {}).keys()),
        "tool_calls": parsed["tool_calls"], "n_tool_calls": len(parsed["tool_calls"]), "arch_advise_calls": len(parsed["arch_advise"]),
        "candidate_present": cand.exists(), "candidate_sha256": sha256(cand) if cand.exists() else None,
    }
    return record


def run_problem(lane: dict, lane_name: str, run_dir: Path, run_n: int, prob: str, dry_run: bool, resume: bool, archived: dict) -> dict:
    ext = lane["ext"]
    pdir = run_dir / prob
    final_path = pdir / "final.json"
    if resume and final_path.exists():
        log(f"{prob}: done (resume)")
        return json.loads(final_path.read_text())
    sandbox = SANDBOX_ROOT / lane_name / f"run{run_n}" / prob
    attempts: list[dict] = []
    feedback = None
    last_candidate: Path | None = None
    for attempt in range(1, MAX_REPAIRS + 2):
        adir = pdir / f"attempt_{attempt:02d}"
        done = adir / "attempt.json"
        if resume and done.exists() and json.loads(done.read_text()).get("gate"):
            a = json.loads(done.read_text())
            log(f"{prob} attempt {attempt}: reused (resume) -> {a['gate']['status']}")
        else:
            make_sandbox(lane, sandbox, prob, last_candidate)
            a = run_attempt(lane, run_dir, prob, attempt, sandbox, feedback, dry_run)
            if dry_run:
                log(f"{prob} attempt {attempt}: dry run -> {a['attempt_dir']} (full prompt identical to archive: {a['fullprompt_identical_to_archive']})")
                return {"problem": prob, "dry_run": True}
            a["gate"] = gate_attempt(lane, prob, adir)
            done.write_text(json.dumps({k: v for k, v in a.items() if k != "gate"} | {"gate": {k: v for k, v in a["gate"].items() if k != "log"}}, indent=2) + "\n")
            g = a["gate"]
            log(f"{prob} attempt {attempt}: {g['status']} mism={g['mismatches']}/{g['samples']} "
                f"tokens in/out/cw/cr={a['usage']['input_tokens']}/{a['usage']['output_tokens']}/"
                f"{a['usage']['cache_creation_input_tokens']}/{a['usage']['cache_read_input_tokens']} "
                f"agent={a['agent_wall_s']}s gate={g['gate_wall_s']}s tools={len(a['tool_calls'])}")
        attempts.append(a)
        if a["gate"]["status"] == "pass":
            break
        if "log" not in a["gate"]:
            a["gate"]["log"] = (adir / "gate" / "harness.log").read_text() if (adir / "gate" / "harness.log").exists() else ""
        feedback = feedback_text(a["gate"], lane)
        cand = adir / f"{prob}{ext}"
        last_candidate = cand if cand.exists() else last_candidate
    shutil.rmtree(sandbox, ignore_errors=True)

    first, last = attempts[0], attempts[-1]
    passed = last["gate"]["status"] == "pass" and (last["attempt"] - 1) <= MAX_REPAIRS   # Prob066 rule
    tok = lambda k: sum((a["usage"].get(k) or 0) for a in attempts)
    arc = archived.get(prob, {"status": "", "mismatches": None})
    row = {
        "problem": prob,
        "candidate": str((pdir / f"attempt_{last['attempt']:02d}" / f"{prob}{ext}").relative_to(ROOT)),
        "is_final": True, "archived_status": arc["status"], "archived_mismatches": arc["mismatches"],
        "arch_build_ok": last["gate"]["build_ok"] if ext == ".arch" else "n/a",
        "sim_result": last["gate"]["status"], "mismatches": last["gate"]["mismatches"], "samples": last["gate"]["samples"],
        "wall_time_s": last["gate"]["gate_wall_s"], "sv_identical": "n/a", "outcome_changed": last["gate"]["status"] != arc["status"],
        "lane": lane_name, "first_pass_result": first["gate"]["status"], "final_result": last["gate"]["status"],
        "passing_attempt": (last["attempt"] - 1) if passed else "", "attempts": len(attempts) - 1,
        "tokens_in": tok("input_tokens"), "tokens_out": tok("output_tokens"),
        "cache_write": tok("cache_creation_input_tokens"), "cache_read": tok("cache_read_input_tokens"),
        "wall_s": round(sum(a["agent_wall_s"] + a["gate"]["gate_wall_s"] for a in attempts), 1),
    }
    final = {"problem": prob, "passed": passed, "row": row,
             "attempts": [{k: v for k, v in a.items() if k != "gate"} | {"gate": {k: v for k, v in a["gate"].items() if k != "log"}} for a in attempts]}
    final_path.write_text(json.dumps(final, indent=2) + "\n")
    return final


def write_results(run_dir: Path, finals: list[dict]) -> None:
    with (run_dir / "results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=REVERIFY_COLUMNS + EXTRA_COLUMNS, extrasaction="ignore")
        w.writeheader()
        for fin in finals:
            w.writerow(fin["row"])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lane", choices=sorted(LANES), required=True)
    ap.add_argument("--run", type=int, required=True)
    ap.add_argument("--problems", nargs="*")
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    lane = LANES[a.lane]
    run_dir = RUNS / a.lane / f"run{a.run}"
    if run_dir.exists() and not a.resume and not a.dry_run and any(run_dir.glob("Prob*")):
        sys.exit(f"{run_dir} already has problem directories; pass --resume to continue it or pick another --run")
    run_dir.mkdir(parents=True, exist_ok=True)
    if a.jobs > 1 and lane["learn"] == "store":
        sys.exit("Lane A runs sequentially (the learning store accumulates in run order)")
    need = [STACK / "claude-settings.json", PROMPTS / lane["preamble"], DATASET / "problems.txt"]
    need += [SKILL_DIR / "SKILL.md", Path(ARCH_BIN), ARCH_HARNESS] if lane["docs"] == "skill" else [STACK / "VerilogCodingStyle.md"]
    need += [MCP_SERVER, MCP_PYTHON, STACK / "bin" / "arch-locked"] if lane["mcp"] else []
    for req in need:
        if not req.exists():
            sys.exit(f"missing prerequisite: {req}")
    if lane["docs"] == "skill":
        v = subprocess.run([ARCH_BIN, "--version"], text=True, capture_output=True).stdout.strip()
        if not v.endswith("0.72.2"):
            sys.exit(f"ARCH_BIN is {v!r}, expected arch 0.72.2")
    if lane["learn"] == "store":
        learn_dir = run_dir / "learn-home" / ".arch" / "learn"
        if learn_dir.exists() and not a.resume and any(learn_dir.iterdir()):
            sys.exit(f"{learn_dir} is not empty; a run must start from an empty learning store")
        learn_dir.mkdir(parents=True, exist_ok=True)

    todo = [p for p in problems() if not a.problems or p in set(a.problems)]
    archived = archived_final(lane["ve_lane"])
    fp_before = learn_store_fingerprint()
    run_meta = {"lane": a.lane, "run": a.run, "ve_lane": lane["ve_lane"], "model": MODEL, "effort": EFFORT, "seeds": "none (deterministic harness)",
                "max_repairs": MAX_REPAIRS, "attempt_timeout_s": ATTEMPT_TIMEOUT_S, "attempt_budget_usd_guard": ATTEMPT_BUDGET_USD,
                "claude_tools": CLAUDE_TOOLS, "claude_disallowed": CLAUDE_DISALLOWED,
                "arch_bin": ARCH_BIN, "arch_bin_sha256": sha256(Path(ARCH_BIN)) if Path(ARCH_BIN).exists() else None,
                "mcp": mcp_config(run_dir, Path("<sandbox>")) if lane["mcp"] else None,
                "generator": generator(lane), "preamble_sha256": sha256(PROMPTS / lane["preamble"]),
                "reference_doc_sha256": sha256(SKILL_DIR / "references" / "Arch_AI_Reference_Card.md") if lane["docs"] == "skill" else sha256(STACK / "VerilogCodingStyle.md"),
                "upstream_commit": subprocess.run(["git", "-C", str(UPSTREAM), "rev-parse", "HEAD"], text=True, capture_output=True).stdout.strip(),
                "claude_version": subprocess.run(["claude", "--version"], text=True, capture_output=True).stdout.strip(),
                "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "problems": todo, "jobs": a.jobs, "learn_store_before": fp_before}
    if a.resume and (run_dir / "run.json").exists():
        # keep the original start time; record every resume
        prev = json.loads((run_dir / "run.json").read_text())
        run_meta["started"] = prev.get("started", run_meta["started"])
        run_meta["resumed"] = prev.get("resumed", []) + [time.strftime("%Y-%m-%dT%H:%M:%S%z")]
        run_meta["learn_store_before"] = prev.get("learn_store_before", fp_before)
        fp_before = run_meta["learn_store_before"]
    (run_dir / "run.json").write_text(json.dumps(run_meta, indent=2) + "\n")

    finals: dict[str, dict] = {}
    failed: list[str] = []

    def one(prob):
        try:
            finals[prob] = run_problem(lane, a.lane, run_dir, a.run, prob, a.dry_run, a.resume, archived)
        except DriverError as e:
            log(f"DRIVER ERROR: {e}")
            with (run_dir / "DRIVER_ERROR.txt").open("a") as f:
                f.write(time.strftime("%Y-%m-%dT%H:%M:%S ") + str(e) + "\n")
            failed.append(prob)
            raise

    try:
        if a.jobs > 1:
            with ThreadPoolExecutor(max_workers=a.jobs) as ex:
                list(ex.map(one, todo))
        else:
            for p in todo:
                one(p)
    except DriverError:
        pass
    finally:
        if not a.dry_run:
            done = [finals[p] for p in todo if p in finals and not finals[p].get("dry_run")]
            if done:
                write_results(run_dir, done)
            run_meta["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
            run_meta["learn_store_after"] = learn_store_fingerprint()
            run_meta["global_learn_store_unchanged"] = run_meta["learn_store_after"] == fp_before
            run_meta["completed_problems"] = len(done)
            run_meta["driver_error"] = failed
            (run_dir / "run.json").write_text(json.dumps(run_meta, indent=2) + "\n")
            if done:
                log(f"{a.lane} run{a.run}: {len(done)} problems, first pass {sum(1 for d in done if d['attempts'][0]['gate']['status'] == 'pass')}, "
                    f"final {sum(1 for d in done if d['passed'])}; global ~/.arch/learn unchanged: {run_meta['global_learn_store_unchanged']}")
    return 2 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
