# TASK7A VerilogEval v51 reviewer package

Start with [10-results.md](10-results.md), then [20-harness-and-provenance.md](20-harness-and-provenance.md). This package contains the completed GPT-5-mini high A/B/C experiment. The requested old GPT-5.5 comparison is unavailable; it is not replaced with another model's archive. Historical older-archive reports are included only to document the Prob066/Prob099 classification, not as GPT-5.5 outcomes.

Verify offline with Python 3, no dependencies or API calls:

```
python3 verify_package.py
```

The verifier checks all package hashes, frozen source/dataset pins, nine CSVs against final records, candidate and prompt hashes, per-attempt usage, repair budgets, learning snapshots, every derived table and the report. raw/A, raw/B and raw/C each contain r1/r2/r3. Original full stream logs remain outside the package. No API credential files are included.

SHA256SUMS.json excludes only itself. A separate zip.sha256 authenticates the downloaded archive. Package analysis/build scripts are in analysis/. Rebuilding from the original worktree is separate from portable verification.
