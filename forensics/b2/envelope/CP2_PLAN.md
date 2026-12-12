# CP2-1 — Implementation plan (D1 only)

## Render path of the visible tip
Visible paper bottom = the higher of two edges, so both must move:

1. **Card alpha** — `assets/invitation-card-rect.webp` (684x598, scene rows 560..1157; 48 columns x=451..498 end flat at row 1157). Generator: `prepare_assets_b1.py::rebuild_card_from_ref07`. Height is mirrored by `BOX.card.h` in `src/engine.js`.
2. **Pocket clip** — `src/engine.js::_drawPocket`, array `target`; apex (460,1157) (480,1156) (500,1155), drawn over the card.
3. **Baked rim** in `front-pocket` / `envelope-body-open` — D3, **not changed**.

## Measurement (before change, t=7.15, same detector on both images)
Last paper row, x=469..481: Ref07 1163, engine 1155. Ref07 readings at x=448..451 are cut short by the rim line crossing the paper and are not used as targets.

## Change
- **Engine:** replace the three near-flat vertices in `target` with the CP1B3 Ref07 boundary points
  (446,1152) (450,1155) (454,1159) (458,1161) (462,1162) (466,1163) (470,1164) (474,1164) (478,1163) (482,1163) (486,1162) (490,1161) (494,1159) (498,1157) (502,1154), plus (510,1147) on the existing 500→540 segment. All other vertices unchanged.
- **Generator and asset:** crop height 598 → 612. Rows/columns outside the tip window x=440..510 keep the current alpha and RGB. Inside the window the alpha edge follows the new clip boundary with a 1 px tuck under the pocket, so only the clip defines the visible edge. New RGB is real Ref07 paper; rows below the last paper pixel replicate it, so no rim colour is baked into the card.
- **`BOX.card.h`:** 598 → 612. Pivot, x, y, width, timing and shadow code unchanged.

## QA changes
- `qa/b1_*.py`, B1 evidence and result files stay byte-identical. `qa/b2_cp2_checks.py` runs the existing suites on a scratch copy with an explicit list of retargets (each must match exactly once; no tolerance changes):
  V vertex lists (`target_pocket`, `C7_V`), apex constant 1156.75 → new apex at x=465, card size 598 → 612, expected card silhouette at the tip. Further retargets only if a gate fails for a reason traced to D1.
- New gate: paper bottom vs Ref07 every 4 px across x=440..510 at t=7.14/7.15/7.20, tolerance ±2 px (existing `C7_V_TOL`).
- Positive control: the same gate on the pre-change engine and asset (from `b956c04`) must fail.
- Occlusion/continuity: no card pixel below the clip, no gap, no detached paper, no new dark pixels (C3 is measured, not fixed), stability across times, pixel changes confined to a declared tip box, no browser errors or failed requests.
- A B2-scoped read-only CI workflow to run it on this branch.

## Baseline (unmodified `00d5ca0`, local Chromium)
`qa/b1_checks.py` 89 PASS / 0 FAIL. `qa/run_baseline_checks.py` 5/5 tests, 5/5 viewports.

## Expected limitation
The baked rim stays near y≈1177, so a dark crescent of about 13 px remains under the new tip (Ref07 has none). That is D3 and needs an owner decision.
