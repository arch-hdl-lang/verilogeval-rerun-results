#!/usr/bin/env python3
"""VerilogEval integration; frozen v51 generation/repair code is imported unchanged.
No model calls occur on import. `run` requires an explicit --approved-lane flag.
"""
from __future__ import annotations
import argparse, csv, fcntl, hashlib, importlib.util, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'runs/2026-09/gpt5-mini-v51-verilogeval'
FROZEN = BASE / 'frozen-v51'
UPSTREAM = ROOT / 'upstream/verilog-eval'
DATASET = UPSTREAM / 'dataset_spec-to-rtl'
COMMIT = 'c498220d0a52248f8e3fdffe279075215bde2da6'
sys.path.insert(0, str(FROZEN / 'tools'))
import run_lane as d
spec = importlib.util.spec_from_file_location('frozen_evaluator', FROZEN / 'evaluator/evaluate_candidate.py')
evaluator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evaluator)

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + '\n')

def records():
    return [{'id': p, 'toplevel': 'TopModule', 'prompt': (DATASET / f'{p}_prompt.txt').read_text()}
            for p in (DATASET / 'problems.txt').read_text().split()]

def verify_pins():
    rows = json.loads((BASE / 'v51-input-verification.json').read_text())
    for r in rows:
        if digest(FROZEN / r['path']) != r['sha256']:
            raise RuntimeError('Frozen input mismatch: ' + r['path'])
    actual = subprocess.check_output(['git', '-C', str(UPSTREAM), 'rev-parse', 'HEAD'], text=True).strip()
    if actual != COMMIT:
        raise RuntimeError('Upstream commit mismatch')
    dirty = subprocess.check_output(['git','-C',str(UPSTREAM),'status','--porcelain','--untracked-files=no'], text=True)
    if dirty:
        raise RuntimeError('Upstream tracked files modified')
    pins = json.loads((BASE / 'verilogeval-pins.json').read_text())
    for r in pins['inputs']:
        if digest(ROOT / r['path']) != r['sha256']:
            raise RuntimeError('VerilogEval input mismatch: ' + r['path'])
    if digest(BASE / 'arch-a-store') != digest(FROZEN / 'arch-a-store'):
        raise RuntimeError('Learning router differs from frozen v51')
    return {'frozen_files_verified': len(rows), 'verilogeval_files_verified': len(pins['inputs']), 'upstream_commit': actual}

def configure():
    d.ROOT = ROOT
    d.STACK = FROZEN / 'stack'
    d.PROMPTS = FROZEN / 'prompts'
    d.SKILL_DIR = FROZEN / 'skill/arch-programming'
    d.ARCH_BIN = str(d.STACK / 'bin/arch')
    d.MCP_SERVER = d.STACK / 'arch-v0.72.2/mcp/arch_mcp_server.py'
    d.LEARN_ROUTER = BASE / 'arch-a-store'
    d.SANDBOX_ROOT = BASE / 'workers'
    d.RUNS = BASE
    d.MODEL = 'gpt-5-mini-2025-08-07'
    d.EFFORT = 'high'
    d.MAX_REPAIRS = 4
    # The only replacement hooks used by frozen run_problem / run_attempt.
    d.learning_home = lambda run_dir: run_dir / 'learn-home'
    d.gate_attempt = gate_attempt
    d.saved_evaluator_feedback = lambda gate_dir, pid, seeds: (gate_dir / 'feedback.txt').read_text()


def invoke(argv, cwd, env, timeout=60):
    # Frozen process-group helper kills descendants on timeout.
    proc = evaluator.run_with_process_group(argv, cwd=cwd, env=env, timeout=timeout)
    return proc


def adapted_source(src, target, lane, rec):
    text = src.read_text()
    transformations = []
    for name in ['strip_translate_off_regions', 'strip_unsupported_if_qualifiers', 'adapt_packed_array_reads', 'apply_sv_compatibility_shims']:
        before = text
        fn = getattr(evaluator, name)
        text = fn(text, lane=lane['cvdp_lane'], problem_id=rec['id'], top=rec['toplevel']) if name == 'apply_sv_compatibility_shims' else fn(text)
        transformations.append({'name': name, 'fired': before != text,
            'before_sha256': hashlib.sha256(before.encode()).hexdigest(),
            'after_sha256': hashlib.sha256(text.encode()).hexdigest()})
    target.write_text(text)
    # Guard against accidentally changing the frozen pipeline's order or semantics.
    comparison = target.with_suffix('.frozen-comparison.sv')
    evaluator.copy_sv_for_sim(src, comparison, lane=lane['cvdp_lane'], problem_id=rec['id'], top=rec['toplevel'])
    assert comparison.read_bytes() == target.read_bytes()
    comparison.unlink()
    return transformations


def gate_attempt(lane, rec, attempt_dir):
    pid, top = rec['id'], rec['toplevel']
    gate = attempt_dir / 'gate'
    if gate.exists(): shutil.rmtree(gate)
    gate.mkdir(parents=True)
    start = time.monotonic()
    env = dict(os.environ, ARCH_NO_LEARN='1', HOME=str(gate/'private-home'), VVP_DUMPER='none')
    Path(env['HOME']).mkdir()
    source = attempt_dir / (top + lane['ext'])
    status, build_ok, logs, feedback, steps, transforms = 'missing', False, [], [], [], []
    def step(name, argv, simulator=False):
        try:
            proc = invoke(argv, gate, env)
            rc, output = proc.returncode, proc.stdout + proc.stderr
        except subprocess.TimeoutExpired:
            rc, output = 124, 'TIMEOUT after 60 seconds\n'
        steps.append({'name': name, 'argv': [str(x) for x in argv], 'returncode': rc})
        logs.append(name + ':\n' + output)
        if simulator:
            # Preserve complete behavioral diagnostics except hidden output hints,
            # source filenames, and initialization-hook bookkeeping.
            visible = [s for s in output.splitlines() if not s.startswith(('Hint:', 'TASK7A_INIT'))
                       and '_test.sv' not in s and '_ref.sv' not in s]
            feedback.append(name + ':\n' + '\n'.join(visible))
        else:
            # Do not reveal hidden harness source text or implementation names.
            visible = [s for s in output.splitlines() if '_test.sv' not in s and '_ref.sv' not in s]
            feedback.append(name + ':\n' + '\n'.join(visible))
        return rc, output
    if source.exists():
        status = 'build_fail'
        sv = source
        ok = True
        if lane['ext'] == '.arch':
            sv = attempt_dir / f'{top}.sv'
            ok = step('ARCH check', [d.ARCH_BIN, 'check', str(source)])[0] == 0
            if ok: ok = step('ARCH build', [d.ARCH_BIN, 'build', '-o', str(sv), str(source)])[0] == 0
        if ok:
            sim_source = gate / f'{top}.sv'
            transforms = adapted_source(sv, sim_source, lane, rec)
            exe = gate / 'simulation.ivvp'
            rc, _ = step('Icarus compile', ['iverilog', '-Wall', '-Winfloop', '-Wno-timescale', '-g2012', '-s', 'tb',
                          '-o', str(exe), str(sim_source), str(DATASET/f'{pid}_test.sv'), str(DATASET/f'{pid}_ref.sv')])
            build_ok = rc == 0
            if build_ok:
                write_json(gate/'input-initialization.json', {
                    'method': 'archived native-SV stimulus', 'input_zero_shim': False,
                    'testbench_modified': False, 'approval': 'User approved omitting CVDP initialization for all lanes.'})
                rc, output = step('Icarus run', ['vvp', str(exe), '-none'], True)
                matches = re.findall(r'^Mismatches:\s+(\d+)\s+in\s+(\d+)\s+samples\s*$', output, re.M)
                status = 'pass' if rc == 0 and matches and int(matches[-1][0]) == 0 and int(matches[-1][1]) > 0 else ('timeout' if rc == 124 else 'fail')
            exe.unlink(missing_ok=True)
    write_json(gate/'transforms.json', transforms)
    write_json(gate/'steps.json', steps)
    (gate/'harness.log').write_text('\n'.join(logs))
    clean = d.scrub('\n'.join(feedback))
    (gate/'feedback.txt').write_text(clean)
    row = {'problem': pid, 'top_module': top, 'arch_build_ok': build_ok, 'sim_result': status,
           'runtime': 'native-iverilog-deterministic', 'seeds': '', 'seed_results': status, 'lane': lane['cvdp_lane']}
    result = {'status': status, 'seed_results': status, 'seeds': '', 'row': row,
              'gate_wall_s': round(time.monotonic()-start, 3), 'log': clean}
    write_json(gate/'result.json', result)
    return result


def snapshot_store(run_dir, label):
    store = d.learning_home(run_dir)/'.arch/learn'
    files = [{'path': str(p.relative_to(store)), 'sha256': digest(p), 'bytes': p.stat().st_size}
             for p in sorted(store.rglob('*')) if p.is_file()] if store.exists() else []
    dest = run_dir / 'learning-snapshots' / label
    if dest.exists(): shutil.rmtree(dest)
    if store.exists(): shutil.copytree(store, dest)
    return {'files': files, 'empty': not files, 'snapshot': str(dest)}


def run(args):
    pins = verify_pins()
    configure()
    if args.run not in (1,2,3): raise RuntimeError('Expected repetition 1, 2, or 3')
    readiness = json.loads((BASE/'readiness.json').read_text())
    if not args.dry_run and not readiness['launch_ready']:
        raise RuntimeError('Launch blocked: ' + '; '.join(readiness['blockers']))
    if not args.dry_run and args.approved_lane != args.lane:
        raise RuntimeError('Explicit lane launch approval is required')
    version = subprocess.check_output([d.backend.CODEX_BIN,'--version'], text=True).strip()
    if version != 'codex-cli 0.142.5': raise RuntimeError('Codex version mismatch: '+version)
    controls = json.loads((BASE/'preflight/native-reference-controls.json').read_text())
    if not controls['all_match'] or controls['adapter_sha256'] != digest(__file__):
        raise RuntimeError('Current adapter has not passed native harness preflight')
    lane = d.LANES[args.lane]
    rd = BASE/args.lane/f'run{args.run}'
    if rd.exists() and not args.resume: raise RuntimeError('Run directory exists; use --resume (never overwrite)')
    todo = records()
    if args.problems:
        requested = set(args.problems)
        if requested - {p['id'] for p in todo}: raise RuntimeError('Unknown problem ID')
        todo = [p for p in todo if p['id'] in requested]
    rd.mkdir(parents=True, exist_ok=True)
    old = json.loads((rd/'run.json').read_text()) if (rd/'run.json').exists() else None
    if old and (old['problems'] != [p['id'] for p in todo] or old['dry_run'] != args.dry_run):
        raise RuntimeError('Resume selection / dry-run mode differs')
    before = d.learn_store_fingerprint()
    meta = old or {'lane': args.lane, 'run': args.run, 'model':d.MODEL, 'effort':d.EFFORT,
        'started':time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'dry_run': args.dry_run,
        'problems':[p['id'] for p in todo], 'seeds':[], 'max_repairs':4, 'artifact_followups_max':2,
        'codex_version': version, 'learning_policy':'fresh-empty-per-repetition' if lane['learn']=='store' else 'none',
        'private_learning_home':str(d.learning_home(rd)) if lane['learn']=='store' else None,
        'global_store_before':before, 'concurrency': 'one worker; no concurrent lanes launched by this coordinator',
        'pins': pins, 'input_initialization':'archived-native-SV; zero shim omitted with user approval', 'adapter_sha256':digest(__file__), 'compiler_sha256':digest(d.ARCH_BIN)}
    if old and old['adapter_sha256'] != digest(__file__): raise RuntimeError('Adapter changed since run start')
    if lane['learn'] == 'store' and not old:
        snap = snapshot_store(rd, 'start')
        if not snap['empty']: raise RuntimeError('New repetition store is not empty')
        meta['learning_start'] = snap
        (d.learning_home(rd)/'.arch/learn').mkdir(parents=True, exist_ok=True)
    write_json(rd/'run.json', meta)
    finals=[]
    try:
        for rec in todo:
            final = d.run_problem(lane,args.lane,rd,args.run,rec,args.dry_run,args.resume)
            if not args.dry_run:
                finals.append(final)
                d.write_results(rd, finals)
        meta['status']='dry-run' if args.dry_run else 'complete'
    except Exception as exc:
        meta['status']='interrupted'; meta['error']=str(exc)
        raise
    finally:
        meta['updated']=time.strftime('%Y-%m-%dT%H:%M:%S%z')
        meta['completed_problems']=len(finals)
        meta['global_store_after']=d.learn_store_fingerprint()
        meta['global_store_unchanged']=meta['global_store_before']==meta['global_store_after']
        if lane['learn']=='store': meta['learning_end']=snapshot_store(rd,'end')
        write_json(rd/'run.json',meta)
        if not meta['global_store_unchanged']: raise RuntimeError('Global learning store changed; stop and investigate')

if __name__ == '__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--lane',required=True,choices=sorted(d.LANES))
    ap.add_argument('--run',type=int,required=True)
    ap.add_argument('--problems',nargs='+')
    ap.add_argument('--resume',action='store_true')
    ap.add_argument('--dry-run',action='store_true')
    ap.add_argument('--approved-lane',choices=sorted(d.LANES))
    args=ap.parse_args()
    with (BASE/'.coordinator.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        run(args)
