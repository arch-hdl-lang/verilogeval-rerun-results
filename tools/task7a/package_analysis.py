"""Pure standard-library analysis of the portable TASK7A reviewer package."""
import csv,json,re,statistics
from pathlib import Path
LANES={'A':'arch-full','B':'sv-symmetrized','C':'arch-noretrieval'}
def read(p): return json.loads(p.read_text())
def analyze(root):
 cases=[];attempts=[];retrieval=[];transforms=[];runs=[];exposure=[]
 for lane,name in LANES.items():
  for rep in range(1,4):
   rd=root/'raw'/lane/f'r{rep}';meta=read(rd/'run.json');assert meta['status']=='complete'
   fs=sorted(rd.glob('*/final.json'));assert len(fs)==156
   start=len(cases);rs=[]
   for p in fs:
    d=read(p);aa=d['attempts'];pid=d['problem'];assert 1<=len(aa)<=5
    assert d['passed']==(aa[-1]['gate']['status']=='pass')
    assert d['row']['attempts']==len(aa)-1
    c=dict(lane=lane,repetition=rep,problem=pid,first_pass=aa[0]['gate']['status']=='pass',final_pass=d['passed'],repairs=len(aa)-1,evaluated_attempts=len(aa),artifact_followups=sum(a.get('artifact_completion',{}).get('followups_used',0) for a in aa),uncached_input=sum(a['usage']['input_tokens'] for a in aa),cache_read_input=sum(a['usage']['cache_read_input_tokens'] for a in aa),output=sum(a['usage']['output_tokens'] for a in aa),agent_seconds=round(sum(a['agent_wall_s'] for a in aa),3),gate_seconds=round(sum(a['gate']['gate_wall_s'] for a in aa),3),source=str(p.relative_to(root)))
    cases.append(c)
    for a in aa:
     n=a['attempt'];ap=p.parent/f'attempt_{n:02d}';ac=a.get('artifact_completion',{})
     ar=dict(lane=lane,repetition=rep,problem=pid,attempt=n,kind=a['kind'],status=a['gate']['status'],artifact_followups=ac.get('followups_used',0),raw_artifact=ac.get('raw_check'),final_artifact=ac.get('final_check'),uncached_input=a['usage']['input_tokens'],cache_read_input=a['usage']['cache_read_input_tokens'],output=a['usage']['output_tokens'],cache_write=a['usage']['cache_creation_input_tokens'],agent_seconds=a['agent_wall_s'],gate_seconds=a['gate']['gate_wall_s'],agent_timed_out=a['agent_timed_out'],codex_rc=a['codex_rc'],advise_calls=a.get('arch_advise_calls',0),source=str((ap/'attempt.json').relative_to(root)))
     attempts.append(ar)
     tp=ap/'gate/transforms.json'
     if tp.exists():
      for t in read(tp): transforms.append(dict(lane=lane,repetition=rep,problem=pid,attempt=n,**t))
     adv=ap/'arch_advise.json'
     if adv.exists():
      for i,advrec in enumerate(read(adv),1):
       txt='\n'.join(x.get('text','') for x in (advrec.get('result') or {}).get('content',[]) if x.get('type')=='text')
       matches=len(re.findall(r'match #\d+',txt))
       retrieval.append(dict(lane=lane,repetition=rep,problem=pid,attempt=n,call=i,query=json.dumps(advrec.get('query'),ensure_ascii=False),matches=matches,returned_matches=matches>0,error=bool((advrec.get('result') or {}).get('isError')) or '[ERROR]' in txt,source=str(adv.relative_to(root))))
   cc=cases[start:];ats=[a for a in attempts if a['lane']==lane and a['repetition']==rep]
   runs.append(dict(lane=lane,repetition=rep,cases=len(cc),first=sum(c['first_pass'] for c in cc),final=sum(c['final_pass'] for c in cc),repairs=sum(c['repairs'] for c in cc),evaluated_attempts=sum(c['evaluated_attempts'] for c in cc),artifact_followups=sum(c['artifact_followups'] for c in cc),uncached_input=sum(c['uncached_input'] for c in cc),cache_read_input=sum(c['cache_read_input'] for c in cc),output=sum(c['output'] for c in cc),agent_seconds=round(sum(c['agent_seconds'] for c in cc),3),gate_seconds=round(sum(c['gate_seconds'] for c in cc),3),started=meta['started'],finished=meta['updated'],source=str((rd/'results.csv').relative_to(root))))
   if lane=='A':
    rr=[x for x in retrieval if x['repetition']==rep];ev=root/'learning'/f'r{rep}'/'end/events.jsonl';events=[json.loads(x) for x in ev.read_text().splitlines() if x.strip()] if ev.exists() else []
    exposure.append(dict(repetition=rep,start_empty=meta['learning_start']['empty'],calls=sum(x['advise_calls'] for x in ats),recorded_responses=len(rr),queries_with_matches=sum(x['returned_matches'] for x in rr),match_occurrences=sum(x['matches'] for x in rr),cases_exposed=len({x['problem'] for x in rr if x['returned_matches']}),initial_cases_exposed=len({x['problem'] for x in rr if x['returned_matches'] and x['attempt']==1}),end_events=len(events),feature_events=sum(x.get('kind')=='feature' for x in events),fix_events=sum(x.get('kind')=='error_fix' for x in events),global_store_unchanged=meta['global_store_unchanged']))
 order=[];delta=[];never=[];comparison=[]
 for lane in LANES:
  for rep in range(1,4):
   cc=[x for x in cases if x['lane']==lane and x['repetition']==rep]
   for half in [1,2]:
    hh=[x for x in cc if (int(x['problem'][4:7])<=78)==(half==1)]
    order.append(dict(lane=lane,repetition=rep,half='first78' if half==1 else 'last78',cases=len(hh),first=sum(x['first_pass'] for x in hh),final=sum(x['final_pass'] for x in hh),repairs=sum(x['repairs'] for x in hh)))
  for pid in sorted({x['problem'] for x in cases}):
   cc=[x for x in cases if x['lane']==lane and x['problem']==pid]
   if not any(x['final_pass'] for x in cc):never.append(dict(lane=lane,problem=pid))
 for rep in range(1,4):
  a=next(x for x in runs if x['lane']=='A' and x['repetition']==rep);c=next(x for x in runs if x['lane']=='C' and x['repetition']==rep)
  delta.append(dict(repetition=rep,first=a['first']-c['first'],final=a['final']-c['final'],repairs=a['repairs']-c['repairs']))
 for pid in sorted({x['problem'] for x in cases}):
  row=dict(problem=pid,archived_gpt55='unavailable: original result records not found')
  for lane in LANES:
   cc=[x for x in cases if x['lane']==lane and x['problem']==pid];row[lane+'_first_of3']=sum(x['first_pass'] for x in cc);row[lane+'_final_of3']=sum(x['final_pass'] for x in cc);row[lane+'_repairs']=sum(x['repairs'] for x in cc)
  comparison.append(row)
 return dict(cases=cases,attempts=attempts,runs=runs,retrieval=retrieval,transforms=transforms,exposure=exposure,order=order,delta=delta,never=never,comparison=comparison)
def write_csv(p,rows):
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('w',newline='') as f:
  if rows:
   w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def table(headers,rows):
 return '| '+' | '.join(headers)+' |\n|'+'|'.join(['---']*len(headers))+'|\n'+''.join('| '+' | '.join(str(v) for v in r)+' |\n' for r in rows)
def report(d):
 r=d['runs'];c=d['cases'];a=d['attempts'];out=['# TASK7A: VerilogEval on the frozen v51 stack\n', 'Completed GPT-5-mini-2025-08-07, high-effort experiment: 156 problems × 3 lanes × 3 repetitions = 1,404 completed cases. A is ARCH with MCP and a fresh private learning store per repetition; B is SystemVerilog with the symmetrized style/lint setup; C is ARCH without MCP/retrieval.\n', '## Results\n',table(['Lane','Repetition','First /156','Final /156','Repairs','Artifact followups'],[[x[k] for k in ['lane','repetition','first','final','repairs','artifact_followups']] for x in r]),'Source: [per-run table](tables/runs.csv), the nine linked results.csv files in its source column, and [all case records](tables/cases.csv). First pass means the first evaluated candidate, after any bounded artifact completion; it is not necessarily the first model turn.\n','## Lane aggregates\n']
 ag=[]
 for lane in LANES:
  rr=[x for x in r if x['lane']==lane];cc=[x for x in c if x['lane']==lane]
  ag.append([lane,sum(x['first'] for x in rr),sum(x['final'] for x in rr),f"{statistics.mean(x['first'] for x in rr):.2f} [{min(x['first'] for x in rr)}–{max(x['first'] for x in rr)}]",f"{statistics.mean(x['final'] for x in rr):.2f} [{min(x['final'] for x in rr)}–{max(x['final'] for x in rr)}]",sum(x['repairs'] for x in rr),f"{statistics.mean(x['repairs'] for x in rr):.2f} [{min(x['repairs'] for x in rr)}–{max(x['repairs'] for x in rr)}]",f"{statistics.mean(x['evaluated_attempts'] for x in cc):.3f}"])
 out += [table(['Lane','First /468','Final /468','Mean first [range]','Mean final [range]','Repairs','Mean repairs [range]','Mean attempts/case'],ag),'C has 7 more first-pass successes, 2 more final passes, and 15 fewer repairs than B. A has 1 fewer first-pass success, 5 fewer final passes, and the same repair count as B. These are small descriptive differences, not evidence of statistical superiority. The A configuration does not show an aggregate benefit in this experiment. Sources: [runs](tables/runs.csv), [cases](tables/cases.csv).\n','## Tokens, attempts and time\n']
 rows=[]
 for lane in LANES:
  rr=[x for x in r if x['lane']==lane]
  rows.append([lane]+[f"{sum(x[k] for x in rr):,}" for k in ['uncached_input','cache_read_input','output']]+['NA',sum(x['evaluated_attempts'] for x in rr),f"{sum(x['agent_seconds']+x['gate_seconds'] for x in rr)/3600:.2f}",f"{sum(x['agent_seconds']+x['gate_seconds'] for x in rr)/468:.1f}"])
 out += [table(['Lane','Uncached input','Cache-read input','Output','Cache-write','Evaluated attempts','Agent+gate hours','Seconds/case'],rows),'Sources: [attempts](tables/attempts.csv), [runs](tables/runs.csv). Output includes reasoning tokens; do not add reasoning again. Normalized uncached input and cache-read input are disjoint. Cache-write is unreported, not zero. Usage includes recorded artifact followups. Agent+gate time is summed measured time, not calendar duration; concurrent lanes overlap. Per-run start/end times are in runs.csv. No billing cost is inferred.\n','## A versus C\n',table(['Repetition','A−C first','A−C final','A−C repairs'],[[x[k] for k in ['repetition','first','final','repairs']] for x in d['delta']]),'Source: [delta](tables/delta.csv). A−C combines MCP availability, tool interactions, prompt/tool schemas, and learning retrieval; it does not isolate the causal contribution of learning. Stores start empty for each repetition and accumulate only within that repetition.\n','## Never passed in any repetition\n']
 for lane in LANES:out.append('- '+lane+': '+', '.join(x['problem'] for x in d['never'] if x['lane']==lane)+'\n')
 out+=['\nSource: [never-pass sets](tables/never.csv), derived from all final.json records.\n','## First 78 versus last 78\n',table(['Lane','Rep','Order half','N','First','Final','Repairs'],[[x[k] for k in ['lane','repetition','half','cases','first','final','repairs']] for x in d['order']]),'Source: [order](tables/order.csv). Fixed benchmark order is confounded with problem difficulty; this is not a causal learning-effect estimate.\n','## A retrieval exposure\n',table(['Rep','Empty start','Advice calls','Responses','Queries with matches','Matches returned','Cases exposed','Initial cases exposed','End events','Feature events','Fix events'],[[x[k] for k in ['repetition','start_empty','calls','recorded_responses','queries_with_matches','match_occurrences','cases_exposed','initial_cases_exposed','end_events','feature_events','fix_events']] for x in d['exposure']]),'Sources: [exposure](tables/exposure.csv), [retrieval](tables/retrieval.csv), raw per-attempt arch_advise.json responses, and [learning snapshots](learning/). Exposure means a tool response contained a `match #N` entry; it does not establish that the model used it or benefited. Counts are return occurrences, not unique learn-store entries. Feature insertion can occur before a successful compiler/evaluator result, so the store is not a verified-success library. No feature filtering or later proposed store fixes were applied. The global store fingerprint was unchanged in all nine run records.\n','## Artifact completion and interruptions\n']
 rows=[]
 for lane in LANES:
  aa=[x for x in a if x['lane']==lane];rows.append([lane,sum(x['artifact_followups'] for x in aa),sum(x['artifact_followups']>0 for x in aa),sum(x['raw_artifact']!='pass' for x in aa),sum(x['agent_timed_out'] for x in aa),sum(x['codex_rc']!=0 for x in aa)])
 out += [table(['Lane','Extra turns','Affected attempts','Raw artifact non-pass','Agent timeouts','Nonzero agent RC'],rows),'Source: [attempts](tables/attempts.csv), raw artifact-completion.json and [batch/run logs](provenance/logs/). Up to two local followups per evaluated attempt were permitted in every lane, with time/tokens charged. Missing or structurally incomplete artifacts are checked locally; this is not full functional repair. No coordinator restart or manual candidate replacement occurred. C repetition 3, Prob137 attempt 4 took 1,509 seconds but completed within the 1,800-second model-attempt timeout. No automatic recovery policy was added.\n','## Archived comparison and sentinel problems\n','[Per-problem comparison](tables/comparison.csv) contains current A/B/C first/final counts and repairs for every problem. The requested historical GPT-5.5 result records were not found in the original worktree, repository result files, or Downloads search. Its column is explicitly unavailable. Older ARCH/SV archives are not established as GPT-5.5 and are not substituted. This is the remaining historical-evidence limitation; current nine-run results are complete.\n']
 sent=[x for x in c if x['problem'].startswith(('Prob066_','Prob099_'))]
 out += [table(['Problem','Lane','Rep','First','Final','Repairs'],[[x[k] for k in ['problem','lane','repetition','first_pass','final_pass','repairs']] for x in sent]),'Prob066 passed in '+', '.join(f"{x['lane']} r{x['repetition']}" for x in sent if x['problem'].startswith('Prob066') and x['final_pass'])+'; Prob099 passed in no lane/repetition. Source: [cases](tables/cases.csv).\n','Prob066 retains the archived **out-of-budget repair** classification: the historical seventh repair is not a success under a four-repair budget. It is not a demonstrated harness bug. This experiment allows initial candidate plus four repairs (five evaluated candidates); CSV `passing_attempt` is zero-based repair index. Prob099 retains the archived harness/reference interface inconsistency: the reference itself fails compilation. Both remain in every denominator; no post-hoc rescoring. See [native reference controls](provenance/preflight/native-reference-controls.json).\n','## Protocol and provenance\n','See [20-harness-and-provenance.md](20-harness-and-provenance.md) for approved deviations, exact compiler pin, native initialization exception, frozen wording limitations, concurrent execution, and package contents. The copied [00-stack.md](00-stack.md) is the original CVDP stack document; the addendum governs this VerilogEval report. [SHA256SUMS.json](SHA256SUMS.json) covers every packaged file except itself. Run `python3 verify_package.py` for a dependency-free integrity and headline recomputation.\n']
 return '\n'.join(out)
