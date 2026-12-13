# B2-D3 Option B — Ref07 hold-only rim overlay

Status: **prototype technically verified; pending final owner review before promotion.**
Branch: `b2/d3-hold-rim-option-b`
Exact baseline: D2 final checkpoint `38fae684324229783cef805b4d9d4daf78dd6b46`.
No source texture mutation, merge, release, or production integration.

## 1. Owner-approved direction

Option B is implemented as a **hold-only Ref07-derived pocket-rim overlay**. The original `front-pocket.webp` and `envelope-body-open.webp` remain byte-identical to D2. This avoids changing the valid Ref04–06 rim position and avoids maintaining two independently regenerated texture variants.

## 2. Overlay construction

`qa/build_d3_hold_rim.py` derives `assets/hold-rim-ref07.webp` directly from `reference/07.webp`:

- Use the same approved cream-paper detector and 684×612 Ref07 crop as the existing D1 card generator.
- Detect the last paper row per column to find the actual Ref07 card edge.
- Add a full-scene 941×1672 RGBA overlay across scene x=252..689, with the central full-strength rim span x=300..642.
- Begin alpha strictly below the detected paper edge, so the card artwork and rounded apex are not painted over.
- Keep a 30-row opaque core below the card edge. This covers the stale Ref04-derived rim at approximately 11.5 px below the Ref07 edge.
- Feather the source-derived velvet patch over the next 24 rows to blend into the original pocket texture. Add a 48 px smoothstep fade on the left and right edges; the core span retains full strength.
- All nontransparent RGB is copied losslessly from Ref07; the builder verifies the round-trip and writes an asset report.

The patch is intentionally a narrow surface correction. It does not alter the card alpha, card transform, D1 safety mask, pocket clip geometry, or underlying pocket/body textures.

## 3. Runtime timing

The engine loads the generated overlay and draws it immediately after `_drawPocket`, before later foreground flap/lip/seal layers.

The overlay weight is the product of two smooth cubic transitions:
- Fade in from `t=7.10` to `t=7.14`; it is fully active for the Ref07 hold at `7.15` and `7.20`.
- Hold at full strength through `t=8.00`.
- Fade out from `t=8.00` to `t=8.05`; it is off at the exact Ref08 push-in start.

No transition changes the earlier Ref04/05/06 states. The source pixels are the exact Ref07 pocket texture and are drawn in scene coordinates, so the overlay follows the scene transform rather than using a screen-space sticker.

## 4. Required QA

`qa/b2_d3_checks.py` compares the candidate to D2 checkpoint above. It must establish:

1. Ref07 paper edge is detected at y=1163 within 1.5 px; the overlay covers both the diagnosed Ref07 rim line at y≈1166 and the old baked rim at y≈1178.
2. Overlay is 941×1672; RGB is pixel-exact to Ref07; opaque core does not cover cream-card pixels; horizontal bounds and 48 px side feathers are verified.
3. Full D2 frames at 2.40, 3.55, 4.40, 5.50, 6.38, 7.00, 7.05, 7.10, 8.05, 8.10, 8.50, 9.50 and 10.80 are pixel-identical to D2.
4. At active hold frames, all differences are inside the independently rendered overlay alpha mask.
5. At t=7.15, the opaque overlay core matches Ref07 pixels exactly and improves the old D2 result.
6. The hold-in/hold-out alpha weights contain no step greater than 0.51 between the sampled transition checkpoints.
7. Positive controls reject a deliberately shifted 12 px rim and a deliberately abrupt transition step.
8. No browser errors or failed requests.

The visual artifact includes full frames and enlarged rim crops at 7.14, 7.15, 7.20, 8.00, 8.025, 8.049, 8.05 and 8.10.

## 5. Scope / rollback

Allowed changes on this branch are limited to the D3 overlay builder, one generated overlay asset, the runtime preload/draw helper, the D3 QA runner/workflow, and D3 documentation. D1, B1, D2 source assets, D2 checkpoint branch, `main`, and production invitation files remain untouched.

If any gate fails or visual review rejects the blend, remove the `holdRim` preload and draw call, delete the generated asset/report, and abandon this branch. No D3 change is promoted automatically by a green run.


## 6. Visual boundary refinement (2026-12-13)

The first visual review of run `49051482478` confirmed the central double rim was covered, but side-by-side comparison against D2 showed a visible vertical seam at the overlay's former x=300 and x=642 cutoffs. This was a real visual defect not captured by the first mask-confinement QA.

The overlay now extends to scene x=252..689. The former core span x=300..641 remains at full horizontal strength; each side uses a 48 px smoothstep fade (zero at x=252 and effectively zero at x=689). QA now checks the measured edge-alpha samples on both sides and emits separate enlarged boundary crops at hold and transition frames. The exact-D2 outside-mask comparison remains unchanged.


## 7. Final technical verification (2026-12-13)

**Final tested source SHA:** `3d43faa75dcf825aec7ab65e15f176bcaa9233cc` on `b2/d3-hold-rim-option-b`.

**GitHub Actions:** [run 49052546072](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/49052546072) — `success`. All workflow steps completed, including D2 asset rebuild, Ref07 overlay build, D3 render QA, summary publication, and artifact upload. Artifact `b2-d3-qa-49052546072` was downloaded and inspected.

**Aggregate:** 46 PASS, 0 FAIL.

**Reference / asset checks**
- Ref07 detected paper edge at scene y=1163.0 (0.0 px error against measured paper edge).
- Overlay core covers both target Ref07 rim point [474,1166] and old baked-rim point [470,1178].
- Overlay is 941×1672, RGB is copied exactly from Ref07, and opaque core does not cover cream-card pixels.
- Full-strength center span is x=300..642 inclusive. Total support is x=254..688 after alpha quantization, within the declared 48 px feather range x=252..689.
- Side feather alpha samples: left [0.0, 0.15625, 0.5, 1.0], right [1.0, 0.998716, 0.5, 0.001284]. Maximum sampled step is 0.5 (limit 0.51).

**Temporal / confinement regression**
- 22 timestamps were checked against D2 final baseline `38fae684324229783cef805b4d9d4daf78dd6b46`.
- All 13 timestamps outside the active hold/fade interval are exactly pixel-identical to D2 (zero changed pixels, zero channel delta).
- At active hold frames, 23,006 pixels change at full overlay strength; every changed pixel remains inside the rendered overlay alpha mask (zero outside-mask pixels).
- At t=8.049 the fade is effectively zero and the frame is pixel-identical; at t=8.05 and all sampled push-in frames the overlay is fully off.
- Ref07 opaque core has 0 pixel mismatches. The D2 baseline had 10,289 mismatching pixels within the same core.
- Shifted-rim and abrupt-transition positive controls pass. No browser errors or failed requests.

**Visual review:** downloaded enlarged crops at the central rim and both horizontal boundaries were inspected. The hard vertical cutoff seen in the first candidate is no longer visible after the 48 px horizontal feather. The older Ref04–06 textures remain unchanged.

**Promotion status:** D3 Option B is a green, visually reviewed prototype on its own branch. It has not been merged to D2, `main`, or production. OD-1 remains an independent open owner decision. The next promotion step is a review-only PR or explicit owner sign-off; the D3 CI pass does not change the production branch.


## 8. Combined D2 + D3 review checkpoint (2026-12-13)

D3 Option B is now integrated into the D2 prototype branch through the already-merged D3-to-D2 prototype integration. The combined head is `efa5aaceebfb89269c9f91a016a94c2f56d4634e` on `b2/d2-rectangular-card-prototype`.

- Combined workflow [run #37 / 49056928780](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/49056928780): success; D2 aggregate 34 PASS / 0 FAIL, B1 88 PASS / 0 FAIL, OD-1 separately recorded as `ACCEPTED_DEVIATION`.
- Standalone D3 workflow [run #17 / 49052546072](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/49052546072): 46 PASS / 0 FAIL.
- Combined regression confirms pixel identity outside the hold/fade interval and confines all active hold-frame changes to the Ref07 overlay alpha mask.
- Visual spot review of t=2.40, t=7.15 and the enlarged hold-rim crop found no obvious seam in the reviewed normal composite. Full-speed end-to-end playback remains pending.
- Draft review PR [#2](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/pull/2) presents the combined prototype against `b2/cp2-rounded-apex`. It is review-only and is not a merge request to `main` or production.
- OD-1 has been decided separately: keep D1 geometry and the current seal-fall timeline. Its diagnostic mismatch remains explicitly recorded as an accepted deviation, not a passing test.


## 9. 30 fps combined playback verification (2026-12-13)

D3 Option B has now been reviewed in the combined D2+D3 rendered playback.

- Workflow [run #38 / 49057827078](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/49057827078): success.
- Deterministic playback capture: t=0.0–10.8 at 30 fps, 325 frames encoded, no browser errors. Files: `combined-envelope-playback-30fps.mp4`, `combined-envelope-playback-contact-sheet.jpg`, and `PLAYBACK_CAPTURE.json` in artifact `b2-d2-qa-49057827078`.
- Dense visual sheets at 30 fps were inspected around the initial reveal and D3 transition. The D3 7.10–8.05 hold/fade shows no obvious boundary seam or frame pop in the reviewed sequence.
- The capture is deterministic time-sampled rendering; it does not measure real-time mobile/browser performance.
- Combined D2+D3 review PR #2 is now review-ready against `b2/cp2-rounded-apex`; there is no merge to `main` or production.


## 10. Promotion status correction — B2 checkpoint integration complete (2026-12-13)

The combined D2+D3 review PR [#2](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/pull/2) is merged into `b2/cp2-rounded-apex` at `e7b10c5896cfd14e522c5ac3ba36ddc8b4628d74`.

D3 Option B is therefore integrated into the B2 checkpoint prototype, together with D2. This is not a production release and does not change `main`. Last tested source CI is run #38 / 49057827078 (success); later documentation-only changes do not alter the tested code. Device-level/mobile runtime performance has not been measured.
