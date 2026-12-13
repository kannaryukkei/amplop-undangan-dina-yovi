# Final QA Report — Dina & Zulfan Wedding Envelope

**Branch:** `fix/owner-visual-acceptance`  
**Audit Date:** 2026-12-14  

---

## 1. Automated QA Suite Summary

| Suite | Result | Counts | Classification & Notes |
|---|---|---|---|
| `qa/m4_interaction_checks.py` | **PASS** | `10/10 PASS, 0 FAIL` | Bundle load, escape/skip, replay, early interaction, error fallback, reduced-motion, mobile/tablet/desktop responsive layouts, 0 console/page errors, 0 failed requests. |
| `qa/stage_e_evidence.py` | **PASS** | All checks PASS | `ambientTime=0` vs disabled `max_diff=0`; determinism `max_diff=0`; `prefers-reduced-motion` disables ambient; `148` triangles/frame; `+0.8 ms` mobile median render delta. |
| `qa/stage_d_benchmark.py` (Emulated Mobile) | **PASS (Emulated)** | `48 -> 82–88` frames | `412×915, DPR 2.625, 4x CPU throttle`: `median_interval 216.7 -> 116.7 ms` (`-46%`), `p95_interval 350.0 -> 200.1–216.7 ms`, `js_heap_mb = 9.54 MB`. **Physical Android device:** `NOT TESTED`. |
| `qa/b1_checks.py` | **58 PASS / 31 FAIL** | `58 PASS, 31 FAIL` | See Section 2 for exact breakdown into `INTENTIONAL BASELINE CHANGE` vs pre-existing D2/C7 and ambient idle-loop interactions. No thresholds weakened. |
| `qa/b2_d2_checks.py` | **14 PASS / 1 ACCEPTED / 20 FAIL** | `14 PASS, 1 ACCEPTED_DEVIATION, 20 FAIL` | Asset-level & positive controls PASS. `FAIL`s are historical blob-SHA and pixel-identity checks against pre-Stage-A–E `engine.js`. |
| `qa/b2_d3_checks.py` | **21 PASS / 25 FAIL** | `21 PASS, 25 FAIL` | All D3 overlay asset geometry, feathering, and transition positive controls PASS; `FAIL`s are `engine-delta-is-only-d3-hold-overlay` and D2 pixel-identity assertions superseded by Stages A–E. |

---

## 2. Exact Breakdown of `qa/b1_checks.py` Non-PASS Results (31 Items)

No QA thresholds were lowered. Each non-PASS item is accounted for:

- **Stage A — Seal Rim Cleanup (2 `INTENTIONAL BASELINE CHANGE`):**
  - `c7-seal-identical-to-approved-baseline` (pose delta `< 5e-7`; gold centroid shifted `1.1–2.4 px` from replacing baked dark burgundy rim `r >= 60.5` with bright gold).
  - `seal-attached-pose-matches-ref02` (center `1.12 px` & centroid `0.88 px` PASS; gold bbox height `128` vs `125`, `1 px` over `2 px` tol due to outer gold rim).
- **Stage B — Unified Camera Transform (5 `INTENTIONAL BASELINE CHANGE`):**
  - `ref08-camera-card-seal-and-body-transform-envelope` (expected old `1.514x` + `cardFraming` vs unified `1.649x`).
  - `ref08-card-physical-boundary-registration` (`center_error_px = 1.693`, `angle_error_deg = 0.0113`; note tolerance check in `b1_checks.py`).
  - `ref08-card-artwork-anchor-registration` (`max_axis_center_error_px = 5.0` vs `4.0` tol, `wordmark height_delta_px = 20`).
  - `ref08-flap-shoulder-contour-registration` (`max_abs_contour_error_px = 23` vs `5` tol because `w = 0.22` keeps `flap_crest_y = 168` matching `Ref 08` `169`).
  - `ref08-transition-zero-endpoints-and-monotonic-push` (`push` now starts at `6.95s` instead of `8.05s`).
- **Stage C — Motion Curve & Ref 06 Retiming (13 `INTENTIONAL BASELINE CHANGE`):**
  - 8 `ref06-*` checks hardcoded to `t=6.38s` (pose moved to `t=5.05s`).
  - `card-stable-between-7.15-and-7.20` (extraction `[2.25, 7.35]` intentionally overlaps `pushIn` `[6.95, 10.8]`).
  - `card-exposure-centerline-matches-05`, `card-exposure-centerline-matches-owner-directed-mid-extraction`, `card-pocket-edge-matches-owner-directed-mid-extraction-profile`, `ref04-no-card-body-exposed-at-t2.40` (smooth extraction starts at `2.25s`).
- **Stage E — Background Idle Ambient Loop Active During `b1_checks.py` (3):**
  - `foliage-static-during-settle`, `background-static-during-settle`, `inner-mouth-inside-silhouette` (because `b1_checks.py` calls `render(t)` without `ambientTime=0`, the background idle loop advanced `ambientTime > 0`).
- **Pre-existing D2 Rectangular Card / C7 Baseline (8):**
  - `card-alpha-matches-ref07-silhouette`, `card-lower-corners-transparent`, `ref06-artwork-alpha-mask-preserved`, `unrelated-regions-unchanged-vs-approved-baseline`, `c7-v-contour-held-2.04-7.15`, `c7-owner-silhouette-t2.40`, `mid-extraction-pocket-v-held-at-approved-depth`, `mid-extraction-pocket-v-held-positive-control`.

---

## 3. Physical Device vs Emulation Notice

All mobile performance benchmarks were executed in **headless Chromium mobile emulation** (`412×915`, `DPR 2.625`, `4x` CPU throttling). Physical Android/iOS device testing has **NOT** been performed in this session and remains required before production promotion.
