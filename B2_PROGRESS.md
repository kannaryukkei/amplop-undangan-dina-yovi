# B2 — Card & Envelope Geometry: progress log

Repository: `kannaryukkei/amplop-undangan-dina-yovi` (experiment lab).
Branch: `b2/card-envelope-geometry`.
Production repository `kannaryukkei/undangan-dina-yovi`: not accessed, not modified.

## B2-CP0 — Safe branch setup (2026-12-12)

| Item | Verified value |
|---|---|
| **Starting SHA (B1 HEAD)** | `d50b28c31a523c0405f80e8ed0b8f5871aeb8aad` |
| B1 branch | `b1/scene-static-reconstruction` (read via `git ls-remote`) |
| `main` | `adc7039d3d6f19e739a72e45c438b408f4f5b7fc` (merge-base of `main` and B1) |
| Other remote refs | `checkpoint/b1-pre-initial-paper-snippet-20261212` = `ae197968`, `r5/milestone-a-baseline-audit` = `eafd04e6` |
| `b2/card-envelope-geometry` before this task | did not exist on the remote |
| Working tree | fresh clone, `git status --short` empty |
| B1 CI | run `48965364051`: success (checked with `gh run view`), source `86829e9d9d8de5ed516d871ddb60e0189abeab91` |
| B1 QA evidence | `qa/b1-results.json`: `all_pass=true`, 89 tests, 89 `result=PASS`; artifacts in `qa/evidence/b1-runs/48965364051-1/` |
| `d50b28c` vs `86829e9` | bot commit of assets + evidence only; no change under `src/`; `src/engine.js` blob `e00447af62917d26240904a1753a69fce1d756d4` |

Notes
- All B1 workflows are scoped to `b1/scene-static-reconstruction` (or `main`), so pushes to B2 start no CI. B2 needs its own
  workflow before CP4.
- The Claude Project doc `document (1).md` (Phase 1 seal motion, HEAD `4bc6905`) is older than this state and was not followed.

B2-CP0 changes: this file only.
