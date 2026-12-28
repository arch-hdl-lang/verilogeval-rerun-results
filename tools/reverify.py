#!/usr/bin/env python3
"""Re-verify the archived ARCH-lane candidates with a different ARCH release.

No LLM, no MCP, no Codex: for every problem this recompiles the archived
candidate(s) with $ARCH_BIN and reruns the existing black-box harness
(overlays/arch/scripts/arch-blackbox-eval) against the pinned upstream
testbenches, then compares the outcome and the generated SV with the archive.

Usage:  ARCH_BIN=/path/to/arch tools/reverify.py [--out reverify/<version>] [--all-attempts]

Outputs under --out (default reverify/<arch --version>/):
  results.csv        one row per problem: the *final* candidate under the
                     max-4 repair budget (first pass if it passed, else the
                     first passing repair attempt <= 4, else attempt 4)
  all_candidates.csv one row per archived candidate (first pass + every repair attempt)
  runs/<problem>/    harness outputs (regenerated .sv, .ivvp, log, result json)
  logs/              harness log copied for every candidate that fails to build or simulate
  sv_diffs/          unified diff of regenerated vs archived SV where they differ
  SUMMARY.md, summary.json
Candidates are copied into runs/ before building; the archive is never written.
"""
import argparse, csv, difflib, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARCHIVE = ROOT / "artifacts/arch/runs/arch"
UPSTREAM = ROOT / "upstream/verilog-eval"
HARNESS = ROOT / "overlays/arch/scripts/arch-blackbox-eval"
MAX_ATTEMPTS = 4


def arch_version(arch_bin):
    out = subprocess.run([arch_bin, "--version"], text=True, capture_output=True).stdout.strip()
    return out.split()[-1] if out else "unknown"


def archived_summary():
    """(problem, candidate stem) -> {status, mismatches} from the lane's accounting
    summaries (the per-directory result files predate a uniform schema)."""
    m = {}
    fp = json.loads((ROOT / "reports/arch/first_pass_accounting_summary.json").read_text())
    for r in fp["results"]:
        m[(r["problem"], r["problem"])] = {"status": r["status"], "mismatches": r.get("mismatches")}
    rp = json.loads((ROOT / "reports/arch/repair_accounting_summary.json").read_text())
    for r in rp["results"]:
        m[(r["problem"], Path(r["source"]).stem)] = {"status": r["status"], "mismatches": r.get("mismatches")}
    return m


SUMMARY = archived_summary()


def archived_result(prob, stem, res_path):
    if (prob, stem) in SUMMARY:
        return SUMMARY[(prob, stem)]
    d = json.loads(res_path.read_text())
    if "status" in d:
        st = d["status"]
    elif "passed" in d or "pass" in d:
        st = "pass" if d.get("passed", d.get("pass")) else "fail"
    else:
        st = "pass" if d.get("mismatches") == 0 else "fail"
    return {"status": st, "mismatches": d.get("mismatches")}


def archived_candidates(pdir):
    """[(stem, source, archived_result_json)] in evaluation order."""
    prob = pdir.name
    cands = [(prob, pdir / f"{prob}.arch", pdir / "first_pass_result.json")]
    for src in sorted(pdir.glob("repair_attempt_*.arch")):
        cands.append((src.stem, src, pdir / f"{src.stem}_result.json"))
    return cands


def attempt_index(stem):
    m = re.search(r"repair_attempt_(\d+)$", stem)
    return int(m.group(1)) if m else 0


def final_candidate(prob, cands):
    fp = cands[0]
    if archived_result(fp[0], fp[0], fp[2])["status"] == "pass":
        return fp
    budget = [c for c in cands[1:] if attempt_index(c[0]) <= MAX_ATTEMPTS]
    for c in budget:
        if archived_result(prob, c[0], c[2])["status"] == "pass":
            return c
    return budget[-1] if budget else fp


def run_one(arch_bin, prob, stem, src, out):
    run_dir = out / "runs" / prob
    run_dir.mkdir(parents=True, exist_ok=True)
    local_src = run_dir / f"{stem}.arch"
    shutil.copyfile(src, local_src)
    log = run_dir / f"{stem}.log"
    res = run_dir / f"{stem}_result.json"
    env = dict(os.environ, ARCH_BIN=arch_bin)
    t0 = time.time()
    subprocess.run([sys.executable, str(HARNESS), prob, "--source", str(local_src),
                    "--run-dir", str(run_dir), "--log", str(log), "--json", str(res)],
                   cwd=UPSTREAM, env=env, text=True, capture_output=True)
    wall = time.time() - t0
    r = json.loads(res.read_text()) if res.exists() else {"status": "fail", "mismatches": None, "samples": None, "steps": []}
    steps = {s["name"]: s["returncode"] for s in r.get("steps", [])}
    build_ok = steps.get("ARCH check") == 0 and steps.get("ARCH build") == 0
    return r, build_ok, wall, log, run_dir / f"{stem}.sv"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--all-attempts", action="store_true", help="also re-verify every repair attempt (default: yes)")
    ap.add_argument("--problems", nargs="*")
    a = ap.parse_args()
    arch_bin = os.environ.get("ARCH_BIN")
    if not arch_bin or not os.access(arch_bin, os.X_OK):
        sys.exit("set ARCH_BIN to the arch binary to re-verify with")
    ver = arch_version(arch_bin)
    out = Path(a.out) if a.out else ROOT / "reverify" / f"v{ver}"
    for d in ("runs", "logs", "sv_diffs"):
        (out / d).mkdir(parents=True, exist_ok=True)
    if not (UPSTREAM / "dataset_spec-to-rtl").is_dir():
        sys.exit("upstream/verilog-eval submodule not initialised (git submodule update --init)")

    pdirs = sorted(p for p in ARCHIVE.iterdir() if p.is_dir())
    if a.problems:
        pdirs = [p for p in pdirs if p.name in set(a.problems)]
    rows_final, rows_all = [], []
    for pdir in pdirs:
        prob = pdir.name
        cands = archived_candidates(pdir)
        fin = final_candidate(prob, cands)
        for stem, src, ares_p in cands:
            ares = archived_result(prob, stem, ares_p)
            r, build_ok, wall, log, new_sv = run_one(arch_bin, prob, stem, src, out)
            old_sv = pdir / f"{stem}.sv"
            identical = new_sv.exists() and old_sv.exists() and new_sv.read_bytes() == old_sv.read_bytes()
            if new_sv.exists() and old_sv.exists() and not identical:
                diff = difflib.unified_diff(old_sv.read_text().splitlines(True), new_sv.read_text().splitlines(True),
                                            fromfile=f"archived/{prob}/{stem}.sv", tofile=f"v{ver}/{prob}/{stem}.sv")
                (out / "sv_diffs" / f"{prob}_{stem}.diff").write_text("".join(diff))
            if r["status"] != "pass" or not build_ok:
                shutil.copyfile(log, out / "logs" / f"{prob}_{stem}.log")
            row = {
                "problem": prob, "candidate": stem, "is_final": stem == fin[0],
                "archived_status": ares["status"], "archived_mismatches": ares.get("mismatches"),
                "arch_build_ok": build_ok, "sim_result": r["status"], "mismatches": r.get("mismatches"),
                "samples": r.get("samples"), "wall_time_s": f"{wall:.2f}",
                "sv_identical": identical if old_sv.exists() else "no_archived_sv",
                "outcome_changed": (r["status"] != ares["status"]) or (r.get("mismatches") != ares.get("mismatches")),
            }
            rows_all.append(row)
            if stem == fin[0]:
                rows_final.append(row)
            print(f"{prob:32s} {stem:24s} archived={ares['status']:4s} now={r['status']:4s} build={'ok' if build_ok else 'FAIL'} sv={'same' if identical else 'DIFF'} {wall:.1f}s", flush=True)

    fields = list(rows_all[0].keys())
    for name, rows in (("results.csv", rows_final), ("all_candidates.csv", rows_all)):
        with open(out / name, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)
    def summ(rows):
        return {"candidates": len(rows), "build_ok": sum(r["arch_build_ok"] for r in rows),
                "pass": sum(r["sim_result"] == "pass" for r in rows),
                "sv_identical": sum(r["sv_identical"] is True for r in rows),
                "outcome_changed": [f'{r["problem"]}/{r["candidate"]}: {r["archived_status"]}->{r["sim_result"]}' for r in rows if r["outcome_changed"]]}
    s = {"arch_version": ver, "arch_bin": arch_bin, "final": summ(rows_final), "all": summ(rows_all)}
    (out / "summary.json").write_text(json.dumps(s, indent=2) + "\n")
    f, al = s["final"], s["all"]
    (out / "SUMMARY.md").write_text(
        f"# Re-verification with arch {ver}\n\n"
        f"Final candidates (max-4 repair budget): {f['candidates']} problems, {f['build_ok']} build, {f['pass']} pass, "
        f"{f['sv_identical']} byte-identical generated SV, {len(f['outcome_changed'])} outcome changes.\n\n"
        f"All archived candidates: {al['candidates']} candidates, {al['build_ok']} build, {al['pass']} pass, "
        f"{al['sv_identical']} byte-identical SV, {len(al['outcome_changed'])} outcome changes.\n\n"
        + ("Outcome changes:\n" + "".join(f"- {x}\n" for x in al["outcome_changed"]) if al["outcome_changed"] else "No outcome changes.\n"))
    print(json.dumps(s, indent=2))


if __name__ == "__main__":
    main()
