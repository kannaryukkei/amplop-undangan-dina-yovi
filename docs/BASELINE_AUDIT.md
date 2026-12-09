# Milestone A — Baseline Audit (R5)

Audited: 2026-12-09. Branch `r5/milestone-a-baseline-audit`. Method: cloned `main`, ran `python setup_workspace.py`
(PASS: 22 required paths, 26 manifest entries, verification PASS), read all source, rendered the **real engine**
deterministically in headless Chromium (`qa/capture_frames.py`: `engine.seek(t)` + canvas screenshot), compared against
`reference/master.webp`, `reference/01–08.webp`, `reference/motion-inspiration.mp4` and `qa/R5-current-playback.mp4`.
Evidence images: `qa/evidence/milestone-a/`.

## Severity-ranked defects

| # | Sev | Defect | Evidence | Status |
|---|-----|--------|----------|--------|
| 1 | **Blocker** | `affine()` computed the `b` coefficient with x-differences instead of y-differences, so the triangle mapping put two of three corners in the wrong place. The clipped flap painted **nothing**: no flap in the closed state, none while opening, none open. | Numeric check (right corner of closed flap mapped to y=40, wanted 812); evidence `01_…`; `qa/check_flap_geometry.py` FAILS on original, PASSES on fix. | **Fixed** (1-line, this branch) |
| 2 | **Blocker** | **Repo source ≠ recorded baseline.** `qa/R5-current-playback.mp4` shows a visible flap; the committed `engine.js` could not draw one. The video was not produced by this source (or an unrecorded change was lost). The video is therefore not a reliable proxy for the code. | Items above | Documented. Use deterministic renders of the source as the baseline from now on. |
| 3 | **Major** | `qa/run_baseline_checks.py` reported **all PASS** while the flap was invisible. Its invariants test arithmetic (card size, offset monotonic), never pixels. It also hard-coded `/usr/bin/chromium`. | `baseline_run` all_pass=True on the broken engine | Launcher made portable (`qa/_browser.py`). Pixel/visual checks added incrementally per milestone. |
| 4 | **Major — Rule 2** | **Background plate does not match the master/keyframes.** `scene-static.webp` is a different composition: one large arched garden window and no lattice windows, sun-dappled walls or ivy; table/leaves differ. Upper region ≈20% darker (mean RGB 102/75/39 vs 125/97/58), softer (Laplacian var 102 vs 135), mean abs diff 48/255. The README admits it is a "reconstruction". | Evidence `03_…`, `02_…` | Open → Milestone B |
| 5 | **Major — Rule 9** | **Plant pixels baked into moving layers.** `envelope-body-open` and `front-pocket` contain calla/leaf pixels. They rotate with the stationery settle while the static plant overlay doesn't, producing doubled leaves and hard rectangular seams at t≈0. `foreground-plants.webp` covers only 3.8% of the frame (a small bloom cluster) so it cannot own the foliage. | Evidence `04_…` (left crop) | Open → Milestone B |
| 6 | Major | **Mask defects:** stray beige triangle (transparent hole/seam) near the envelope's top-right corner, also a small one at card/pocket right edge; interior transparent strip in `envelope-body-open` at (40,27,708×27) under the hinge. | Evidence `04_…` | Open → B |
| 7 | Major | **Card edge band.** A wide pale-cream band runs along the card's V edge in the 6–10.8 s frames; the references show a thin paper edge. The card art also has a baked left-to-right tone gradient (left 100px ≈ +14 RGB). Cause not yet isolated (asset vs. shadow pass). | Evidence `04_…`, column means | Open → B |
| 8 | Major — Rule 6 | **Card emergence reads as a pop-in strip.** Card starts at y=560+280, so a ~10px strip appears between pocket top (850) and card top (840) at t=1.92 s, and the card is narrower (670) than the opening (783). Reference keyframes 05→06 show a wide sheet rising smoothly behind the pocket. | Evidence `02_…` | Open → C |
| 9 | Moderate | **Seal.** Peel is an in-place squash (sy 0.92); landing is a flat ellipse (sy 0.48) at y≈1490; the reference seal rests nearly round, larger, and slightly higher (≈y 1430). Travel is a two-segment path with a sine "bounce"; no contact shadow orientation. | `02_…` frames 04–07 | Open → C |
| 10 | Moderate | **Closed flap lacks the lit V fold** seen in ref 02/03: top edge band is dark and flat. `flap-front` mean RGB (83,20,20) is darker than the reference flap; there is no visible flap thickness/lining/edge. | `02_…` | Open → B/C |
| 11 | Moderate | **Final push-in** is a uniform scale 1→1.4 about a fixed anchor. Ref 08 is ≈1.9–2× with the card overflowing the frame and the seal enlarged at lower right; also reads as a scale rather than a camera move (no parallax; plate/plants all scale rigidly). | `02_…` frame 08 | Open → D |
| 12 | Minor | Flap uses a projected affine plane (one triangle), no thickness, edge highlight or lining; shadow is a blurred triangle. | source | Open → C |
| 13 | Minor | Closed-state tilt 01 (−3.6°) and settle are correct in concept (object-only, camera fixed — verified). | invariants | OK |

## Preliminary read of `motion-inspiration.mp4` (1 fps contact sheet; frame-accurate pass still to do)
Principles only (art direction is NOT copied): (a) the sheet rises *out of* the envelope while the flap is still
settling; (b) after clearing the pocket the sheet keeps travelling and **scales toward the viewer**, i.e. the push-in is a
continuation of the card's motion, not a separate beat; (c) the envelope falls away/downward as the sheet takes over;
(d) long soft holds between beats. R5's separate "extraction → hold → push-in" sequencing is more segmented than this.

## What is verified vs. inferred
- Verified by rendering/measurement: items 1, 2 (inference from #1), 3, 4, 5, 6, 8, 13.
- Observed but cause not isolated: 7, 9, 10, 11.
- Not yet done: frame-accurate motion-video analysis, mobile/DPR visual checks, memory/seek-replay stress.

## Changes made in this milestone
1. `src/engine.js`: fix `affine()` `b` coefficient (one line).
2. `qa/_browser.py`, `qa/capture_frames.py`, `qa/check_flap_geometry.py`: portable launcher, deterministic frame capture,
   pixel-level flap regression test (fails on the original engine, passes on the fix).
3. `qa/run_baseline_checks.py`: uses the portable launcher (behavior otherwise unchanged).
