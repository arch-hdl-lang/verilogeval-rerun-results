#!/usr/bin/env python3
"""A/C entry point using lane-specific locks; frozen adapter remains unchanged."""
import argparse
import fcntl
import adapter as a

LANES = ('arch-full', 'arch-noretrieval')

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--lane', required=True, choices=LANES)
    ap.add_argument('--run', required=True, type=int, choices=(1,2,3))
    ap.add_argument('--approved-lane', choices=LANES)
    ap.add_argument('--resume', action='store_true')
    args = ap.parse_args(argv)
    if args.approved_lane != args.lane:
        raise SystemExit('Explicit approval of this lane is required before launch.')
    args.dry_run = False
    args.problems = None
    # B retains its original experiment-wide lock. A and C use disjoint
    # output/worker/store paths and one mutually exclusive lock per lane.
    with (a.BASE/f'.{args.lane}-coordinator.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        a.run(args)
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
