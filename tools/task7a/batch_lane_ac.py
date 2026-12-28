#!/usr/bin/env python3
"""Three serial repetitions of approved A or C, concurrent with other lanes."""
import argparse
import fcntl
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT/'runs/2026-09/gpt5-mini-v51-verilogeval'
LANES = {'arch-full':'A', 'arch-noretrieval':'C'}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--lane',required=True,choices=LANES)
    ap.add_argument('--approved-lane',choices=LANES)
    args=ap.parse_args()
    if args.approved_lane != args.lane:
        raise SystemExit('Explicit approval of this lane is required before launch.')
    letter=LANES[args.lane]
    status=BASE/f'lane-{letter}-batch-status.json'
    def save(state):
        state['updated']=time.strftime('%Y-%m-%dT%H:%M:%S%z')
        tmp=status.with_suffix('.tmp');tmp.write_text(json.dumps(state,indent=2)+'\n');tmp.replace(status)
    with (BASE/f'.lane-{letter}-batch.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if status.exists():raise SystemExit('Existing batch status; investigate before another launch.')
        state={'lane':args.lane,'repetitions':[1,2,3],'pid':os.getpid(),
               'started':time.strftime('%Y-%m-%dT%H:%M:%S%z'),
               'approval':f'Explicit lane {letter} launch approval supplied by coordinator.',
               'concurrency':'One worker per lane; repetitions serial; other approved lanes may overlap.',
               'model':'gpt-5-mini-2025-08-07','effort':'high',
               'automatic_retries':False,'state':'running','completed_repetitions':[]}
        save(state)
        for n in (1,2,3):
            state['current_repetition']=n;save(state)
            cmd=[sys.executable,str(ROOT/'tools/task7a/concurrent_lane.py'),
                 '--lane',args.lane,'--run',str(n),'--approved-lane',args.lane]
            with (BASE/f'lane-{letter}-run{n}.log').open('x') as log:
                proc=subprocess.Popen(cmd,cwd=ROOT,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
                state['worker_pid']=proc.pid;state['argv']=cmd;save(state)
                rc=proc.wait()
            path=BASE/args.lane/f'run{n}/run.json'
            result=json.loads(path.read_text()) if path.exists() else {}
            if rc or result.get('status')!='complete' or result.get('completed_problems')!=156:
                state.update(state='stopped',returncode=rc,reason=result.get('error','Incomplete repetition; inspect log'))
                save(state);return 1
            state['completed_repetitions'].append(n);save(state)
        state['state']='complete';state.pop('worker_pid',None);save(state)
    return 0

if __name__=='__main__':raise SystemExit(main())
