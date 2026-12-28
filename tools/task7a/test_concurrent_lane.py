"""Readiness tests only; model entry is mocked and no real run paths are created."""
import fcntl
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import concurrent_lane as c

class ConcurrencyTests(unittest.TestCase):
    def test_approval_required(self):
        with patch.object(c.a,'run') as run:
            with self.assertRaises(SystemExit):c.main(['--lane','arch-full','--run','1'])
            run.assert_not_called()
    def test_separate_locks_and_same_lane_exclusion(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(c.a,'BASE',Path(tmp)),patch.object(c.a,'run') as run:
            with (Path(tmp)/'.arch-full-coordinator.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                c.main(['--lane','arch-noretrieval','--run','1','--approved-lane','arch-noretrieval'])
                self.assertEqual(run.call_count,1)
                with self.assertRaises(BlockingIOError):
                    c.main(['--lane','arch-full','--run','1','--approved-lane','arch-full'])
                self.assertEqual(run.call_count,1)
            c.main(['--lane','arch-full','--run','1','--approved-lane','arch-full'])
            self.assertEqual(run.call_count,2)
    def test_all_worker_and_store_paths_disjoint(self):
        c.a.configure()
        dirs=[c.a.d.SANDBOX_ROOT/lane/f'run{n}'/'Prob001_zero' for lane in c.a.d.LANES for n in (1,2,3)]
        self.assertEqual(len(set(dirs)),9)
        homes=[c.a.d.learning_home(c.a.BASE/'arch-full'/f'run{n}') for n in (1,2,3)]
        self.assertEqual(len(set(homes)),3)
        for p in homes:self.assertFalse(p.exists(),str(p))

if __name__=='__main__':unittest.main(verbosity=2)
