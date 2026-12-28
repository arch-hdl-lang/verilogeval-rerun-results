#!/usr/bin/env python3
"""Verify TASK7A preparation evidence; this is not a completed-run verifier."""
import json
import adapter as a
pins=a.verify_pins()
controls=json.loads((a.BASE/'preflight/reference-controls.json').read_text())['rows']
assert len(controls)==156
assert all(r['baseline']==('build_fail' if r['problem']=='Prob099_m2014_q6c' else 'pass') for r in controls)
assert sum(r['baseline']!=r['with_input_init'] for r in controls)==14
assert json.loads((a.BASE/'preflight/mcp-smoke.json').read_text())['global_store_unchanged']
assert json.loads((a.BASE/'readiness.json').read_text())['launch_ready']
native=json.loads((a.BASE/'preflight/native-reference-controls.json').read_text())
assert native['adapter_sha256']==a.digest(a.__file__)
assert len(native['rows'])==156 and native['all_match']
assert all(r['baseline']==r['native_adapter']==('build_fail' if r['problem']=='Prob099_m2014_q6c' else 'pass') for r in native['rows'])
assert all(r['initialization'] is None or r['initialization']['input_zero_shim'] is False for r in native['rows'])
for lane in a.d.LANES:
    prompt=a.BASE/'preflight/rendered'/lane/'run1/Prob001_zero/attempt_01/prompt.md'
    a.configure()
    assert prompt.read_text()==a.d.build_prompt(a.d.LANES[lane],a.records()[0],1,None)
print(json.dumps({'verified':pins,'baseline_pass':155,'known_baseline_build_failure':'Prob099_m2014_q6c',
                  'historical_rejected_initialization_incompatibilities':14,'native_gate_matches_baseline':156,'launch_ready':True,'model_calls':0},indent=2))
