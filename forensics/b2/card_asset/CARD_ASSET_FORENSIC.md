# B2-CP1A — Card asset forensic report (diagnosis only)

Repo `kannaryukkei/amplop-undangan-dina-yovi`, branch `b2/card-envelope-geometry`, parent state: CP0 `f4c7cc5` on B1 `d50b28c`.
Nothing under `src/`, `assets/`, `reference/` or `qa/` was modified. Production repository not accessed.

## 0. State verification
- Remote `b2/card-envelope-geometry` = `f4c7cc5` (CP0) at start; `git ls-remote`: B1 `d50b28c`, `main` `adc7039` unchanged.
- No CP1 findings had been committed; the previous session's local working copy did not exist in this environment (fresh anonymous clone, clean tree). The four leads were therefore re-derived from scratch.
- Engine: `src/engine.js` sha256 `c7a8de08ce7a4935b947a734568062ff5036c0737a7bc9fc2174040dfd39fe76`. Browser: Chromium via the repo's `qa/_browser.py`, 941x1672 canvas, real engine.

## 1. Asset identity and provenance
| Item | Value |
|---|---|
| Path | `assets/invitation-card-rect.webp` |
| Format | lossless WebP, RGBA, 1 frame, 302,272 bytes, sha256 `5e3851bb915bb9fe6a03e9700696fe4d12c5ed9b1be091c83933cd4f7c2b4214` |
| Size | 684 x 598 (`BOX.card` in `src/engine.js` line 4: x=120, y=560, w=684, h=598) |
| Origin | **Generated, not an original source.** `prepare_assets_b1.py::rebuild_card_from_ref07` crops `reference/07.webp` at (120,560,804,1158), keeps the largest connected component of a colour test `r>150,g>125,b>90,g-b>10` (3x3 closing), takes the lowest paper pixel per column, median-filters it (size 31), and sets `alpha = clip(edge + .5 - row)`. Only the bottom edge is matted; top/left/right are the raw crop border. |
| History | `adc7039` (R5 import): 670x598, fully opaque (0 transparent px). `48d797f`: 670x598 with alpha (85,741 transparent px). `1a9ed5e` (current): 684x598 ("Fix B1 invitation card crop width"), 89,543 transparent px. |

Because the card is a crop of the final keyframe, what the asset shows below the V is **whatever occluded the card in ref07** (pocket velvet), not card paper. The V is an occlusion boundary baked into alpha, not a physical card edge.

## 2. Alpha-channel statistics (`asset_measurements.json`)
| Alpha | Pixels | Share |
|---|---|---|
| 0 | 89,543 | 21.891 % |
| 128 | 684 | 0.167 % (exactly one AA row, the V edge) |
| 255 | 318,805 | 77.941 % |

Opaque bbox (alpha>127), inclusive: x 0-683, y 0-596 (bitmap has rows to 597). Rows 0-317 are fully opaque. One connected component, 0 interior holes.

## 3. Measured silhouette
- Lower edge (last alpha>=128 row per column): left shoulder y=317 (cols 0-7 flat), right col 683 y=326 (V shoulders are 9 px asymmetric, scene y 877 vs 886).
- Left diagonal fit (cols 20-300): slope 0.856 (40.56 deg), rms 0.42 px, max residual 1.85 px. Right diagonal (cols 380-660): slope -0.918 (42.56 deg), rms 0.83 px, max residual 4.25 px.
- Sharp-V intersection of the two fits: (358.9, 618.4), i.e. **below the bitmap** (last row 597). The bitmap therefore ends the V in a flat cut: 48 columns (crop x 331-378, scene x 451-498) share edge row 596 (scene y 1156).
- Edge vs an independent re-derivation of the ref07 paper edge: identical except 10 columns (0-5 and 682-683 at the bitmap corners); the median filter does not move the diagonals more than 2 px.

## 4. Rendering path (code locations, `src/engine.js`)
- Constants: `BOX.card` line 4; `CARD_PIVOT_X=335`, `CARD_PIVOT_Y=299` line 3; `TIMELINE.cardExtract=[1.92,6.38]` line 23.
- Load: `preload()` line 99, key `card` = `invitation-card-rect.webp`.
- `_buildCardArtworkCache()` line 137: draws the asset into an RGB canvas, then **forces alpha=255 on every pixel**.
- `_registeredCardArtwork()` line 138: shifts that RGB canvas by the registration (dx,dy), replicates border rows/cols, then `destination-in` masks it with the original asset alpha.
- `_drawCard()` line 139: translate to (120+pivot+pose+frame, 560+cardOffset+pivot), rotate (cardTilt+pose.rotation), scale (scaleX = cardScale*pose*frame; scaleY = lerp(.975,1,progress)*pose*frame); shadow pass = `ctx.drawImage(asset, 2, 3, 684, 598)` at globalAlpha `cardShadow` with shadowBlur 18, offsetY 12, colour rgba(18,5,7,.82); then `drawImage(artwork,0,0,684,598)`.
- Draw order, `_drawEnvelopeLayers()` lines 203-214: body, innerMouth (MOUTH_CLIP), flap if flap>=.52, **card** (clipped to y<=ENV_BOTTOM=1417), pocket, flap/lip/seal.
- Sampled engine state (real `sample(t)`): t=2.4 offset 284, shadow .121, registration weight 0; t=4.4 weight .505, dy -4.08; t=6.0 weight .992, dy -8.02; t=6.38 weight 1, dx +1.75, dy -8.08, rotation -0.0087 rad, scaleX .984; t=6.8 weight .415, dy -3.36; t=7.15 weight 0, identity (card at 120,560, 1:1, shadow .34).

## 5. Lead-by-lead verdicts

### Lead 1 — V-shaped cutout in the card image: **VERIFIED DEFECT** (against project rules); intentional in B1
Evidence: section 2-3 numbers; `card_only_t7.15.png` render. Project rules say the card is a complete rectangle and the V comes only from pocket occlusion (`PROJECT_RULES.md` item 8; `CLAUDE_START_HERE.md` item 5). B1 did the opposite on purpose: the generator docstring says so, and two B1 QA gates assert it (`card-alpha-matches-ref07-silhouette`, `card-lower-corners-transparent`, `qa/b1_checks.py` ~lines 131-155). So this is a conflict between rules and an approved B1 implementation, not an accident. Consequence that matters for B2: there are **no card pixels below the V**, so any pocket change that opens the mouth by even 1-2 px exposes transparency (dark inner mouth) instead of paper.

### Lead 2 — baked envelope/background pixels: **split into four findings**
- 2a. Hidden RGB under alpha=0: 89,543 px retained in the file (358 unique colours, mean (172.8,101.0,81.9); 54.3 % pass a paper-colour test), written with `exact=False`. **REQUIRES MORE EVIDENCE** (content unexplained). It cannot be used by the engine regardless (see 2b).
- 2b. **VERIFIED DEFECT, latent** — engine feeds black. `_cardArtworkRgb` under alpha=0 is (0,0,0) with alpha 255 on all 89,543 px (page measurement; canvas premultiplication discards the hidden RGB). With registration dy=-8.08 at t=6.38 the artwork slides up and the mask stays fixed, so up to 9 px of black enter the V band: 3,501 near-black px (lum<10) at t=6.38, 3,358 at t=6.0, 2,005 at t=5.0, 899 at t=4.4; at t=7.15 (weight 0) only 59 native dark px. Counterfactual (in-memory edge replication of the last opaque pixel down each column, no repo change): 0 black px at t=4.4-6.8. **Visibility: 0 of those px are visible in the composite at any of t=4.4-6.8** (the pocket covers them), so B1 frames show nothing today; it becomes visible if B2 moves the pocket edge or the card relative to it.
- 2c. **VERIFIED DEFECT, minor** — baked background inside alpha=255 on the unmatted edges. Top rows 0-1 mean luma 65.9/69.8 (min 8.7/7.5), row 2 transitional 142.2, paper from row 3 (>=190); 43 near-black px sit in y<566 and are visible at t=7.15. Left: bright card-edge rim at x=1 (row 20) to x=5 (row 300), i.e. a 1-5 px wedge of ref07 background (wall above y~720, dark envelope below), ~1,085 px, because ref07's left edge leans 0.754 deg while the crop is axis-aligned. Right: cols 680-683 darken 155.7 to 137.3 luma; ref07 has its own edge dip at x~801-803 and then flat wall (luma ~143) to x~821, so the crop limit (804) sits on the card edge. **REQUIRES MORE EVIDENCE** whether that darkening is paper-edge shading or background.
- 2d. **NO DEFECT FOUND** — burgundy envelope baked inside the opaque area near the V: 131 of 4,104 px (3.2 %) in the 6-row band above the edge fail the paper test (lace/shading level).

### Lead 3 — faint offset ghost edge along the side: **asset: NO DEFECT FOUND; engine shadow copy: POSSIBLE DEFECT (low)**
- The asset has no duplicated contour. The left side shows a dark band (cols 0-2) then a bright rim (col 4-5): this is identical in ref07 itself (`side_edges_8x_*.png`), i.e. the photographed card edge plus 1-5 px of background (2c), not a second edge.
- A real offset exists in the engine: the shadow pass paints the **card image itself**, translucent, at (+2,+3) under the main card (`_drawCard`). Only the parts outside the main silhouette show: a 2-px strip on the right (x=804-805) and a 3-px band below the V edge. Measured at t=7.15 by in-page interception of that one `drawImage` (identity transform): 1,206 composite px change (972 by >3 levels, 718 by >8, max 59), bbox x122-805, y563-1156; right strip x=804/805 changes from (133.9,99.0,69.2)/(136.6,101.2,70.5) to (141.8,104.6,71.7)/(144.3,107.0,74.3), about +8 levels. Low magnitude; not t=6.38 (hook invalid for non-identity transforms, excluded).
- ref07's flat beige strip right of the card is wall; the B1 "pale cream strips" note was not audited here.

### Lead 4 — gap between card bottom and the envelope's rounded notch: **VERIFIED at the card/asset side (apex); pocket-side share undetermined**
In ref07 the card/pocket boundary at the apex is a smooth rounded notch reaching y~1163 at x~470 (paper rows to 1162, lip highlight at 1163). The asset ends that region in a straight flat cut at y=1156 because the crop stops at ref07 row 1157. Missing strictly-paper-coloured ref07 pixels below the asset edge: 174 px, max depth 7 px (crop x=350 / scene x=470), 32 columns with >=2 px (crop x 336-374, scene x 456-494). In the engine at t=7.15, last paper row vs ref07: x=440 0 px, 451 -3, 460 -3, 470 -8, 480 -7, 490 -6, 500 -1 (`render_measurements_d.json`; region mean abs diff 27.3, 606 of 1,952 px differ by >24). The 8 px band above the V edge is 90 % visible at t=7.15 (9,825 of 10,944 px), so the pocket edge coincides with the card edge on the diagonals but not at the apex flat. Whether the pocket's own notch is also off against ref07 is CP1B.

## 6. Separation of causes
| Class | Findings |
|---|---|
| Asset-level | F1 V alpha, F2 apex truncation, 2c fringe, 2a hidden RGB |
| Rendering/compositing | 2b black artwork bleed (artwork cache + registration shift), shadow-image copy at (+2,+3) |
| Perspective/scaling | ref07 left-edge lean 0.754 deg baked into an axis-aligned crop (explains the left wedge); no engine scaling at the final pose (1:1) |
| Expected design | 1-px AA only on V edge; V shoulder asymmetry 317/326 (from ref07); deckled paper edge |

## 7. Root-cause hypotheses
1. The card was extracted from a frame where the pocket occluded it, then the occlusion line was promoted to alpha (high). This single decision causes: no paper under the pocket, the baked V, and the black-hidden-RGB path.
2. The crop window (y1=1158, h=598 hard-coded in `BOX.card`, pivot 299) predates the discovery that the notch is deeper than 598 px (high; apex flat cut = bitmap bottom).
3. Black bleed exists since the registration shift was added over a masked asset; it is masked by the pocket only by coincidence of current geometry (medium-high).
4. Fringes come from an axis-aligned crop of a slightly sheared/leaning, deckled card plus alpha only on the bottom (high).

## 8. Minimal correction options (not implemented)
- A. Rendering-only: in `_buildCardArtworkCache` replace hidden RGB by edge replication before alpha is forced; draw the shadow from a silhouette instead of a translucent image copy. No asset change; removes 2b and the ghost strip; B1 gates unaffected.
- B. Rule-conforming asset: fill the region under the pocket with paper continuation and restore a rectangular alpha, so the V comes only from the pocket (needs the pocket edge to match ref07 exactly, CP1B dependency; invented paper is by construction never visible; B1 gates `card-alpha-matches-ref07-silhouette` / `card-lower-corners-transparent` must be retargeted on the B2 branch only).
- C. Apex-only: extend the crop to cover the notch (needs bitmap height >= ~606, so `BOX.card.h` and `CARD_PIVOT_Y` change) and follow the rounded boundary instead of the linear V; smallest asset-side fix for the gap, but it keeps the baked V.
- D. Edge matting: alpha the top 2 rows and the 1-5 px left wedge along the measured rim; keep the deckled paper edge. Needs a right-edge decision first.
Recommended order for CP2 prototypes: A (zero visual change, removes latent risk), then B vs C decided after CP1B measures the pocket edge.

## 9. Remaining uncertainties
- Visibility of the black bleed was sampled at t=2.4, 3.0, 4.4, 5.0, 6.0, 6.38, 6.8, 7.0, 7.15 only; visibility criterion is composite==card-only within 8 levels.
- Content of the hidden RGB (2a) and right-edge darkening (2c) are unresolved.
- Ghost-copy impact measured only at t=7.15; the `edge_px_visible_in_composite` metric under-counts the AA row (caveat stored in `render_measurements_c.json`); the band and apex-row comparisons are the reliable ones.
- Paper test is colour-threshold based; the lip highlight at ref07 y=1163 may belong to the pocket rather than the card (depth 6 vs 7 px).
- t=10.8 (camera push-in) not audited.

## 10. Evidence index and reproduction
Files in this folder: `asset_measurements.json`, `asset_measurements_b.json`, `render_measurements.json`, `render_measurements_b.json`, `render_measurements_c.json`, `render_measurements_d.json`; scripts `analyze_card_asset.py`, `analyze_card_asset_b.py`, `render_card_probe.py`, `render_card_probe_b.py`, `render_card_probe_c.py`, `render_card_probe_d.py`, `make_crops.py`.
PNG crops were generated locally and are not committed (the push channel accepts text only); `make_crops.py` regenerates `side_edges_8x_*`, `ref07_apex_asset_edge_overlay_8x`, `apex_t7.15_engine_top_vs_ref07_bottom_8x`, `t6.38_composite_region_6x`; probes B/C also write bleed and ghost crops.
Run from repo root: `PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers python3 forensics/b2/card_asset/<script>.py` (render probes need Chromium; analysis scripts need numpy, scipy, Pillow). Previous asset versions: `git show adc7039:assets/invitation-card-rect.webp` (and `48d797f`, `1a9ed5e`).

## 11. Correction appended in CP1B1 (2026-12-12) — the analysis scripts are not in the remote checkpoint
Sections 10 and the progress-log entry refer to Python scripts. Verified independently at remote `625b37851ec351d2f51d6260fdc69c6641e577b4`: `forensics/b2/card_asset/` contains exactly this report and the six JSON files listed in section 10. **None of the `.py` scripts named in section 10 (`analyze_card_asset.py`, `analyze_card_asset_b.py`, `render_card_probe.py`, `_b`, `_c`, `_d`, `make_crops.py`) exists in the remote branch.** The measurements in this report are therefore NOT reproducible from the remote branch, and the "Run from repo root" command in section 10 cannot be run from it. The JSON files and this report are the only durable record of CP1A. All measurements and findings above are unchanged; no replacement script contents were invented.
