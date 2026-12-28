#!/usr/bin/env python3
"""Prepare audited pins and three example prompts, without contacting any model."""
import json, shutil, subprocess
from pathlib import Path
import adapter as a

base=a.BASE
(base/'arch-a-store').write_bytes((a.FROZEN/'arch-a-store').read_bytes())
(base/'arch-a-store').chmod(0o755)
if not (base/'stack').exists(): (base/'stack').symlink_to('frozen-v51/stack',target_is_directory=True)
inputs=[a.DATASET/'problems.txt',a.ROOT/'overlays/arch/scripts/arch-blackbox-eval']
for rec in a.records():
    inputs.extend(a.DATASET/f"{rec['id']}_{kind}" for kind in ('prompt.txt','test.sv','ref.sv'))
a.write_json(base/'verilogeval-pins.json',{'upstream_commit':a.COMMIT,'inputs':[
    {'path':str(p.relative_to(a.ROOT)),'sha256':a.digest(p)} for p in inputs]})
# Audit archive manifest without overwriting its original historical checksum.
exceptions=[]; verified=0
for line in (a.ROOT/'checksums.sha256').read_text().splitlines():
    expected,path=line.split(None,1); path=path.strip(); actual=a.digest(a.ROOT/path)
    if expected!=actual:
        if path!='.gitignore': raise RuntimeError('Unapproved archive mismatch: '+path)
        exceptions.append({'path':path,'historical_sha256':expected,'current_sha256':actual,
                           'reason':'Archive .gitignore was already changed in committed TASK5 preparation; TASK7A adds generated-file exclusions.'})
    else: verified+=1
a.write_json(base/'preflight/archive-audit.json',{'verified':verified,'exceptions':exceptions})
a.configure()
rec=a.records()[0]
for lane_name,lane in a.d.LANES.items():
    rd=base/'preflight/rendered'/lane_name/'run1'
    sandbox=base/'preflight/workers'/lane_name
    a.d.make_sandbox(lane,sandbox,rec['toplevel'],None)
    result=a.d.run_attempt(lane,lane_name,rd,rec,1,sandbox,None,True)
    shutil.rmtree(sandbox)
a.write_json(base/'preflight/pins-verified.json',a.verify_pins())
print(json.dumps(a.verify_pins()))
