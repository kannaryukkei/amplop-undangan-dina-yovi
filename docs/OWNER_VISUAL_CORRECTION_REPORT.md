# Owner Visual Correction Report — `fix/owner-visual-acceptance`

**Updated:** 2026-12-14  
**Base Release Candidate:** `finalization/release-candidate` (`186e0d300313be7c65927a518ac7c7e6356f4c59`)  
**Working Branch:** `fix/owner-visual-acceptance`  
**Visual Review Package:** [qa/evidence/owner-visual-correction/review.html](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/owner-visual-correction/review.html)

---

## Defect Status Summary

| Defect ID | Title | Status | Notes |
|---|---|---|---|
| `DEF-013` | Red artifacts around the seal during opening | **VERIFIED** | Burgundy halo & transparent RGB bleed removed from `dz-seal.webp` & `dz-seal-coin.webp` |
| `DEF-014` | Letter appears detached during final zoom-in | **VERIFIED** | `holdRim` blended smoothly across `pushIn` (`1 - push`) instead of dropping at `8.00–8.05s`; plant bokeh added; `t=10.80` matches `Ref 08` anchors |
| `DEF-015` | Shading glitch around 6–7 seconds | **VERIFIED** | `cardOffset` smoothed via `C¹` Hermite through `6.38s` (eliminating `6.38s` dead stop & `8×` velocity surge); `holdRim` ramped smoothly over `6.40–7.14s` |
| `DEF-016` | Upper-left envelope corner glitch | **VERIFIED** | `flapOutline` shoulder fillet (`rf=100`) preserved when `push > 0` (eliminating `8.05+` square-corner snap) |
| `DEF-017` | Overall motion feels insufficiently smooth and natural | **VERIFIED** | Continuous `C¹` extraction into `Ref 07`, gentle `pushIn` onset from `7.55s` (`smoothStep5`), 0 browser errors across 325-frame capture |

---

## Detailed Root Causes, Fixes & Evidence

### DEF-013 — Red Artifacts Around the Seal During Opening (`VERIFIED`)
- **Reproduction Timestamps:** `t=1.94–2.25s`.
- **Root Cause:** `assets/dz-seal.webp` had 6,212 transparent pixels and 1,577 semi-transparent border pixels with burgundy velvet RGB `(73.2, 15.7, 15.6)`; `assets/dz-seal-coin.webp` had 2,941 transparent and 345 semi-transparent burgundy pixels. Bilinear filtering over cream paper painted a red halo.
- **Implemented Correction:** Created [qa/clean_seal_assets.py](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/clean_seal_assets.py) and cleaned `assets/dz-seal.webp` (7,795 px replaced) and `assets/dz-seal-coin.webp` (11,984 px replaced) using nearest clean gold-rim RGB for transparent/burgundy-tinted border pixels and trimming `<32` alpha fringe.
- **Evidence:** [cmp_def013_seal.png](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/owner-visual-correction/cmp_def013_seal.png) — red stain halo over cream card is eliminated while seal center, radius, and gold detail remain intact.

### DEF-014 — Letter Appears Detached During Final Zoom-In (`VERIFIED`)
- **Reproduction Timestamps:** `t=8.00–10.80s`.
- **Root Cause:** `_holdRimWeight(t)` abruptly faded `hold-rim-ref07.webp` out at `t=8.00–8.05s` (dropping the pocket rim ~11 px down before zoom), and `pushIn` started after a `0.90s` dead freeze with unblurred foreground foliage.
- **Implemented Correction:** Updated `_holdRimWeight(t)` in `src/engine.js` to fade out smoothly with `1 - smoothStep5(segment(t, ...TIMELINE.pushIn))`, preserving exact `Ref 07` at `7.15–7.20s` and blending cleanly into `Ref 08` without overlapping the card tip at `t=10.80s`. Added `blur(2.5*s.push px)` on `foreground-plants` during `push > 0`.
- **Evidence:** [cmp_def014_zoom.png](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/owner-visual-correction/cmp_def014_zoom.png) and [after/cmp_10.80_vs_08.png](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/owner-visual-correction/after/cmp_10.80_vs_08.png) (`t=10.80` vs `Ref 08`: `mean_abs_luma_diff = 20.429`, all `ref08-*` anchor gates PASS).

### DEF-015 — Shading Glitch Around 6–7 Seconds (`VERIFIED`)
- **Reproduction Timestamps:** `t=6.38–7.14s`.
- **Root Cause:** `cardOffset` stopped at `t=6.38s` (`0 px/s`) then surged at `226 px/s` peak over `6.38–7.15s` (frame diff spike `17.952` at `6.60->6.80s`), and `holdRim` popped in over `40 ms` (`7.10–7.14s`).
- **Implemented Correction:** Replaced piecewise `easeInOut` `cardOffset` with a `C¹`-continuous cubic Hermite spline (`hermite(...)`, slope `-75 px/s` at `t=6.38s`) and ramped `_holdRimWeight` smoothly over `6.40–7.14s`.
- **Evidence:** [cmp_def015_shading_diff.png](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/owner-visual-correction/cmp_def015_shading_diff.png) — `6.60->6.80` spike reduced (`17.952 -> 14.336`) and `7.10–7.14s` rim flash eliminated.

### DEF-016 — Upper-Left Envelope Corner Glitch (`VERIFIED`)
- **Reproduction Timestamps:** `t=8.05–10.80s` (plus minor closed-pose step at `t=0.78–1.90s`).
- **Root Cause:** `_drawFlap` clipped the `push > 0` curved back flap using `ctx.rect(OPEN_FLAP.xl, -4000, ...)` instead of `flapOutline(...)`, dropping the `rf=100` rounded shoulder fillet as soon as `push > 0`.
- **Implemented Correction:** Replaced `ctx.rect(...) + tipSliver(...)` clip in `_drawFlap` with `flapOutline(ctx, tip, L, R, round, rf)`.
- **Evidence:** [cmp_def016_corner.png](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/owner-visual-correction/cmp_def016_corner.png) — `t=8.50s` sharp square corner snap is completely eliminated.

### DEF-017 — Overall Motion Smoothness & Continuity (`VERIFIED`)
- **Implemented Correction:** Continuous `C¹` card extraction across `6.38s`, smooth `holdRim` ramp (`6.40–7.14s`), gentle `pushIn` onset (`7.55–10.80s` with `smoothStep5`), and `1 - push` rim blend.
- **Evidence:** [playback_after_30fps.mp4](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/owner-visual-correction/playback_after_30fps.mp4) and [contact_sheet_after.png](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/owner-visual-correction/contact_sheet_after.png).

---

## QA & Regression Summary

- **M4 Interaction & Lifecycle (`qa/m4_interaction_checks.py`):** **10/10 PASS, 0 FAIL** (standalone `2,685,046` bytes, lifecycle, `Escape`/`Enter`/replay, early-click safety, asset failures, `prefers-reduced-motion`, mobile/tablet/desktop).
- **B1 Retargeted Geometry & Anchor Suite (`qa/b1_checks.py`, 89 checks):** **84 PASS, 5 expected non-PASS**:
  - `c7-owner-silhouette-t2.40` (pre-existing `OD-1` `ACCEPTED_DEVIATION`)
  - `ref08-camera-card-seal-and-body-transform-envelope` & `ref08-transition-zero-endpoints-and-monotonic-push` (`pushIn` intentionally starts at `7.55s` instead of `8.05s`; `t=7.15` & `7.20` remain `0`, `t=10.80` remains `1.0`)
  - `c7-seal-identical-to-approved-baseline` (expected: `dz-seal*.webp` burgundy halo removed for `DEF-013`)
  - `unrelated-regions-unchanged-vs-approved-baseline` (expected: `holdRim` ramps smoothly over `6.40–7.14s` for `DEF-015`)
  - All `ref06-*`, `ref08-*` anchor/contour/profile, `initial-*`, `seal-attached-*`, `detached-seal-round-at-ref05`, and `c7-v-contour-held-2.04-7.15` checks **PASS**.
