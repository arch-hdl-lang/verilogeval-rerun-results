"""Read-only, offline: python3 verify_package.py. No external dependencies."""
import csv,hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
from package_analysis import analyze,report,LANES
root=Path(__file__).resolve().parent
manifest=json.loads((root/'SHA256SUMS.json').read_text())
actual={str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() and p.name!='SHA256SUMS.json' and '__pycache__' not in p.parts}
assert actual==set(manifest),'Missing or unexpected package files'
for name,sha in manifest.items():assert hashlib.sha256((root/name).read_bytes()).hexdigest()==sha,name
pins=json.loads((root/'provenance/input-verification.json').read_text())
for pin in pins:
 p=root/'frozen-inputs'/pin['path']
 if pin['path'].endswith('/bin/arch'):
  assert not p.exists();continue
 assert hashlib.sha256(p.read_bytes()).hexdigest()==pin['sha256'],str(p)
for pin in json.loads((root/'provenance/verilogeval-pins.json').read_text())['inputs']:
 p=root/'benchmark'/pin['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==pin['sha256'],str(p)
d=analyze(root)
for name,rows in d.items():
 disk=list(csv.DictReader((root/'tables'/f'{name}.csv').open()))
 expected=[{k:'' if v is None else str(v) for k,v in x.items()} for x in rows]
 assert disk==expected,name
assert (root/'10-results.md').read_text()==report(d),'Report differs from recomputation'
for lane in LANES:
 for rep in range(1,4):
  rd=root/'raw'/lane/f'r{rep}';m=json.loads((rd/'run.json').read_text());assert m['completed_problems']==156 and m['global_store_unchanged']
  assert m['model']=='gpt-5-mini-2025-08-07' and m['effort']=='high' and m['max_repairs']==4
  csvrows={x['problem']:x for x in csv.DictReader((rd/'results.csv').open())};assert len(csvrows)==156
  for p in rd.glob('*/final.json'):
   f=json.loads(p.read_text());row=csvrows[f['problem']]
   for k,v in f['row'].items():assert row[k]==('' if v is None else str(v)),(p,k)
   for a in f['attempts']:
    ap=p.parent/f"attempt_{a['attempt']:02d}";raw=json.loads((ap/'attempt.json').read_text())
    for k,v in a.items():
     if k!='gate':assert raw[k]==v,(ap,k)
    gate=json.loads((ap/'gate/result.json').read_text());assert gate['status']==a['gate']['status']
    assert hashlib.sha256((ap/'prompt.md').read_bytes()).hexdigest()==a['prompt_sha256']
    if a['candidate_present']:
     cand=ap/('TopModule.sv' if lane=='B' else 'TopModule.arch');assert hashlib.sha256(cand.read_bytes()).hexdigest()==a['candidate_sha256']
    assert a['artifact_completion']['followups_used']<=2
 if lane=='A':
  for rep in range(1,4):
   m=json.loads((root/'raw/A'/f'r{rep}'/'run.json').read_text());assert m['learning_start']['empty']
   for phase in ['start','end']:
    for x in m[f'learning_{phase}']['files']:
     p=root/'learning'/f'r{rep}'/phase/x['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==x['sha256']
 rr=[x for x in d['runs'] if x['lane']==lane];print(lane,{'first':sum(x['first'] for x in rr),'final':sum(x['final'] for x in rr),'repairs':sum(x['repairs'] for x in rr)})
assert len(d['cases'])==1404 and len(d['attempts'])==2112
print(f"PASS: {len(manifest)} hashes; 1,404 cases; 2,112 evaluated attempts; nine CSVs; report/tables, frozen inputs, candidates, prompts, usage and learning snapshots verified.")
