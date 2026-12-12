# B2-CP1B3 — Consolidated geometry diagnosis

Repository `kannaryukkei/amplop-undangan-dina-yovi`, branch `b2/card-envelope-geometry`, evidence base `263e05860bd002b3c684860f5d21fecb231a7d6c`.
Diagnosis only. Nothing under `src/`, `assets/`, `reference/`, `qa/` or `.github/` was changed; `git diff d50b28c..263e058` over `src assets reference qa` is empty. Production was not accessed.
Companion: `CP1B3_CORRECTION_SPECIFICATION.md`.

## 0. Conclusions

1. **One defect is confirmed and visible at normal (1x) scale at the Ref07 hold: the card tip.** The engine shows a flat-bottomed trapezoid ending at y≈1155–1157; Ref07 shows a rounded tip reaching y≈1162–1164. Below the engine tip there is a dark crescent and then a second rim line.
2. **The tip has three coupled parts:** card alpha (ends 1156.5), pocket runtime clip (apex 1157), and the notch baked into the pocket texture (rim down to ≈1177). Fixing the first alone changes nothing visible, because the pocket is drawn over the card.
3. **Existing QA cannot see it and partly encodes it.** The Ref07 contour gate samples no column between 420 and 500. Two centreline gates expect the apex at 1156.75.
4. **The card asset has a baked V**, which conflicts with the complete-rectangle rule (`CLAUDE_START_HERE.md` item 5). B1 did this on purpose and QA asserts it. This is an owner decision, not an accident to repair silently.
5. Everything else is latent, minor, not visible, or not yet attributable to a cause.

## 1. Classification and confidence

| Class | Meaning |
|---|---|
| **VERIFIED DEFECT** | Measured, cause identified, and visible in the composite |
| **VERIFIED, LATENT** | Measured, cause identified, not visible today |
| **RULE CONFLICT** | Matches the B1 implementation but contradicts a written project rule |
| **OBSERVED DEVIATION** | Differs from a reference; cause, magnitude or importance not established |
| **NO DEFECT** | Checked, nothing to correct |

A nonzero pixel difference alone never qualifies as a defect. Noise floor at t=7.15: the card face differs from Ref07 by 0 (mean and max), while the pocket face differs by mean 17.98, p95 39. Pocket-region differences of that size are ordinary texture mismatch.

## 2. Evidence reviewed

| Source | How it was checked in CP1B3 |
|---|---|
| CP1A: `card_asset/CARD_ASSET_FORENSIC.md`, 6 JSON | Report and all six JSON read. The CP1A scripts are not in the repository, so these numbers cannot be re-run from it. |
| CP1B1 inventory, CP1B2A report | Read |
| `envelope_pixel_measurements.json`, `notch_reference_measurements.json` | Summary fields and the Ref07 tip boundary points read; traces not re-derived |
| CP1B2B run `48994500052`: `RUN_STATUS`, positive controls (16/16), console report, summary, alignment, edge JSON | Read; card/pocket gap statistics recomputed from the per-column arrays. Actions run page not checked. |
| `visual_region_measurements.json` | Read in full; re-running `measure_visual_regions.py` on a scratch copy gave a **byte-identical** file |
| Visual review | t=7.15 composite vs Ref07 (1x; tip 8x; shoulders 6x; flap peak 3x); flap tip at t=2.40 vs Ref04 and t=2.72 vs Ref05 (≈6x) |
| `src/engine.js`, `qa/b1_checks.py`, `qa/b1_c3.py`, `qa/b1-results.json` | Relevant functions and gates read |

PNG crops from this session are not committed; the two CP1B3 scripts regenerate them (the comparison sheets were simple side-by-side pastes of those outputs).

## 3. Card geometry

| ID | Finding | Class | Confidence |
|---|---|---|---|
| C1 | **Baked V.** `invitation-card-rect.webp` (684x598) is 21.9 % transparent; left shoulder at scene y=877, right at 886, diagonals ≈40.6° / 42.6°. There are no card pixels under the pocket. Generator: `prepare_assets_b1.py::rebuild_card_from_ref07`. | RULE CONFLICT | High |
| C2 | **Flat apex.** The crop stops at scene row 1157, so 48 columns (x 451–498) end flat at y=1156. Ref07 paper continues to 1162–1164. | VERIFIED DEFECT (part of §6) | High |
| C3 | **Black under alpha=0.** The artwork cache forces alpha 255 over pixels whose RGB the canvas has already zeroed; registration shift (dy to −8.08 px) drags black into the V edge band (3,501 px at t=6.38). 0 px visible at t=4.4–6.8. A few native dark px are visible at t=2.4 (14) and t=7.15 (59, mostly the top rows of C4). | VERIFIED, LATENT | High mechanism; 9 sampled times |
| C4 | **Crop fringe.** Top rows 0–1 are dark background inside alpha=255; a 1–5 px background wedge runs down the left edge. At the hold these pixels are Ref07's own, so they match the reference there. Visibility while the card moves is not established. | OBSERVED DEVIATION (asset purity) | High measurement; low impact |
| C5 | **Shadow pass draws the card image** at (+2,+3). At t=7.15 it changes 1,206 px (718 by >8 levels), including a 2 px strip at x=804–805 seen at 6x as a translucent edge. | OBSERVED DEVIATION (low) | Medium |
| C6 | Card face at t=7.15, x300–500 / y700–800: identical to Ref07 (max 0). Card horizontal extent gate passes. | NO DEFECT | High |

## 4. Pocket runtime clip (`_drawPocket`)

- The V exists only as a clip polygon. The pocket asset has no V in its alpha.
- From t=2.04 to 7.15 the polygon is the 29-vertex `target`; its apex is near-flat: (460,1157) (480,1156) (500,1155). It does not follow Ref07's rounded tip.
- Clip path and painted edge agree: p95 0.026 px for every frame t=2.04–7.20. At t=1.90: 0.114 px.
- t=1.92: the clip rises above the pocket bitmap top (y<850) in 24 sampled columns, which cannot be painted. A measurement-domain effect, not a defect.
- Apex y steps 1153.05 (t=1.90) → 1128.47 (t=1.92) → 1156.98 (t=2.04). Composites at 1.90, 1.92, 1.96, 2.00, 2.04 showed no discontinuity (closed flap covers it). **NO DEFECT** at the sampled instants; intermediate frames not sampled.
- The Ref06 pocket branch and `REF06_POCKET_PROFILE` path are unreachable since C7 (read from code, not instrumented). Maintenance note, no visual effect.

## 5. Baked notch in the pocket and body textures

| Measure (scene px) | x, y of lowest point |
|---|---|
| Baked notch in `front-pocket` / `envelope-body-open` (identical over 142 columns) | (470, 1177.58) |
| Ref04 / Ref05 / Ref06 notch | 1177.48 / 1176.56 / 1175.72 |
| Ref07 notch | (473.5, 1166.08) |

- The texture comes from Ref04 and matches Ref04–06. Ref07 shows the rim about 11.5 px higher, hugging the card tip.
- At t=7.15 the engine shows the baked rim as a separate arc ≈20 px below the clip apex, with dark notch interior between. **Visible at 1x.** VERIFIED DEFECT against Ref07; the same pixels are correct against Ref04–06.
- The Ref07-to-Ref04 notch registration has low confidence (NCC 0.5531); use Ref07's own coordinates.
- A static texture cannot match both positions.

## 6. The Ref07 tip (card, clip and notch together)

Four distinct features; do not merge them.

| Feature | Lowest y near the centre |
|---|---|
| Card alpha bottom | 1156.50 (flat) |
| Pocket clip apex | 1156.98 at x=460 (1157 at x=460, sloping to 1155 at x=500) |
| Ref07 card paper | 1164 (CP1B2A/CP1B2B, x=465–483); 1162 at x=465 by the QA cream test |
| Ref07 rounded-tip circle | centre (474.15, 1118.59), r=45.16, rms 0.32 |
| Baked texture rim | 1177.58 |

- Engine minus Ref07: −9 to −8 px at x=465–483 (CP1B2B), −8 px at x=470–480 (CP1B3), −8 at x=470 (CP1A). Three independent methods agree.
- The deficit grows towards the tip (−2 → −6 → −8), so it is a local truncation, not a global offset.
- Both the card (1156.5) and the clip (1157) stop short. Visible paper is the higher of the two, so **both must move**.

**VERIFIED DEFECT. Visible at 1x. High confidence** (±1–2 px on the exact reference boundary).

## 7. Card/pocket alignment

Gap = pocket edge y − card bottom y; positive is exposed. Recomputed from run `48994500052`.

| t | x=440–510 median (max) | Columns with gap >1 px |
|---|---|---|
| 1.92 | −302.7 (−288.4) | 0 |
| 2.04–2.40 | −261.6 (−260.0) | 0 |
| 2.72 / 3.55 / 4.40 | −231.8 / −212.7 / −157.5 | 0 |
| 6.38 / 6.80 | −114.2 / −43.3 | 0 |
| 7.14 = 7.15 = 7.20 | −0.88 (+0.50) | 33 full-resolution columns (stored samples x=124–156, 784–796), max 3.64 px |

- **Correction to the record:** the 1417.0 lowest card-bottom at t=1.92–2.40 is the engine's `ENV_BOTTOM` clip, not a card edge (the card's own apex would be near y≈1440). Those gaps remain lower bounds; the sign is valid. `B2_PROGRESS.md` section "CP1B2B2B … G" presents them as full-height values. From t=2.72 the values are real card edges.
- **The exposed corner gaps are not see-through.** Those points lie below the inner-mouth triangle, so what shows is the body texture, and body RGB is identical to pocket RGB wherever the pocket is opaque (CP1B2A). Inference from code and asset data; consistent with the visual review. NO DEFECT for the gap itself; the appearance there is covered in §9.

## 8. Envelope body and outer rims (t=7.15)

| Region | Measurement | Class |
|---|---|---|
| Left outer rim, y 860–1080 | Engine step 1–6 px right of Ref07 (median 3); gradients strong | OBSERVED DEVIATION; visibility not assessed. Low–medium confidence |
| Right outer rim | Median −4, range −23..+3; gradients weak (engine 5–17 beyond y=860) | Inconclusive: detector follows texture |
| Body bottom, x 570–840 | Strongest-step difference median 8.5, range −13..+22; box mean 27.85, p95 95 | Inconclusive: texture-dependent. The luma profile at x=650 differs (engine brightens later), so it merits a visual check |
| Right V edge, x 745–795 | −2..0 px | NO DEFECT |

## 9. Shoulders and side wings (t=7.15)

- **Left:** Ref07's pocket diagonal continues up and left to a wing tip; the engine shows a dark vertical block with a flat top near y≈877 and a short red tick. Box differences (mean 12.5–12.9) are **below** the pocket-face noise floor, so the metric does not prove it; the shape difference is seen at 6x and faintly at 1x. OBSERVED DEVIATION. Cause not isolated (texture wing shape, clip start at (80,850)–(120,877), or silhouette).
- **Right:** Ref07's diagonal rises to about (825,862); the engine's ends against the card edge, with the C5 translucent strip beside it. OBSERVED DEVIATION. Cause not isolated.
- **Lip highlight:** Ref07 has a light rim where card meets pocket along the diagonals; the engine has a dark line. Visible at 1x, subtle. OBSERVED DEVIATION; not measured.

## 10. Flap tip

- **Rim highlight missing.** Ref04 and Ref05 show a bright pink rim along the open flap tip; the engine tip is a flat dark edge. At t=7.15 the engine flap is also darker and flatter than Ref07. OBSERVED DEVIATION, clearly seen at 3–6x; 1x importance is the owner's call. This is a material/lighting difference; the flap contour gates cover its shape.
- Box differences at the tip (mean 10.7 at t=2.40, 14.4 at t=2.72, max ≈200) are consistent with the missing rim.
- **Tan sliver (hypothesis H5):** not visible at the flap tip in the t=2.40, 2.72 and 7.15 views. NO DEFECT at those times. The warm-pixel counts (27 from t=2.72) come from a box that includes tan wall background and are not evidence of a sliver.

## 11. Rendering artifacts

| Artifact | Status |
|---|---|
| C3 black under alpha=0 | Latent; becomes relevant if the clip or card edge moves |
| C5 shadow-image ghost | Low; faint strip at the right card edge |
| Dark outline on the card's V edges with pocket off (t=6.80–7.15) | Seen in probe diagnostics only; C3 or C5, not isolated |
| AA row (alpha 128) on the V | Expected |

## 12. Timeline states

| t | State | Geometry findings |
|---|---|---|
| 0–0.78 | Settle (mesh of `sample(0)`) | Not audited for geometry |
| 1.90 | Closed flap, card not drawn | None |
| 1.92–2.04 | C7 recession to the V | Apex step hidden by the flap |
| 2.04–2.40 | V held, card deep under pocket | Visible tip = **pocket clip** (flat apex applies here too); flap rim highlight (§10) |
| 2.72–4.40 | Extraction | Same visible tip; C3 latent |
| 6.38 | Ref06 time | Same; C3 peak (hidden). The flat Ref06 bottom is intentionally not reproduced (owner Option A) |
| 6.80 | Card rising | Card still 43 px under the pocket |
| 7.14–7.20 | Ref07 hold, static | §6, §7, §9 |
| 8.05–10.8 | Push-in to Ref08 | **Not audited.** The pocket edge blends from `target` to `REF08_POCKET_PROFILE`, so a `target` change also affects the blend frames |

The C7 decision stands: **keep the V until Ref07**. Nothing here argues for restoring the Ref06 flat bottom.

## 13. QA blind spots

- `card-pocket-edge-matches-ref07-profile` samples x = …400, 420, 500, 540…; the defect lies between.
- `card-exposure-centerline-matches-07` passes with end error 7 px against a tolerance of 8 (Ref07 1162, engine 1155).
- `card-exposure-centerline-matches-05` and the mid-extraction centreline gate use `C7_V_APEX_BOTTOM` / 1156.75, described as the Ref07 bottom; direct reads of Ref07 give 1162–1164.

A green 89/89 therefore does not contradict §6.

## 14. Unresolved

1. Which rim position the hold should use, given that Ref04–06 and Ref07 disagree by ~10 px.
2. Causes of the shoulder/wing and lip-highlight differences.
3. Visibility of the C4 fringe during extraction and of the left-rim offset.
4. Body-bottom edge: needs a visual, not gradient-based, check.
5. Push-in (t>8.05), settle phase, and frames between the sampled times.
6. Content of the hidden RGB under alpha=0 and the right-edge darkening (CP1A 2a, 2c).
7. Browser coverage: all runtime evidence is Chromium at 941x1672, DPR 1.
