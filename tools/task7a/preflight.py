#!/usr/bin/env python3
"""Local simulator controls only; never calls a model or edits archived tests."""
import json, os, re, shutil, subprocess, time
from pathlib import Path
import adapter as a

a.configure(); a.verify_pins()
build=a.BASE/'preflight/build'; build.mkdir(parents=True,exist_ok=True)
start=time.monotonic(); rows=[]
lane=a.d.LANES['sv-symmetrized']
for rec in a.records():
    adir=build/'native-reference-controls'/rec['id']; adir.mkdir(parents=True,exist_ok=True)
    text=(a.DATASET/f"{rec['id']}_ref.sv").read_text()
    candidate=re.sub(r'\bmodule\s+RefModule\b','module TopModule',text,count=1)
    assert candidate!=text
    (adir/'TopModule.sv').write_text(candidate)
    result=a.gate_attempt(lane,rec,adir)
    # Baseline uses the exact same source and archived tests, without init VPI.
    exe=adir/'baseline.ivvp'
    env=dict(os.environ,ARCH_NO_LEARN='1',VVP_DUMPER='none',HOME=str(adir/'gate/private-home'))
    compile=a.invoke(['iverilog','-g2012','-s','tb','-o',str(exe),str(adir/'gate/TopModule.sv'),
                     str(a.DATASET/f"{rec['id']}_test.sv"),str(a.DATASET/f"{rec['id']}_ref.sv")],adir,env)
    if compile.returncode:
        baseline='build_fail'
        (adir/'baseline.log').write_text(compile.stdout+compile.stderr)
    else:
        run=a.invoke(['vvp',str(exe),'-none'],adir,env)
        (adir/'baseline.log').write_text(run.stdout+run.stderr); exe.unlink()
        m=re.findall(r'Mismatches:\s+(\d+)\s+in\s+(\d+)\s+samples',run.stdout)
        baseline='pass' if run.returncode==0 and m and int(m[-1][0])==0 and int(m[-1][1])>0 else 'fail'
    rows.append({'problem':rec['id'],'baseline':baseline,'native_adapter':result['status'],
                 'initialization':json.loads((adir/'gate/input-initialization.json').read_text()) if (adir/'gate/input-initialization.json').exists() else None})
    if len(rows)%25==0: print(len(rows),'controls completed',flush=True)
a.write_json(a.BASE/'preflight/native-reference-controls.json',{'kind':'reference-as-candidate controls, not model outcomes',
    'adapter_sha256':a.digest(a.__file__), 'wall_s':round(time.monotonic()-start,2),'rows':rows,'all_match':all(r['baseline']==r['native_adapter'] for r in rows)})
assert all(r['baseline']==r['native_adapter']==('build_fail' if r['problem']=='Prob099_m2014_q6c' else 'pass') for r in rows)
# Negative behavioral and compilation controls: must not become false passes.
rec=a.records()[0]; negative=[]
for name,code,expect in [('wrong-output',"module TopModule(output zero); assign zero=1'b1; endmodule\n",'fail'),
                         ('invalid-syntax','module TopModule ???\n','build_fail')]:
    adir=build/name; adir.mkdir(exist_ok=True); (adir/'TopModule.sv').write_text(code)
    result=a.gate_attempt(lane,rec,adir)
    assert result['status']==expect,result
    negative.append({'name':name,'status':result['status']})
a.write_json(a.BASE/'preflight/negative-controls.json',negative)
print('All native reference and negative controls passed',flush=True)
