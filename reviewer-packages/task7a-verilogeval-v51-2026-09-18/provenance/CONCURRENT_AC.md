# Concurrent A/C launch preparation

Status: prepared; separate A and C first-run approvals are pending. No A/C model calls have started.

The running B adapter, its batch launcher, all frozen v51 files, and all archived
harnesses remain unchanged. B continues its approved three serial repetitions.
The new A/C entry point imports the same validated adapter and calls its unchanged
run function under a lane-specific lock. It bypasses only the adapter CLI's global
lock, which would otherwise prevent the concurrency explicitly allowed by TASK7A.
Duplicate A workers or duplicate C workers are refused. A and C can run alongside B.

Each lane has three serial repetitions, one worker per lane, 156 problems per
repetition. A and C together add 936 problem runs. The model, high effort, repair
budget, artifact followups, native-SV initialization, and evaluation rules are
unchanged. The total is a multi-hour paid API run. A starts every repetition with
an empty private store and snapshots it at the end; C has learning disabled and no
MCP. All worker, candidate, output, and A-store paths are disjoint.

`preflight/concurrency-tests.log` records tests for explicit approval, allowing
C while A's lock is held, rejecting duplicate A, and disjoint worker/store paths.
`verify_preparation.py` rechecked the unchanged adapter hash and all frozen and
VerilogEval input pins. The native gate has already matched the archived baseline
on all 156 reference controls. No additional model or evaluator policy was added.

After approval, launch A first, then C in separate detached processes:

```
python3 tools/task7a/batch_lane_ac.py --lane arch-full --approved-lane arch-full
python3 tools/task7a/batch_lane_ac.py --lane arch-noretrieval --approved-lane arch-noretrieval
```

These launchers record their start times and concurrency in lane-A/C-batch-status.json.
They stop on errors without automatic retries. Actual overlap is determined from
those timestamps and each repetition's run.json; B's original metadata reflects
its original serial-only launch decision and is not rewritten retroactively.
Extend the existing 20-minute heartbeat to all three lanes after A/C launch.
