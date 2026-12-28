#!/usr/bin/env python3
"""User-approved lane B launch: three serial repetitions; never auto-retry."""
import fcntl
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT/'runs/2026-09/gpt5-mini-v51-verilogeval'
STATUS = BASE/'lane-B-batch-status.json'

def save(record):
    record['updated'] = time.strftime('%Y-%m-%dT%H:%M:%S%z')
    temporary = STATUS.with_suffix('.tmp')
    temporary.write_text(json.dumps(record, indent=2)+'\n')
    temporary.replace(STATUS)

def main():
    with (BASE/'.lane-B-batch.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if STATUS.exists():
            raise SystemExit('A batch status already exists; investigate before another launch.')
        state = {'lane':'sv-symmetrized', 'repetitions':[1,2,3], 'pid':os.getpid(),
                 'started':time.strftime('%Y-%m-%dT%H:%M:%S%z'),
                 'approval':'User explicitly approved lane B: 3 repetitions, 468 problem runs.',
                 'model':'gpt-5-mini-2025-08-07', 'effort':'high',
                 'concurrency':'sequential repetitions; one problem worker; no A/C launches',
                 'automatic_retries':False, 'state':'running','completed_repetitions':[]}
        save(state)
        for n in (1,2,3):
            state['current_repetition']=n;save(state)
            with (BASE/f'lane-B-run{n}.log').open('x') as log:
                cmd=[sys.executable,str(ROOT/'tools/task7a/adapter.py'),'--lane','sv-symmetrized',
                     '--run',str(n),'--approved-lane','sv-symmetrized']
                proc=subprocess.Popen(cmd,cwd=ROOT,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
                state['worker_pid']=proc.pid;state['argv']=cmd;save(state)
                rc=proc.wait()
            metadata=BASE/'sv-symmetrized'/f'run{n}'/'run.json'
            result=json.loads(metadata.read_text()) if metadata.exists() else {}
            if rc or result.get('status')!='complete' or result.get('completed_problems')!=156:
                state.update(state='stopped',returncode=rc,reason=result.get('error','Incomplete repetition; inspect its log'))
                save(state);return 1
            state['completed_repetitions'].append(n);save(state)
        state['state']='complete';state.pop('worker_pid',None);save(state)
        return 0

if __name__=='__main__':
    raise SystemExit(main())
