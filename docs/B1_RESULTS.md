<!-- B1-LATEST-RUN-BEGIN -->
> **Latest B1 run FAILED**: https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48779981950 (source `5ee1883dc053128fe3395af29ce9e71d9334dcde`). Any PASS text below describes an EARLIER run. See `qa/b1-run-status.json`.
<!-- B1-LATEST-RUN-END -->

# B1 results — current status

## Latest CI run: FAILED (known Ref06 failure only)

- **Run:** [48683163550](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48683163550)
- **Source commit:** `961398a9ab8b4516c3319481bf88956173bde899` (Phase 1B: QA gate + boundary diagnostic; `src/engine.js` unchanged since Phase 1A `30be0bdecd0d8f214d16567e83331bbd3fca192a`).
- **B1 checks:** **45 PASS, 1 FAIL** (46 total; Phase 1B added `seal-attached-pose-matches-ref02`).
- **Only failing check:** `card-exposure-centerline-matches-06` (Ref06), unchanged and out of scope: reference y=676-936, engine y=679-919, start error 3 px, end error **17 px**.
- **Seal gates (all PASS):**
  - Ref01 `initial-seal-matches-01`: center error 0.21 px, gold area ratio 1.029.
  - Ref02 `seal-attached-pose-matches-ref02` (**new**): bbox-center error 0.50 px (delta 0.0, -0.5), max bbox width/height error 1 px (engine 128x126 vs reference 128x125), pixel-centroid error 0.14 px (delta -0.12, -0.08), gold area ratio 0.999. Tolerances 2 px / 2 px / 2 px.
  - Ref03 `seal-attached-pose-matches-ref03`: center error 1.58 px, max size error 1 px.
  - Ref05 `detached-seal-round-at-ref05`: center error 0.45 px, radius error 0.82 px.
- **Other keyframe gates:** Ref05 and Ref07 card-exposure checks PASS.
- **Baseline runner:** 6/6 tests PASS; responsive viewport checks 5/5 PASS; no page or console errors.
- **Previous run:** 48680306674 (Phase 1A, source `30be0bd`) failed on the same single check; Phase 1B introduced no new failure.
- **Evidence directory:** `qa/evidence/b1-runs/48683163550-1/` (text logs and baseline JSON committed; images/video are in the Actions artifact `b1-evidence-48683163550` only).
- **Playback video:** not re-assessed in Phase 1B; earlier runs captured far fewer real frames than encoded frames, so it is not evidence of motion smoothness.

### Phase 1B boundary diagnostic (diagnostic only, no gate)

The engine uses the settling-plane path while `settle < 1 - 1e-8` and the direct attached path otherwise. `settle` converges to 1 so quickly (1 - settle = 8e-12 at t=0.7799) that the real switch is at **t\* = 0.778941**, not 0.78. Consequently the requested times 0.7799 / 0.7800 / 0.7801 are all on the attached path; they are reported as requested, and a pair straddling t\* (found at run time by bisection, +/-1e-6 s) was added so the actual path switch is measured. Same-path control pairs are exactly zero.

| Pair | Paths | Seal centroid step | Seal bbox size delta | Seal area delta | Seal gold pixels: max level / px > 6 | Everything outside seal+10 px ring: max level / px > 6 |
|---|---|---|---|---|---|---|
| 0.7799 -> 0.7801 | attached -> attached | 0.000 px | 0, 0 | +1 | 8 / 7 | 2 / 0 |
| 0.7799 -> 0.7800 | attached -> attached | 0.000 px | 0, 0 | 0 | 0 / 0 | 0 / 0 |
| 0.7800 -> 0.7801 | attached -> attached | 0.000 px | 0, 0 | +1 | 8 / 7 | 2 / 0 |
| t\*-1e-6 -> t\*+1e-6 | settling-plane -> attached | **0.098 px** | 0, 0 | +9 (ratio 1.0007) | **11 / 113 of ~12.3k** | **33 / 250** |
| control (settling, same path) | settling -> settling | 0.000 px | 0, 0 | 0 | 0 / 0 | 0 / 0 |
| control (attached, same path) | attached -> attached | 0.000 px | 0, 0 | 0 | 0 / 0 | 0 / 0 |

Reading (measured, not a gate):
- **The seal is geometrically continuous across the path switch:** centroid moves 0.098 px, bounding box is identical, area changes 0.07%. This meets the Phase 1A continuity requirement.
- **Seal pixel differences** (max 11 levels on 113 of ~12.3k gold pixels, 0.9%) lie on the seal's rim/engraving edges (sub-pixel anti-aliasing from drawing the seal with the settle-plane transform vs the direct path). No displacement.
- **The larger full-frame discontinuity is the envelope**, not the seal: outside the seal and a 10 px ring, 250 px change by more than 6 levels (max 33), concentrated on the envelope outline/top lip and a faint triangulated mesh grid (x16 diff image) from the settling mesh vs direct envelope rendering. Envelope interior excluding the seal: mean 0.04 luma, max 7.5. This is reported separately and no global pixel-difference gate was created. Whether Phase 1A's "~11 level" figure refers to the seal rim or to the envelope was not independently established; both 11 (seal rim) and 33 (envelope edges) were measured here.
- **Visual inspection (local render, Chromium):** Ref02 crop vs engine t=0.78 shows matching seal position, size, rim and monogram. Observed, not gated and not addressed: the engine's attached seal shows a darker burgundy backing disc around the gold rim and a different flap-crease geometry than Ref02. Machine-readable data: `diagnostics["seal_boundary_t0.78"]` and `diagnostics["seal_ref02_vs_t0.78"]` in `qa/b1-results.json`.

The machine-readable current-run result is `qa/b1-results.json`; the exact run status is `qa/b1-run-status.json`. B1 is **not visually approved**.

---

## Historical snapshot — Actions run 48625651182

> Everything below this heading is retained as historical context from an earlier run. Its ALL PASS result and check table are **not the current B1 status**. Use the latest-run summary above and `qa/b1-results.json` for current validation.

### Historical report (generated by the earlier GitHub Actions run)

- Result: **ALL PASS** (41 B1 checks)
- Actions run: https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48625651182
- Source commit built: `044f6e29e4ad0bb749939d3d54e119d16b0e443d`
- Assets regenerated by `prepare_assets_b1.py`: `scene-static.webp` (lossless), `foreground-plants.webp`, `envelope-body-open.webp`, `front-pocket.webp`, `top-lip.webp`
- Evidence: `qa/evidence/b1/` (engine renders at t=0, 0.45, 0.78, 0.9, plate-only; comparison and x4 diff images; captured frames)
- Machine-readable: `qa/b1-results.json`, `qa/b1-generator-report.json`

## Remaining defects
- B1 is NOT visually approved. Automated PASS is supporting evidence only.
- Contact shadow under the envelope reads greyer and softer than in 02.
- Plate keeps a very faint trace of the keyframe 01 top edge at upper right.
- Envelope interior (04-derived body/pocket + 02 flap) differs in shading from 02 (mean abs luma diff 6.0; keyframe-to-keyframe baseline 5.7-13.2). Not yet accepted by the owner.
- Bloom 1 lower-right boundary is dark-on-dark and is the least certain matte edge.
- Plate behind the envelope is a smooth synthetic fill, not real scene content. It was visible before commit 52b13f3 because of a mask bug.
- Deferred to B2: doubled crease lines and a dark wedge along the closed flap edge. The straight flap triangle does not reach the pocket V, so the inner mouth and the open-pose fold lines in the body layer (from 04) show below it. Needs flap / V-pocket / layer-boundary reconstruction.
- Deferred to B2 / later: pale cream strips beside the card (t=7.2, 10.8), thin pale line at the envelope bottom during extraction, card showing early as the flap foreshortens (t~2.0), seal lands squashed instead of upright, rigid push-in.

## Right edge (automated evidence only; not visual approval)
- The former right-edge shortfall (~7 px inside 02; engine BOX ended at x=858 while 02 reaches ~865) is no longer reproduced by automated measurement. Check `settled-right-edge-matches-02` PASS in this run: 10 bands, max absolute deviation 0.89 px, median -0.56 px, tolerance 3.0 px; the deliberate 7 px positive control measured 7.93 px. One-time old/current comparison with identical test code (Actions run 48567585265, https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48567585265): old geometry `eefc2f4` FAIL (max 6.65 px, median -4.45 px), current geometry `6901ca6` PASS (max 0.89 px, median -0.56 px). This is automated evidence only: the right-edge crops have NOT been visually verified and B1 is NOT visually approved.

## Engine changes
- `src/engine.js`: the inner-mouth draw is clipped to the closed outline (`MOUTH_CLIP`); it drew dark triangles past both top corners. Hinge and timeline unchanged.
- `src/engine.js`: `_drawLip` draws `top-lip.webp` on the hinge while the flap faces front, height scaled by cos(theta). Timeline and motion unchanged.
- `src/engine.js`: the card is now clipped to y<=1417 (`ENV_BOTTOM`, the measured bottom edge of the real envelope). Reason: the card box ends ~22 px below the real envelope bottom. The old body/pocket layers hid that tail behind a fake 40 px strip of table that moved with the envelope. With the true silhouette alpha the tail showed as ~4000 pale px at t=2.0-2.6 (old assets: 31). Test `card-tail-hidden-below-envelope` guards it. Motion and timeline are unchanged.

## Checks
| Result | Check | Data |
|---|---|---|
| PASS | card-alpha-matches-ref07-silhouette | `{"size": [598, 670], "max_edge_error_px": 0.0, "opaque_px": 314919}` |
| PASS | card-lower-corners-transparent | `{"left_corner_max_alpha": 0, "right_corner_max_alpha": 0}` |
| PASS | plate-opaque-rgb | `{"mode": "RGB", "size": [941, 1672]}` |
| PASS | plate-no-envelope-pixels | `{"velvet_px": 2338, "footprint_px": 480591, "frac": 0.0049}` |
| PASS | plate-no-seal | `{"seal_disc_detail_plate": 0.351, "seal_disc_detail_02": 22.355, "chroma_plate": 72.8, "chroma_02": 100.4}` |
| PASS | plate-no-rect-seam | `{"border_vs_neighbour_laplacian": 0.471}` |
| PASS | plate-wall-above-envelope-matches-02 | `{"mean_abs_luma": 0.43, "p99": 8.0}` |
| PASS | moving-envelope-body-open-no-leaf-pixels | `{"leaf_hue_px": 0, "opaque_px": 474158}` |
| PASS | moving-front-pocket-no-leaf-pixels | `{"leaf_hue_px": 0, "opaque_px": 439951}` |
| PASS | moving-envelope-body-open-foliage-replaced | `{"overlap_px": 15848, "still_keyframe_pixels": 606}` |
| PASS | moving-front-pocket-foliage-replaced | `{"overlap_px": 15848, "still_keyframe_pixels": 606}` |
| PASS | plants-identical-to-plate-where-opaque | `{"opaque_px": 68550, "mismatches": 0}` |
| PASS | plants-only-foliage | `{"non_foliage_alpha_px": 0}` |
| PASS | body-no-interior-alpha-hole | `{"hole_px": 0}` |
| PASS | pocket-no-interior-alpha-hole | `{"hole_px": 0}` |
| PASS | front-pocket-source-covers-dynamic-mouth | `{"scene_y": [890, 936, 1158], "centerline_alpha": [255, 255, 255]}` |
| PASS | mask-envelope-body-open-no-islands | `{"islands": 0}` |
| PASS | mask-envelope-body-open-convex-no-notch | `{"notch_px": 0}` |
| PASS | mask-front-pocket-no-islands | `{"islands": 0}` |
| PASS | mask-flap-front-no-islands | `{"islands": 0}` |
| PASS | mask-flap-front-convex-no-notch | `{"notch_px": 0}` |
| PASS | mask-flap-back-no-islands | `{"islands": 0}` |
| PASS | mask-flap-back-convex-no-notch | `{"notch_px": 0}` |
| PASS | mask-body-matches-silhouette-quad | `{"xor_px": 1380, "quad_px": 469337}` |
| PASS | body-bottom-edge-is-velvet | `{"near_black_frac": 0.0, "px": 4320}` |
| PASS | engine-no-page-errors | `{"errors": []}` |
| PASS | card-exposure-centerline-matches-05 | `{"ref_bounds_y_count": [802, 884, 58], "engine_bounds_y_count": [805, 889, 73], "start_error_px": 3, "end_error_px": 5, "pixel_count_ratio": 1.259, "note": "pixel-count ratio is diagnostic only; paper texture/contrast differs between keyframes"}` |
| PASS | card-exposure-centerline-matches-06 | `{"ref_bounds_y_count": [676, 936, 162], "engine_bounds_y_count": [679, 935, 168], "start_error_px": 3, "end_error_px": 1, "pixel_count_ratio": 1.037, "note": "pixel-count ratio is diagnostic only; paper texture/contrast differs between keyframes"}` |
| PASS | card-exposure-centerline-matches-07 | `{"ref_bounds_y_count": [563, 1162, 493], "engine_bounds_y_count": [563, 1155, 486], "start_error_px": 0, "end_error_px": 7, "pixel_count_ratio": 0.986, "note": "pixel-count ratio is diagnostic only; paper texture/contrast differs between keyframes"}` |
| PASS | initial-envelope-pose-matches-01 | `{"max_abs_corner_coordinate_px": 0.49, "corner_deltas": [[0.05, 0.09], [0.13, -0.01], [-0.31, -0.34], [-0.49, 0.35]]}` |
| PASS | initial-seal-matches-01 | `{"center_delta_px": [0.21, 0.04], "center_error_px": 0.21, "gold_area_ratio": 1.029}` |
| PASS | plate-only-vs-02-outside-envelope | `{"mean_abs_luma": 0.03, "p99": 0.0, "gains": [1.0, 1.0, 1.0]}` |
| PASS | plate-only-edge-corr-vs-02 | `{"edge_corr": 1.0}` |
| PASS | settled-frame-vs-02-outside | `{"mean_abs_luma": 0.03}` |
| PASS | settled-frame-vs-02-envelope-interior | `{"mean_abs_luma": 6.0, "note": "keyframe-to-keyframe baseline is 5.7..13.2"}` |
| PASS | settled-top-edge-matches-02 | `{"median_px": 1.0, "p95_px": 2.0}` |
| PASS | settled-right-edge-matches-02 | `{"bands": 10, "max_abs_px": 0.89, "median_px": -0.56, "tol_px": 3.0, "control_shift7_max_abs_px": 7.93, "deltas": [-0.89, -0.88, -0.74, -0.54, -0.59, -0.57, -0.33, -0.28, -0.15, 0.22]}` |
| PASS | foliage-static-during-settle | `{"mean_abs_luma": 0.0, "px": 66354}` |
| PASS | background-static-during-settle | `{"mean_abs_luma": 0.0}` |
| PASS | card-tail-hidden-below-envelope | `{"pale_px_by_t": {"2.0": 30, "2.2": 30, "2.4": 30, "2.6": 30}, "baseline_old_assets": 31}` |
| PASS | inner-mouth-inside-silhouette | `{"stray_px_by_t": {"0.78": 0, "1.9": 0, "2.4": 0}}` |
