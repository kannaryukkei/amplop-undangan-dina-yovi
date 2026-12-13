# Finalization Defect Register (M2)

**Created:** 2026-12-14  
**Branch:** `finalization/release-candidate`  
**Visual Evidence Source:** [qa/evidence/finalization-m1/review.html](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/finalization-m1/review.html) and [metrics.json](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/finalization-m1/metrics.json)

---

## Summary by Severity

| Severity | Count | Defect IDs |
|---|---:|---|
| **P0 — Critical** | 1 | `DEF-001` |
| **P1 — Important** | 8 | `DEF-002`, `DEF-003`, `DEF-004`, `DEF-005`, `DEF-006`, `DEF-008` *(Owner Decision)*, `DEF-009`, `DEF-010` |
| **P2 — Polish** | 3 | `DEF-007`, `DEF-011`, `DEF-012` |

---

## Detailed Register

### DEF-001 — Missing build-time runtime assets on fresh checkout & stale `build_standalone.py`
- **Severity:** **P0 — Critical**
- **Description:** `src/engine.js` unconditionally loads `assets/invitation-card-shadow.webp` and `assets/hold-rim-ref07.webp` in its `deferred` preload group. Neither file is committed to `assets/`, so opening `index.html` without first running `qa/build_d2_rectangular_card.py` and `qa/build_d3_hold_rim.py` transitions the engine to `error` (`Aset undangan gagal dimuat`). Additionally, `build_standalone.py` omits both assets from its embedded `assetMap`.
- **Evidence:** `git status` on initial checkout showed only 11 `.webp` files in `assets/`; `src/engine.js` line 103 requires `cardShadow` and `holdRim`; `build_standalone.py` lines 7–19 omit both.
- **Root Cause:** D2 and D3 workflows generated those two WebPs dynamically in CI without committing them or updating `build_standalone.py`.
- **Affected Files:** `assets/invitation-card-shadow.webp`, `assets/hold-rim-ref07.webp`, `build_standalone.py`, `.gitignore` / build docs.
- **Proposed Correction:** Either commit the deterministic D2/D3 runtime WebPs into `assets/` (or document & automate a single build command) AND update `build_standalone.py` to include `cardShadow` and `holdRim` (and run `qa/build_d2_rectangular_card.py` + `qa/build_d3_hold_rim.py` if missing).
- **Expected Outcome:** Fresh checkout and `dist/standalone.html` load with 0 missing-asset errors.
- **Regression Risk:** Low (no change to pixel output; purely packaging/build completeness).
- **Acceptance Test:** Fresh HTTP load of `index.html` and `dist/standalone.html` reaches `ready` with 0 failed network requests and 0 console errors.

---

### DEF-002 — D3 Hold-Rim Fade-Out Jump (`t=8.00–8.05s`) & Stale Pocket Groove (`t=8.05–10.80s`)
- **Severity:** **P1 — Important**
- **Description:** `hold-rim-ref07.webp` fades in at `t=7.10–7.14` and fades back out at `t=8.00–8.05` while the envelope and card are completely stationary. During `t=8.00–8.05`, the Ref07 pocket rim visibly crossfades/jumps ~11 px downward back to the older `front-pocket.webp` baked Ref04 crease, leaving a dark groove/double-rim below the card V apex through `t=10.80`.
- **Evidence:** [hold_rim_fadeout_strip.png](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/finalization-m1/transitions/hold_rim_fadeout_strip.png) (`t=7.15`, `7.90`, `8.025`, `8.05`, `8.50`, `10.80`) and [cmp_10.80_vs_08.png](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/finalization-m1/comparisons/cmp_10.80_vs_08.png).
- **Root Cause:** `_holdRimWeight(t)` in `src/engine.js` drops from `1` to `0` over `8.00–8.05s` so `t=10.80` would remain pixel-identical to D1/D2, even though `REF 08.webp` itself has no double-rim groove under the card V apex.
- **Affected Files:** `src/engine.js` (`_holdRimWeight`, `_drawHoldRim`, `_drawPocket`), `qa/b2_d3_checks.py`, `qa/b2_d2_checks.py`.
- **Proposed Correction:** Present transition evidence to owner; if approved, keep `holdRim` active (or smoothly transition `holdRim` / pocket texture alignment into Ref08 rather than fading back to the stale Ref04 crease at `t=8.00–8.05`).
- **Expected Outcome:** Zero visible rim crossfade jump at `t=8.00–8.05` and clean pocket-to-card V contact through `t=10.80`.
- **Regression Risk:** Medium — intentionally alters `t=8.05–10.80` pixels relative to D1/D2, requiring updated D3 gate expectations with owner sign-off.
- **Acceptance Test:** Smooth rim continuity across `t=7.15..10.80` with zero double-rim ghosting in `t=8.025` and `t=10.80`.

---

### DEF-003 — Final Push-In Frame (`t=10.80` vs `Ref 08`) Framing, Foreground Plant Blur & Seal Differences
- **Severity:** **P1 — Important**
- **Description:** At `t=10.80`, `cmp_10.80_vs_08.png` records `mean_abs_luma_diff = 20.433` (`42.1%` pixels > 12 luma diff). Specifically: (a) `foreground-plants.webp` renders sharp without depth-of-field blur while `Ref 08` blurs foreground foliage; (b) `cardFraming` (`scaleX=1.089, scaleY=1.12, dx=2, dy=53.32`) leaves `14 AGUSTUS 2027` / lace corners slightly offset vs `Ref 08`; (c) upper window/curtain blur (`5px`) leaves darker contrast than `Ref 08`; (d) bottom seal brightness/crop differs slightly.
- **Evidence:** [cmp_10.80_vs_08.png](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/finalization-m1/comparisons/cmp_10.80_vs_08.png) and [crop_10.80_final_card_seal.png](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/finalization-m1/crops/crop_10.80_final_card_seal.png).
- **Root Cause:** `render()` applies `_ref08BlurredScene` (`5px` blur) only to `scene-static.webp`, leaving `foreground-plants.webp` unblurred; `cardFraming` parameters match B1's `ref08` anchor tolerances (`±4 px`) rather than exact Ref08 card scale/position.
- **Affected Files:** `src/engine.js` (`render`, `sample`, `_buildRef08SceneBlurCache`).
- **Proposed Correction:** Pending owner visual review, optionally apply subtle push-in blur (`~2–3 px` cached or `ctx.filter`) to `foreground-plants` during `push > 0` and verify whether owner wants tighter `cardFraming` alignment at `t=10.80`.
- **Expected Outcome:** Closer final-frame depth-of-field and Ref08 composition fidelity.
- **Regression Risk:** Medium — affects `t=8.05–10.80` pixel output and Ref08 anchor metrics.
- **Acceptance Test:** `ref08-*` anchor checks pass with improved luma/blur parity against `reference/08.webp`.

---

### DEF-004 — Faint Keyframe-01 Edge Trace in Upper-Right Plate & Top-Right Corner Step (`t=0.78–1.90s`)
- **Severity:** **P1 — Important**
- **Description:** In `scene-static.webp`, a faint horizontal edge trace from keyframe `01.webp` remains visible immediately above the settled envelope's upper-right edge (`x≈620..860, y≈796..812`). Additionally, at `t=0.78`, a slight corner step/slit appears at the upper-right junction under `top-lip.webp`.
- **Evidence:** [crop_0.78_upper_right_plate.png](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/finalization-m1/crops/crop_0.78_upper_right_plate.png) and [t_01.90.png](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/finalization-m1/checkpoints/t_01.90.png).
- **Root Cause:** `prepare_assets_b1.py` composite blending between `01.webp` and `02.webp` left residual edge gradient above `y=798`, and `top-lip.webp` / `flap-front.webp` corner alpha meets `envelope-body-open.webp` at `y=812`.
- **Affected Files:** `prepare_assets_b1.py`, `assets/scene-static.webp`, `assets/top-lip.webp`.
- **Proposed Correction:** Refine upper-right plate blend mask in `prepare_assets_b1.py` and verify `plate-wall-above-envelope-matches-02` + `settled-frame-vs-02-outside` remain `mean_abs_luma <= 0.03`.
- **Expected Outcome:** Clean wall/curtain behind the upper-right envelope edge with no horizontal ghost line.
- **Regression Risk:** Medium — modifying `scene-static.webp` shifts D1 pixel-identity comparisons outside envelope unless strictly isolated to the unoccluded upper-right wall/curtain strip or accepted as an M3 visual fix.
- **Acceptance Test:** Visual crop `0.78_upper_right_plate` shows zero edge trace; B1 plate checks pass.

---

### DEF-005 — Closed-Flap Doubled Crease Line & Interior Velvet Shading Mismatch (`t=0.78–1.90s`)
- **Severity:** **P1 — Important**
- **Description:** In the closed state (`t=0.78`–`1.90`), a faint second crease line runs parallel just outside the closed flap's diagonal edges, and the lower pocket velvet shading differs slightly from `Ref 02` (`mean_abs_luma_diff` interior = `4.97`).
- **Evidence:** [crop_0.78_closed_flap_interior.png](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/finalization-m1/crops/crop_0.78_closed_flap_interior.png) and [cmp_00.78_vs_02.png](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/finalization-m1/comparisons/cmp_00.78_vs_02.png).
- **Root Cause:** `envelope-body-open.webp` and `front-pocket.webp` are derived from `04.webp` (open pose, sunlit across lower pocket), whereas `flap-front.webp` is derived from `02.webp` (closed pose). The straight closed flap triangle does not completely cover the open-pose V-crease lines on the underlying pocket.
- **Affected Files:** `assets/front-pocket.webp`, `assets/flap-front.webp`, `prepare_assets_b1.py`.
- **Proposed Correction:** Flag for owner visual judgment; if prioritized, soften/inpaint the exposed open-pose diagonal ridge only in the strip just beneath the closed flap boundary or add subtle flap-edge shadow.
- **Expected Outcome:** Single clean crease line along closed flap diagonals.
- **Regression Risk:** High if `front-pocket.webp` is altered (breaks D1 pixel identity on open frames `t=2.40–7.15`). A safer approach is a closed-phase-only subtle edge/shadow blend if needed.
- **Acceptance Test:** `0.78_closed_flap_interior` crop matches Ref02 crease cleanly without altering `t>=2.40`.

---

### DEF-006 — Settled Contact Shadow Under Envelope Reads Greyer/Softer Than `Ref 02` (`t=0.78s`)
- **Severity:** **P1 — Important**
- **Description:** The cast/contact shadow under the envelope bottom edge on the sunlit wooden table (`y≈1417..1435`) is lighter and less warm-dark than in `Ref 02.webp`.
- **Evidence:** [crop_0.78_contact_shadow.png](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/finalization-m1/crops/crop_0.78_contact_shadow.png).
- **Root Cause:** `prepare_assets_b1.py` replaced the table shadow band in `scene-static.webp` with a synthetic soft black-alpha band under the envelope layer.
- **Affected Files:** `prepare_assets_b1.py`, `assets/envelope-body-open.webp` or `src/engine.js` contact shadow render.
- **Proposed Correction:** Deepen/tighten the bottom contact shadow alpha/warmth curve for closed/open grounded states (`y≈1415..1426`) to match `Ref 02` luminance.
- **Expected Outcome:** Envelope sits grounded on the sunlit wood matching `Ref 02`.
- **Regression Risk:** Medium — affects pixels in `y=1415..1435` vs D1 baseline.
- **Acceptance Test:** `crop_0.78_contact_shadow` luma profile along `y=1417..1435` matches `Ref 02` within target tolerance.

---

### DEF-007 — Detached Seal Highlight & Drop Shadow Softer Than `Ref 04–07` (`t=2.40–7.15s`)
- **Severity:** **P2 — Polish**
- **Description:** Detached `dz-seal-coin.webp` sits in the correct position/radius (`<1 px` error), but its rim specular contrast and tabletop contact shadow are slightly softer/brighter than `Ref 04.webp`.
- **Evidence:** [crop_2.40_seal_and_pocket.png](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/finalization-m1/crops/crop_2.40_seal_and_pocket.png).
- **Root Cause:** `_drawSeal` uses a generic blurred ellipse (`blur(8px)`, `rgba(17,7,5,.7)`) with `globalAlpha = .18+.27*p.shadow` rather than a directional tabletop contact shadow.
- **Affected Files:** `src/engine.js` (`_drawSeal`).
- **Proposed Correction:** Tighten seal contact shadow offset/opacity slightly when landed (`p.shadow === 0.35`) if owner requests polish.
- **Expected Outcome:** Richer grounded contact under the landed wax seal.
- **Regression Risk:** Low-Medium (only affects seal shadow region).
- **Acceptance Test:** Visual check of `2.40_seal_and_pocket` crop; `detached-seal-round-at-ref05` remains PASS.

---

### DEF-008 — Early V Reveal During Flap Opening (`t=1.98–2.10s`) — Owner Decision Item
- **Severity:** **P1 — Important (Owner Confirmation Required)**
- **Description:** Under B1-C7 Option A, the card V silhouette opens over `t=1.92–2.04s`. At `t=1.98s` (flap still descending past `theta < pi/2`), cream paper triangles peek out on both sides under the closing front flap; at `t=2.10s`, the flap is edge-on horizontal and the full V pocket with `Dina & Zulfan` is already visible behind the falling seal.
- **Evidence:** [seal_and_v_onset_strip.png](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/finalization-m1/transitions/seal_and_v_onset_strip.png).
- **Root Cause:** `_drawPocket` in `src/engine.js` lines 246–255 implements B1-C7 Option A (`t=1.92..2.04` smoothstep to Ref07 `target` V).
- **Affected Files:** `src/engine.js` (`_drawPocket`).
- **Proposed Correction:** **Do not alter unilaterally.** Confirm with owner during M1/M7 visual review whether Option A (`2.04s` V onset) is approved as-is or should wait until flap crosses `theta = pi/2` (`~2.13s`).
- **Expected Outcome:** Explicit owner sign-off on early reveal choreography.
- **Regression Risk:** High if changed without owner approval (breaks `c7-paper-reveal-onset-sequence` and `c7-v-contour-held-2.04-7.15`).
- **Acceptance Test:** Owner visual approval of `seal_and_v_onset_strip.png` and `playback_30fps.mp4`.

---

### DEF-009 — Staged Scene Loading (`scene-preview-80.webp` + Async Upgrade) Only Applied in CI Patch
- **Severity:** **P1 — Important**
- **Description:** `qa/apply_staged_scene_patch.py` implements non-blocking 80% scene preview (`scene-preview-80.webp`) and async upgrade (`sceneUpgradePromise`) only inside a temporary CI workspace. The committed `src/engine.js` always loads full `scene-static.webp` (729.6 KB) in `criticalCore` and blocks `ready` until all 5 `deferred` assets also finish loading.
- **Evidence:** `src/engine.js` lines 99–125 vs `qa/apply_staged_scene_patch.py` and `.github/workflows/mobile-optimization-experiment.yml` lines 82–99.
- **Root Cause:** Kept isolated as an experiment to avoid breaking `qa/b2_d2_checks.py`'s pinned `MOBILE_OPTIMIZED_ENGINE_BLOB` check.
- **Affected Files:** `src/engine.js`, `assets/scene-preview-80.webp` (or generator), `qa/b2_d2_checks.py`, `qa/apply_staged_scene_patch.py`.
- **Proposed Correction:** In M5, audit the staged loader for visual transition quality, race safety, error handling, and replay, then decide whether to promote it cleanly into `src/engine.js` (with fallback if `stagedSceneLoading` is off or preview missing).
- **Expected Outcome:** Production runtime gets the ~35% Slow 4G preview/ready speedup verified in CI without blank frames or visual pops.
- **Regression Risk:** Medium — requires updating the pinned blob check in `qa/b2_d2_checks.py` and verifying zero pixel difference once upgraded.
- **Acceptance Test:** M5 mobile benchmark + Playwright visual transition test (`preview` -> `ready` -> `sceneUpgradePromise` resolved) with 0 blank frames and 0 pixel delta after upgrade.

---

### DEF-010 — Per-Frame `blur(24px)` Background Redraw & Constrained Mobile Frame Intervals
- **Severity:** **P1 — Important**
- **Description:** `_drawBackground(ctx, w, h)` executes `ctx.filter = 'blur(24px) brightness(.68) saturate(.92)'` on the full canvas dimensions on **every single animation frame**, even though the blurred backdrop is static for a given `(canvas.width, canvas.height)` and `assets.scene`, and is completely occluded whenever the canvas aspect ratio matches `941:1672` (except during `push > 0`? No — `scene` still fills `941x1672`, wait: `_sceneTransform` covers `(w, h)` when `narrow` or `941:1672`, and only pillarbox margins show `_drawBackground`!). Additionally, `settle` (`t=0..0.78`) executes 288 `ctx.clip()` + `drawImage` calls per frame (`12x12` mesh × 2 triangles).
- **Evidence:** `src/engine.js` lines 85–95 (`drawPerspectiveMesh`) and line 182 (`_drawBackground`), plus `docs/MOBILE_OPTIMIZATION_EXPERIMENT.md` (`Average observed FPS: 18.21 standard, 3.92 constrained`).
- **Root Cause:** `_drawBackground` does not cache its blurred offscreen bitmap, and `resize()` sets DPR up to `2` (`1080x2340` on mobile) while running a full-viewport `24px` blur filter every `requestAnimationFrame`.
- **Affected Files:** `src/engine.js` (`_drawBackground`, `resize`, cache lifecycle).
- **Proposed Correction:** Cache `_drawBackground` into an offscreen canvas invalidated only on `resize()` or `sceneUpgrade`, and skip drawing it entirely when `ox <= 0 && oy <= 0` (full-bleed cover) and `s.push >= 0` (since `scene` + `_ref08BlurredScene` cover `100%` of the frame!). Benchmark before/after in M5.
- **Expected Outcome:** Eliminates expensive per-frame 24px CSS filter pass; reduces `render()` CPU/GPU cost with 0 pixel change.
- **Regression Risk:** Low — must verify 0 pixel delta across all aspect ratios (narrow `412x915`, `941x1672`, desktop `1280x800`).
- **Acceptance Test:** Pixel-identical frames across mobile/tablet/desktop viewports + measurable reduction in `p95 render() work` in M5 benchmark.

---

### DEF-011 — Card Side Edge Darkening & Pocket Sunlight Contrast Difference (`t=6.38–7.15s`)
- **Severity:** **P2 — Polish**
- **Description:** At `t=6.38` and `t=7.15`, a faint 1–2 px dark edge line appears along the left/right edges of `invitation-card-rect.webp`, and the diagonal sunlight streaks on `front-pocket.webp` (`04`-derived) have slightly lower contrast than `Ref 07` (`07`-derived) outside the `hold-rim-ref07.webp` patch.
- **Evidence:** [crop_6.38_card_and_pocket.png](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/finalization-m1/crops/crop_6.38_card_and_pocket.png) and [cmp_07.15_vs_07.png](file:///c:/Users/Aman%20Nauli/Projects/amplop-undangan-dina-yovi/qa/evidence/finalization-m1/comparisons/cmp_07.15_vs_07.png).
- **Root Cause:** Inherited from the `Ref 07` crop edge pixels (`F4` in `CARD_ASSET_FORENSIC.md`) and lighting variation between `04.webp` and `07.webp`.
- **Affected Files:** `prepare_assets_b1.py`, `qa/build_d2_rectangular_card.py`.
- **Proposed Correction:** Minor polish only if requested by owner during M1/M7 review.
- **Expected Outcome:** Cleaner card edge & tonal consistency.
- **Regression Risk:** Medium (touches card RGB/alpha).
- **Acceptance Test:** Ref06/Ref07 boundary checks pass without introducing haloing.

---

### DEF-012 — Stale Documentation & Untracked `amplop-cp2-publish/` Directory
- **Severity:** **P2 — Polish**
- **Description:** `CONTINUATION.md` has multiple historical handover blocks out of order relative to `experiment/mobile-staged-loading-cache` (`a2c621d`), `PROJECT_RULES.md` Rule #2 conflicts with M6 read-only inspection authorization, and `amplop-cp2-publish/` sits untracked in the repo root.
- **Evidence:** `git status` and `CONTINUATION.md` inspection in M0.
- **Root Cause:** Rapid multi-branch handover iterations (B1 -> D3 -> D2+D3 -> Mobile Experiment).
- **Affected Files:** `CONTINUATION.md`, `docs/FINALIZATION_PROGRESS.md`, `.gitignore` or local cleanup of `amplop-cp2-publish/`.
- **Proposed Correction:** Update `CONTINUATION.md` at M8 handover and add `amplop-cp2-publish/` to `.gitignore` or remove untracked leftover after confirming it is unneeded.
- **Expected Outcome:** Clean repository state and unambiguous single source of truth.
- **Regression Risk:** None.
- **Acceptance Test:** Clean `git status` and accurate `CONTINUATION.md` at M8.
