# Toolchain notes

| Date | Purpose | ARCH | Asset | SHA-256 |
|---|---|---|---|---|
| 2026-07 (archived run) | generation + evaluation | 0.70.5 (`/Users/shuqingzhao/github/arch-release-tools/v0.70.5/bin/arch`, see `REPRODUCE.md`) | — | — |
| 2026-09-05 | re-verification (`tools/reverify.py`, no LLM) | 0.72.0 from https://github.com/arch-hdl-lang/arch-com/releases/tag/v0.72.0 | `arch-aarch64-apple-darwin.tar.xz` (2,462,548 bytes) | `a6163bacfbd892c1cb7751382bf5cd186f9f22ff380a72fc33dcb83896de1586` |
| 2026-09-05 | re-verification on the paper's pin (`reverify/v0.72.2/`): identical results and byte-identical regenerated SV to the 0.72.0 rerun (no candidate uses `thread`) | 0.72.2 from https://github.com/arch-hdl-lang/arch-com/releases/tag/v0.72.2 | `arch-aarch64-apple-darwin.tar.xz` (2,462,740 bytes) | `e4eb0952f5adc8af9eb22983251219aef2b6b5e2da75da9264a398e78bcd9b5c` |

Re-verification results: `reverify/v0.72.2/` (paper pin) and `reverify/v0.72.0/` (`results.csv` = final candidate per problem under the max-4 repair budget, `all_candidates.csv` = every archived candidate, `SUMMARY.md`, `sv_diffs/`, `logs/`). Regenerated `.sv`/`.ivvp` files under `reverify/*/runs/` are not committed (reproducible from the script).
