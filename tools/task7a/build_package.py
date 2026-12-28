"""Build a portable reviewer package from completed runs; never calls a model."""
import hashlib,json,shutil,subprocess,sys,re
from pathlib import Path
sys.dont_write_bytecode=True
from package_analysis import analyze,write_csv,report,LANES
ROOT=Path(__file__).resolve().parents[2];BASE=ROOT/'runs/2026-09/gpt5-mini-v51-verilogeval';OUT=ROOT/'reviewer-packages/task7a-verilogeval-v51-2026-09-18'
def cp(src,dst):
 dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if OUT.exists():raise SystemExit('Refuse to overwrite existing reviewer package')
OUT.mkdir(parents=True)
for name in ['00-stack.md','TASK7A.md']:cp(BASE/name,OUT/name)
for name in ['ADAPTER_REVIEW.md','CONCURRENT_AC.md','readiness.json','concurrent-launch.json','verilogeval-pins.json']:
 cp(BASE/name,OUT/'provenance'/name)
cp(BASE/'v51-input-verification.json',OUT/'provenance/input-verification.json')
for src in BASE.glob('lane-*'):
 if src.is_file():cp(src,OUT/'provenance/logs'/src.name)
for src in (BASE/'preflight').rglob('*'):
 if src.is_file() and not any(x in src.parts for x in ['build','workers','__pycache__']) and src.suffix in ['.json','.md','.log','.txt','.toml']:
  cp(src,OUT/'provenance/preflight'/src.relative_to(BASE/'preflight'))
for pin in json.loads((BASE/'v51-input-verification.json').read_text()):
 src=BASE/'frozen-v51'/pin['path'];assert digest(src)==pin['sha256'],src
 if pin['path'].endswith('/bin/arch'):continue
 cp(src,OUT/'frozen-inputs'/pin['path'])
for pin in json.loads((BASE/'verilogeval-pins.json').read_text())['inputs']:
 src=ROOT/pin['path'];assert digest(src)==pin['sha256'],src;cp(src,OUT/'benchmark'/pin['path'])
for name in ['reports/arch/FINAL_REPORT.md','reports/direct-verilog/FINAL_REPORT.md','reports/arch/repair_accounting_summary.json','reports/direct-verilog/repair_accounting_summary.json']:
 cp(ROOT/name,OUT/'provenance/older-archive'/name)
for src in (ROOT/'tools/task7a').glob('*.py'):cp(src,OUT/'analysis'/src.name)
cp(ROOT/'tools/task7a/input_init.c',OUT/'analysis/input_init.c')
for name in ['package_analysis.py','verify_package.py']:cp(ROOT/'tools/task7a'/name,OUT/name)
allow={'attempt.json','prompt.md','TopModule.arch','TopModule.sv','TopModule.archi','artifact-completion.json','arch_advise.json','response.txt','evaluator_feedback.txt','feedback_index.md','stderr.txt','process-cleanup.jsonl','model-result.json'}
for lane,name in LANES.items():
 for rep in range(1,4):
  src=BASE/name/f'run{rep}';dst=OUT/'raw'/lane/f'r{rep}'
  for n in ['run.json','results.csv']:cp(src/n,dst/n)
  for p in sorted(src.glob('*/final.json')):
   cp(p,dst/p.parent.name/'final.json')
   f=json.loads(p.read_text())
   for a in f['attempts']:
    ad=p.parent/f"attempt_{a['attempt']:02d}";target=dst/p.parent.name/ad.name
    for x in ad.iterdir():
     if x.is_file() and (x.name in allow or re.fullmatch(r'feedback_\d+\.txt',x.name)):cp(x,target/x.name)
    for x in (ad/'gate').rglob('*'):
     if x.is_file() and x.suffix in ['.json','.txt','.log','.sv']:cp(x,target/'gate'/x.relative_to(ad/'gate'))
    for x in (ad/'artifact-turns').rglob('*'):
     if x.is_file() and x.suffix in ['.json','.txt','.arch','.sv','.md']:cp(x,target/'artifact-turns'/x.relative_to(ad/'artifact-turns'))
  if lane=='A':
   for x in (src/'learning-snapshots').rglob('*'):
    if x.is_file():cp(x,OUT/'learning'/f'r{rep}'/x.relative_to(src/'learning-snapshots'))
d=analyze(OUT)
for name,rows in d.items():write_csv(OUT/'tables'/f'{name}.csv',rows)
text=report(d);(OUT/'10-results.md').write_text(text)
# The requested run-directory report links to the portable reviewer evidence.
import os
prefix=os.path.relpath(OUT,BASE)+'/'
(BASE/'10-results.md').write_text(re.sub(r'\]\(([^)]+)\)',lambda m:']('+prefix+m.group(1)+')',text))
(OUT/'20-harness-and-provenance.md').write_text('''# VerilogEval protocol addendum and disclosures

This addendum supersedes historical preparation/approval-pending wording in provenance/ADAPTER_REVIEW.md and CONCURRENT_AC.md. All three lanes were explicitly approved, launched, and completed. Original evidence documents and run.json files are preserved byte-for-byte, including stale coordinator concurrency wording; actual concurrent launch is recorded in provenance/concurrent-launch.json and batch/run logs.

## Frozen stack and approved integration

The 112 v51 inputs were checked byte-for-byte before launch and packaging. The package includes 111; the platform-specific compiler binary is omitted, with its required SHA-256 retained in provenance/input-verification.json. Compiler commit: 165841f187ae6c26349ee59b23b4b63bc8ecf60d. Binary SHA-256: d081282bb149a2db15dfc532331f3437d00616114a8c79c1b774bacb4550cedd. Historical v0.72.2 path labels do not denote an unmodified release. Codex CLI 0.142.5; gpt-5-mini-2025-08-07 high; native Icarus 12.0. Frozen v51 source, backend, prompts, skill/docs and SV transformations are unchanged.

The authorized adapter imports frozen generation/repair functions but substitutes VerilogEval dataset, native gate, bookkeeping, saved-feedback loading and private-store routing. See analysis/adapter.py and provenance/ADAPTER_REVIEW.md. Frozen preambles still contain CVDP/cocotb labels; this known wording mismatch was deliberately retained. Tool schemas are part of A's treatment, so A−C is not a pure retrieval ablation.

Upstream commit c498220d0a52248f8e3fdffe279075215bde2da6. All 470 dataset/evaluator pins and bytes are included in benchmark/ and provenance/verilogeval-pins.json. Archived test/reference files were unchanged. This is one deterministic native-SV gate per candidate, no randomized seed set. Legacy CSV multiseed column names contain a single deterministic verdict.

## Initialization and assertions

The user approved omitting the CVDP cocotb top-input zero shim for all lanes: the native-SV harness owns concurrent stimulus and deliberate X values. The rejected experimental VPI initializer changed 14 reference-control outcomes (10 false failures and 4 unsupported driver mappings). Production does not load it. Native reference controls match the baseline in all 156 cases: 155 pass and Prob099 fails compilation. See provenance/preflight/native-reference-controls.json and reference-controls.json. No harness was patched or excluded. Native vvp uses -none to suppress waveforms.

The unchanged v51 SV pipeline applies strip_translate_off_regions, strip_unsupported_if_qualifiers, adapt_packed_array_reads, and apply_sv_compatibility_shims. Every executed transformation has before/after hashes and a fired flag in raw/.../gate/transforms.json and tables/transforms.csv. A compiler failure before SV generation has no transformation record. Auto-emitted assertions in stripped translate_off regions are not checked by this experiment; this is not an assertion-enabled ARCH evaluation.

## Store, budget and concurrency

A's private store starts empty per repetition and accumulates only within it. Actual supported routing uses ARCH_LEARN_HOME, not the requested unsupported ARCH_LEARN_DIR. Start/end snapshots are in learning/r1–r3; raw/A/r*/run.json pins them. B/C use ARCH_NO_LEARN=1; C has no MCP. Global ~/.arch/learn fingerprint remained unchanged.

Initial evaluated candidate plus at most four repairs, with up to two local artifact-completion turns per evaluated attempt, identical across lanes. Repair index 0 is initial, 1–4 are repairs. Artifact turns are separately counted and their usage/time included. Prob066's historical seventh repair remains out of budget; do not reinterpret one-based evaluated attempt 5 as a fifth repair. Prob099 is the archived interface inconsistency. All 156 problems remain in every denominator.

B began first; after separate explicit approval A and C ran concurrently with B. One worker per lane, repetitions sequential within each lane, disjoint workers/sandboxes/stores. No duplicate launch, coordinator restart, manual candidate replacement, or mid-run prompt/compiler change was made. C r3 Prob137 attempt4 had a long response wait but completed before the existing timeout. All batches exited normally. Run metadata time stamps and logs provide calendar boundaries.

## Evidence and limits

Package includes nine original results.csv/run.json files, all 1,404 final.json records and 2,112 attempt.json records, saved candidates, rendered per-attempt prompts, artifact-completion records, model usage records, evaluator logs/feedback/transforms, advice responses and learning snapshots. Tables are derived from these originals. Expensive raw streaming app-server logs, worker sandboxes, API credentials and compiler binary are excluded. Full streaming logs remain at the original local run directory. Absolute paths inside historical records are provenance only; verify_package.py resolves portable package paths instead.

Historical GPT-5.5 results are absent from the old /private/tmp/task5-codex-gpt55-verilogeval worktree and were not found in repository result files or Downloads. tables/comparison.csv marks the archive column unavailable for all 156 problems. Older existing ARCH/SV archives are not relabeled GPT-5.5. This prevents completing that historical comparison, but not independently verifying the nine new runs.

The original archive checksums had one preexisting stale .gitignore entry, recorded in provenance/preflight/archive-audit.json; other archived input checks passed. The report is descriptive: no formal significance or causal learn-store benefit is claimed, and a fixed first-half/last-half comparison is confounded by problem difficulty.
''')
(OUT/'README.md').write_text('''# TASK7A VerilogEval v51 reviewer package

Start with [10-results.md](10-results.md), then [20-harness-and-provenance.md](20-harness-and-provenance.md). This package contains the completed GPT-5-mini high A/B/C experiment. The requested old GPT-5.5 comparison is unavailable; it is not replaced with another model's archive. Historical older-archive reports are included only to document the Prob066/Prob099 classification, not as GPT-5.5 outcomes.

Verify offline with Python 3, no dependencies or API calls:

```
python3 verify_package.py
```

The verifier checks all package hashes, frozen source/dataset pins, nine CSVs against final records, candidate and prompt hashes, per-attempt usage, repair budgets, learning snapshots, every derived table and the report. raw/A, raw/B and raw/C each contain r1/r2/r3. Original full stream logs remain outside the package. No API credential files are included.

SHA256SUMS.json excludes only itself. A separate zip.sha256 authenticates the downloaded archive. Package analysis/build scripts are in analysis/. Rebuilding from the original worktree is separate from portable verification.
''')
(OUT/'REVIEWER_HANDOFF.md').write_text('''# Reviewer handoff

The nine new runs are complete: A first/final/repairs 375/425/241, B 376/430/241, C 383/432/226, each over 468 cases. C slightly exceeds B; A does not show an aggregate advantage. A−C combines MCP and retrieval effects and is not a pure learn-store experiment.

Review 10-results.md and 20-harness-and-provenance.md. The report includes token/time tables, order split, never-pass sets, per-problem results, artifact completion, store exposure and approved integration changes. The historical GPT-5.5 comparison remains unavailable because its original results were not found. Do not present the included older archive as GPT-5.5.

Run python3 verify_package.py. No model calls, compiler, credentials, network, or external Python libraries are needed for verification. All headline values and derived tables are recomputed from preserved raw records. The compiler binary is not distributed; its exact hash/commit are disclosed. The raw stream logs remain in the source worktree, while the evidence needed for the reported aggregates is included here.
''')
meta={'source_worktree':str(ROOT),'source_base':str(BASE),'git_head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'cases':len(d['cases']),'attempts':len(d['attempts']),'archived_gpt55_comparison':'unavailable','excluded':['compiler binary','credentials','raw streaming logs','worker sandboxes']}
(OUT/'provenance/package.json').write_text(json.dumps(meta,indent=2)+'\n')
manifest={str(p.relative_to(OUT)):digest(p) for p in sorted(OUT.rglob('*')) if p.is_file()}
(OUT/'SHA256SUMS.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(OUT);print(len(manifest),'files',len(d['attempts']),'attempts')
