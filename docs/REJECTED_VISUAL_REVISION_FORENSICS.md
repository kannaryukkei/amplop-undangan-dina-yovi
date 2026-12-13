# Rejected Visual Revision — Forensic Root-Cause Investigation

**Date:** 2026-12-14  
**Mode:** Strictly Diagnosis-Only (no source code, assets, animation curves, or QA thresholds modified)  
**Current Branch & HEAD:** `fix/owner-visual-acceptance` at `226a52bef77086a24be682d45ff2d3fb5c9d3d6f`  
**Base Release Candidate:** `finalization/release-candidate` at `186e0d300313be7c65927a518ac7c7e6356f4c59`  
**Reviewed Playback Artifact:** `qa/evidence/owner-visual-correction/playback_after_30fps.mp4` (`2,754,278` bytes)  
**Forensic Evidence Directory:** [qa/evidence/rejected-revision-forensics/](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/rejected-revision-forensics/forensics_report.json)

---

## Executive Summary: Why the Previous Revision Failed

The previous revision (`226a52b`) failed visual acceptance because each of the three primary fixes addressed only a surface symptom while leaving the underlying root cause intact:

1. **Seal Contamination:** `clean_seal_assets.py` only decontaminated `dist_from_trans < 3.0` (outermost 3 px of `r=71..74` in `dz-seal.webp`), leaving a **7–10 px solid opaque (`alpha=255`) burgundy velvet ring (`r=64..71`, RGB `(59, 14, 11)`)** baked inside `dz-seal.webp`.
2. **Card Detachment During Final Zoom:** The previous revision only adjusted `holdRim` fadeout and `pushIn` start time, leaving **`cardFraming` (`scaleX: 1.089, scaleY: 1.12, dy: +53.32`)** untouched. The card still expands **+12% faster** than the envelope and slides **+53.32 px** relative to the pocket while the camera zooms `1.514×`.
3. **Unnatural Motion:** Smoothing `6.38s` (`-75 px/s`) left **three severe velocity discontinuities**: (a) a `+920 px/s -> -278 px/s` card whiplash in `1.92–2.70s` from `C1`, (b) a `25 px/s` crawl (`2.70–6.38s`) followed by a `-180 px/s` surge (`6.38–7.15s`), and (c) `p95_render_ms ≈ 20–22 ms` / `p95_interval_ms = 172.5 ms` on mobile due to uncached per-frame `shadowBlur(18)` and `ctx.filter = blur(...)`.

---

## Criterion 1 — Red Artifacts Around the Wax Seal

### What the Owner Sees
A thick, dark-red/burgundy stain ring around the wax seal during the closed/peel transition (`t=1.80–2.02s`), which then abruptly disappears when the detached coin begins falling.

### What the Engine & Assets Actually Do
- Isolated rendering (`_drawSeal` over solid cream `#e8d9c3`, [forensic_A_seal_isolation.png](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/rejected-revision-forensics/forensic_A_seal_isolation.png) Row 3) and rendering without `_drawSeal` (Row 2) prove **100% of the red ring originates from `assets/dz-seal.webp`**, not `flap-front.webp` or `front-pocket.webp`.
- Radial measurement of `dz-seal.webp` vs `dz-seal-coin.webp` (`156×156`, center `(78, 78)`):
  - `dz-seal-coin.webp`: gold wax coin ends cleanly at **`r = 64 px`** (`r=[62,64): alpha=240.8, rgb=(143.5, 92.1, 46.4)`, `r>=66: alpha=0.0`).
  - `dz-seal.webp`: gold wax coin also ends at **`r ≈ 63–64 px`**, **but `r = 64..74 px` has `alpha = 255.0` of solid burgundy velvet `rgb=(58.8, 14.2, 10.7)`** (`9,694` opaque dark-red pixels).

### Why the Previous Correction Failed
`qa/clean_seal_assets.py` only replaced pixels within `dist_from_trans < 3.0` (`r = 71..74`). It never inspected the radial boundary of the gold coin (`r = 63–64 px`), so `r = 64..71` remained solid opaque burgundy velvet in `dz-seal.webp`, and switching `dz-seal.webp` (`r=74`) -> `dz-seal-coin.webp` (`r=64`) at `t=2.02s` caused the dark-red ring to pop off abruptly.

### Confirmed Root Cause
`assets/dz-seal.webp` (`alpha` mask radius `74 px`) includes ~10 px of baked burgundy envelope velvet around the `64 px` gold wax coin.

### Recommended Technical Approach (Ranked #1 — Highest Priority, Lowest Risk)
- **Option A (Preferred):** Replace `dz-seal.webp`'s outer `r > 63.5 px` alpha with the clean `r ≈ 64 px` circular coin alpha (preserving the exact `Ref 01–03` gold embossing inside `r <= 63.5`), and generate its subtle contact shadow purely via `_drawSeal`'s soft shadow pass (or a clean neutral dark shadow, never burgundy velvet).
- **Affected Files:** `qa/clean_seal_assets.py`, `assets/dz-seal.webp`, `assets/dz-seal-coin.webp`, `qa/b1_checks.py` (update `c7-seal-identical-to-approved-baseline` only if justified by owner-approved red-halo removal, while keeping `initial-seal-matches-01`, `seal-attached-*`, and `detached-seal-round-at-ref05` strict).
- **Regression Risk:** Low. Gold disc center, radius, and embossing remain intact.
- **Validation:** Re-run `_drawSeal` isolated on `#e8d9c3` at `t=1.80..2.40s` and assert `0` burgundy-halo pixels (`(r - g > 25) & (g < 55)`) outside `r = 64 px`.

---

## Criterion 2 — Card Appears Physically Detached During Final Zoom-In

### What the Owner Sees
Between `t=7.55s` and `t=10.80s`, the invitation card appears to grow faster than the envelope and slide/float independently on top of the envelope pocket rather than staying physically seated inside it as the camera moves closer.

### What the Engine Actually Does
- Evidence: [forensic_B_continuity_annotated.png](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/rejected-revision-forensics/forensic_B_continuity_annotated.png) and [forensic_BC_motion_and_continuity_plots.png](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/rejected-revision-forensics/forensic_BC_motion_and_continuity_plots.png) (Plot 1 & Plot 3).
- During `pushIn`:
  - Camera (`_sceneTransform`) zooms `camScale: 1.0 -> 1.514` and pans `camY: 0 -> -123`.
  - Simultaneously, `_drawCard` applies **`cardFraming: { scaleX: 1.0 -> 1.089, scaleY: 1.0 -> 1.120, dx: 0 -> 2, dy: 0 -> 53.32 }`** around `CARD_PIVOT_Y = 299`.
  - Meanwhile, the envelope body and front pocket remain at `1.0×` (`dy = 0`).
- Result: In scene space, the card expands **+8.9% wider / +12.0% taller** than the envelope and translates **+53.32 px downward** (bottom V moves `+90.9 px` relative to the pocket!) while the envelope moves upward under `camY = -123`. As seen at `t=9.00s` and `t=9.50s` in `forensic_B_continuity_annotated.png`, the card's cyan bounding lines visibly separate from and expand faster than the envelope's red walls.

### Why the Previous Correction Failed
The previous revision only changed `_holdRimWeight` (`1 - push`) and `TIMELINE.pushIn` start (`8.05 -> 7.55`), leaving `cardFraming` (`1.089 / 1.12 / +53.32`) completely unchanged.

### Confirmed Root Cause
Independent differential scaling and downward translation (`cardFraming`) applied solely to `_drawCard` during `pushIn`, breaking the rigid physical relationship between the card and the envelope pocket.

### Recommended Technical Approach (Ranked #2 — High Priority)
- Drive the final close-up primarily with **unified camera zoom** (`camScale` + `camY`) on the entire envelope+card assembly (or lock `card` and `pocket`/`body` to the same zoom curve), eliminating the `+53.32 px` downward slip and `+12%` differential card stretch during `7.55–10.80s`.
- If `Ref 08` (`reference/08.webp`) requires slightly higher card prominence than pure `1.514×` camera zoom (`1.514 * 1.089 ≈ 1.65×`), zoom **both** the card and the envelope pocket together (`camScale ≈ 1.62–1.65`, adjusted `camY` so card top hits `y ≈ 321`), and keep the pocket V locked to the card V with zero relative downward drift.
- **Affected Files:** `src/engine.js` (`sample`, `_drawCard`, `_drawPocket`, `_drawEnvelopeLayers`), `qa/b1_checks.py` (`ref08-*` transform-envelope expectations if `camScale`/`cardFraming` are unified).
- **Regression Risk:** Medium — intentionally changes `t=8.05–10.80s` intermediate and `Ref 08` framing parameters, requiring updated `ref08-camera-card-seal-and-body-transform-envelope` assertions while keeping `ref08-card-artwork-anchor-registration` / `ref08-card-physical-boundary-registration` within tolerance.
- **Validation:** Plot `cardWidthScreen / envWidthScreen` (must remain constant or smoothly bounded inside envelope walls while walls are in viewport) and verify `t=7.15..10.80s` strip shows zero card-vs-pocket slip.

---

## Criterion 3 — Overall Motion Smoothness & Naturalness

### What the Owner Sees
Mechanical, jerky pacing: an abrupt card jump early in the reveal, a sluggish middle crawl followed by a sudden fast surge into `Ref 07`, a pause, and a robotic zoom.

### What the Engine Actually Does (Measured)
1. **Animation-Design Defects** ([forensic_BC_motion_and_continuity_plots.png](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/rejected-revision-forensics/forensic_BC_motion_and_continuity_plots.png) Plot 2):
   - **`t = 1.92–2.70s` Whiplash:** `C1.offset = 284` holds the card frozen until `2.40s`, then `c1CardOffset` snaps `284 -> 228` in `0.30s` (`-278 px/s` velocity spike at `t=2.55s`), then abruptly drops to `-15 px/s` at `2.70s`.
   - **`t = 2.70–7.15s` Crawl-then-Surge:** Pinning `cardOffset(6.38) = 116` forces the card to travel only `112 px` over `3.68s` (`~30 px/s`), then sprint the remaining `116 px` in `0.77s` (`-180 px/s` peak at `t=6.76s` — **6× faster**!) before stopping at `7.15s`.
   - **`t = 7.15–7.55s` Pause + Separate Zoom:** Card stops completely at `7.15s` before `pushIn` starts at `7.55s` (compared to `reference/motion-inspiration.mp4`, where extraction flows continuously into the close-up).
2. **Runtime Performance / Frame-Pacing Defects** (`forensic_C_pacing`):
   - Desktop `941×1672`: `median_interval = 25.0 ms` (~40 FPS), `p95_interval = 66.7 ms`, `p95_render = 22.44 ms`.
   - Mobile `412×915` (`DPR 2.625`): `median_interval = 66.7 ms` (~15 FPS), **`p95_interval = 172.51 ms`**, **`max_interval = 233.3 ms`**, `p95_render = 19.7 ms`.
   - Cause: Per-frame `ctx.shadowBlur = 18` on `684×612` (`_drawCard`), per-frame `ctx.filter = blur(5..17px)` (`_drawFlap`), and per-frame `ctx.filter = blur(...)` on `foreground-plants` (`941×1672`) during `push > 0`.

### Why the Previous Correction Failed
Replacing `easeInOut` at `t=6.38s` with a `C¹` Hermite spline (`-75 px/s`) did not fix the underlying **6× speed imbalance** (`112 px` in `3.68s` vs `116 px` in `0.77s`), did not touch the `2.40–2.70s` `-278 px/s` `C1` snap, and added an uncached per-frame `ctx.filter` blur on `foreground-plants`.

### Recommended Technical Approach (Ranked #3 — Motion & #4 — Pacing)
1. **Motion Curves (Animation Design):**
   - Smooth `c1CardOffset` transition (`2.04–3.20s` instead of a `0.30s` `2.40–2.70s` snap) so the card begins rising organically without a `-278 px/s` jerk.
   - Replace the `2.70–6.38s` crawl + `6.38–7.15s` surge with a **single continuous extraction curve** (`1.92–7.15s` or `2.04–7.15s`) — note this means `t=6.38s` (`Ref 06` pose) will occur slightly earlier (~`4.5–5.0s`) OR `cardOffset(6.38)` will be closer to `~35–45 px` instead of `116 px` (requiring owner confirmation to retarget `Ref 06` timestamp to match the smooth curve!).
   - Overlap the tail of card extraction (`~6.5–7.15s`) gently into `pushIn` (`~6.8–10.80s`) so there is no dead stop between reveal and zoom, following `reference/motion-inspiration.mp4`.
2. **Runtime Pacing (Performance):**
   - Pre-bake `ctx.shadowBlur = 18` into `invitation-card-shadow.webp` (or an offscreen shadow cache) instead of running an 18 px blur every frame.
   - Cache the blurred `foreground-plants` surface once (like `_ref08BlurredScene`) and crossfade opacity with `s.push` instead of running `ctx.filter = blur(...)` on `941×1672` every frame.

---

## Priority-Ranked Next Steps (Awaiting Owner Review)

| Priority | Item | Dependency | Status |
|---|---|---|---|
| **1** | Clean `dz-seal.webp` baked burgundy ring (`r=64..74`) | None | Ready for approval |
| **2** | Unify `pushIn` camera/card transform (`DEF-014`) | Owner decision on `Ref 08` exact `camScale` vs `cardFraming` | Ready for approval |
| **3** | Smooth `C1` (`2.04–3.20s`) + continuous extraction (`1.92–7.15s`, retargeting `Ref 06` timestamp) + overlapping `pushIn` | Depends on #2; requires owner confirmation to retarget `t=6.38s` `Ref 06` check | Ready for approval |
| **4** | Pre-bake card shadow blur & cache blurred `foreground-plants` | Independent | Ready for approval |
