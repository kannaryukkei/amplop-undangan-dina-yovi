# B2-CP1B3 — Correction specification

Specification only. **Nothing here is implemented.** Evidence and finding IDs: `CP1B3_CONSOLIDATED_GEOMETRY_DIAGNOSIS.md`.
Ranks: **P0** first and most valuable · **P1** safety prerequisite · **P2** worthwhile, low impact · **HOLD** needs a decision or more evidence · **NO ACTION**.

## 0. Ranking

| Rank | Item | Summary |
|---|---|---|
| **P0** (blocked on D1) | T1 runtime clip rounded apex + T2 card extension (Option C) | One package; neither works alone |
| **P1** | A1 edge replication | Removes latent black before edges move |
| **P2** | A2 silhouette shadow | Removes the faint ghost strip |
| **HOLD** | B complete rectangular card | Owner decision D2; if approved it replaces T2 |
| **HOLD** | N baked notch retouch | Owner decision D3 |
| **HOLD** | D edge matting; K card/pocket corner and wing shape; lip highlight; flap rim highlight; left outer rim; body bottom | Evidence or decision needed |
| **NO ACTION** | See §9 | |

## 1. Owner decisions required before implementation

- **D1 — change the approved V contour at the apex and retarget the gates that pin it.** The project instructions keep B1's V intact unless a specific evidence-backed B2 dependency requires a change. The evidence is diagnosis §6. Without D1, P0 cannot proceed.
- **D2 — complete rectangle or baked V?** `CLAUDE_START_HERE.md` item 5 versus the B1 implementation and its two gates.
- **D3 — at the hold, should the pocket rim move to Ref07's position?** Ref04–06 and Ref07 disagree.

"Retarget" means updating an expected contour or baseline to the newly approved geometry. **No tolerance is loosened and no test is deleted.**

## 2. Gates that constrain the work

| Gate | Pins | Affected by |
|---|---|---|
| G1 `card-alpha-matches-ref07-silhouette` (size 598x684, ±2 px of a crop ending at row 1158) | Card asset | T2, B, D |
| G2 `card-lower-corners-transparent` | Card asset | B |
| G3 `c7-v-contour-held-2.04-7.15` (includes x=465, ±2 px) | Pocket edge | T1 |
| G4 `mid-extraction-pocket-v-held-at-approved-depth` (includes x=465) | Pocket edge | T1 |
| G5 `card-pocket-edge-matches-owner-directed-mid-extraction-profile` (x=128..792 step 8, ±2 px) | Pocket edge at 6.38 | T1 |
| G6 `card-exposure-centerline-matches-05` (expects 1156.75, ±6) | Tip at 2.72 | T1 (a 1162 bottom is 6.25 off: likely fail) |
| G7 `unrelated-regions-unchanged-vs-approved-baseline` | Pixel identity outside named zones at t2.40, 6.38, 7.15, 7.20 | T1, T2, B, A2, N |
| G8 `card-horizontal-extent-matches-ref07` | Top strip and width | B, D |

Also: `C7_V` in `qa/b1_c3.py` and the two copies of `target` in `qa/b1_checks.py` / `_drawPocket` must stay consistent. B2 has **no workflow that runs the B1 suite**; one scoped to B2 is a precondition of any implementation.

## 3. P0 — Rounded tip (T1 + T2)

### T1. Runtime pocket clip apex
- **Target:** `src/engine.js`, `_drawPocket`, the `target` array.
- **Evidence:** clip apex (460,1157)/(480,1156)/(500,1155) against Ref07 tip 1164; deficit 8–9 px by three methods; visible at 1x.
- **Approach:** replace the near-flat segment between x≈450 and x≈500 with vertices taken from the measured Ref07 boundary (`notch_reference_measurements.json`, `references.07.card_envelope_boundary`):
  `(446,1152) (450,1155) (454,1159) (458,1161) (462,1162) (466,1163) (470,1164) (474,1164) (478,1163) (482,1163) (486,1162) (490,1161) (494,1159) (498,1157) (502,1154)`.
  Join to the existing diagonals at about x=440 and x=510 without a kink. Change nothing outside x≈440–510. Leave shoulders, timing, `C1` and the Ref08 profile alone.
- **Dependencies:** D1; must ship with T2; A1 first. The boundary is ±1 px (integer rows), medium confidence.

### T2. Card extension (Option C)
- **Target:** `prepare_assets_b1.py::rebuild_card_from_ref07` (crop `y1`, contour), `assets/invitation-card-rect.webp`, `BOX.card.h` in `src/engine.js`.
- **Evidence:** 48 columns end flat at y=1156 because the crop stops at row 1157; 174 missing paper px, max depth 7 (CP1A).
- **Approach:** extend the crop downwards (suggested crop end y1≥1172, i.e. h≥612, leaving margin below the 1164 tip; the generator's hard-coded 684x598 size check changes with it) and let alpha follow the rounded boundary. Below the tip keep alpha 0 and use edge-replicated RGB. Keep width, `x`, `y`, `CARD_PIVOT_X/Y` unchanged: the pivot is measured from the card's top, so extending the bottom need not move it. `BOX.card.h` must equal the bitmap height, or the art is rescaled.
- **Caution:** the generator's 31-px median filter would flatten a 45 px radius tip; restrict or bypass it across the tip. Check that rows 1158–1164 are paper, not the pocket's lip highlight.

### Package
- **Regression risk:** medium–high. Gates G1, G3–G7 will fail until retargeted; push blend frames (8.05–10.8) shift slightly; asset regeneration must leave every other card pixel byte-identical; `card-tail-hidden-below-envelope` must still pass.
- **Expected limit:** with the baked notch untouched, a dark crescent of roughly 13 px will remain between the new tip (≈1164) and the baked rim (≈1177), down from about 20 px. **This is a prediction.** Prototype it (CP2) and show the owner before committing to it.
- **QA criteria:** (1) new gate sampling every 4 px across x=440–510 at t=7.15 against Ref07, shown to **fail** on the current engine (positive control); (2) clip-vs-pixel p95 < 0.6 px; (3) central gap max ≤1 px exposed; (4) card-asset pixels in rows 0–597 outside the tip columns (crop x 320–390, scene x 440–510) byte-identical to the current asset; (5) no new dark or transparent pixels at t=2.04, 2.72, 4.40, 6.38, 6.80, 7.15; (6) pixel changes confined to a declared tip box.
- **Acceptance:** engine lowest paper within ±2 px of Ref07 across x=465–483; rounded at 1x; no new gap; owner visual approval; all other gates pass unchanged.
- **Rollback:** single commit containing engine, generator, asset and gate retargets; revert it. B1 branch untouched.

## 4. P1 — A1: edge replication of the artwork canvas

- **Target:** `src/engine.js`, `_buildCardArtworkCache`.
- **Evidence:** C3 — 3,501 black px in the V band at t=6.38; an in-memory counterfactual gave 0 (CP1A).
- **Approach:** before forcing alpha to 255, fill each transparent pixel's RGB from the last opaque pixel above it in the same column. Alpha mask and draw order unchanged.
- **Dependencies:** none; do before T1/T2.
- **Regression risk:** low. Weight is 0 at t=2.40 and 7.15, so those frames should be unaffected; t=4.4–6.38 pixels are covered by the pocket.
- **QA:** near-black count in the V band = 0 at t=4.4, 5.0, 6.0, 6.38 with card only (positive control: current code > 0); G7 still passes without retargeting.
- **Acceptance:** zero composite pixel change at the 16 CP1B3 timestamps.
- **Rollback:** revert the one function.

## 5. P2 — A2: silhouette shadow

- **Target:** `src/engine.js`, `_drawCard` shadow pass.
- **Evidence:** C5 — translucent card image at (+2,+3); 1,206 changed px at t=7.15; strip at x=804–805.
- **Approach:** cache a solid silhouette of the card alpha and draw the shadow from it so that only the soft shadow shows, not a copy of the artwork. Keep `cardShadow`, blur 18 and offset.
- **Dependencies:** rebuild the silhouette if T2 changes the asset. Compare against Ref07 first: the current strip may partly stand in for the reference card edge, which extends to x≈805.
- **Regression risk:** medium for its size. It changes t=7.15/7.20 pixels below y=820, outside G7's zone, so **G7 needs a retargeted baseline**; shadow strength may visibly change.
- **QA:** before/after at t=2.04, 4.40, 6.38, 7.15; right strip x=804–805 no longer a copy of card art; shadow still present below the V.
- **Acceptance:** owner sees no loss of depth, and Ref07 error at x=800–810 does not increase.
- **Rollback:** revert the one function.
- Bundle its G7 retarget with P0 to avoid two baseline changes.

## 6. HOLD — B: restore the complete rectangular card

- **Target:** generator, card asset, `BOX.card.h`; G1, G2, G7, G8.
- **Evidence:** C1; `CLAUDE_START_HERE.md` item 5.
- **Approach:** paper across the full rectangle, real Ref07 paper down to the tip, synthetic continuation below; alpha opaque. The visible V then comes only from the pocket clip, and T1 alone defines the tip shape. Height must clear the lowest clip point plus registration shift.
- **For:** satisfies the rule; no card/pocket edge to keep in step; closes corner gaps; removes the cause of C3.
- **Against:** invented paper (never intended to be seen); asset-wide change; retargets G1, G2, G7 and possibly more; every frame where the clip is the only occluder must be verified to leak nothing, including the push-in, settle composite and `ENV_BOTTOM`.
- **QA / acceptance:** pocket-off view shows a full rectangle; no card pixel below the pocket silhouette at any sampled time; composite matches the P0 tip criteria.
- **Rollback:** single-commit revert.
- **Recommendation:** decide D2 **before** building T2, since B makes C's alpha work redundant.

## 7. Other HOLD items

| Item | Target | Evidence | Approach if approved | Dependencies / risk | QA and acceptance | Rollback |
|---|---|---|---|---|---|---|
| **N** baked notch at hold (D3) | `front-pocket.webp` + `envelope-body-open.webp` (or a hold-only rim overlay in `_drawPocket`) | Diagnosis §5; visible second rim | Move the rim toward 1166 from Ref07 pixels, only for the hold if Ref04–06 are to stay | High: two assets, or a time-dependent swap that may pop; G7 | No double rim at 7.15; Ref04/05/06 notch unchanged; no visible transition | Restore both assets / remove overlay |
| **D** edge matting (C4) | Generator, card asset | Fringe measured; matches Ref07 at hold | Matte top 2 rows and left wedge along the measured rim; decide the right edge first | G1, G8 would fail; risks losing the deckle | Show a visible problem during extraction **first** | Restore asset |
| **K** corner alignment and wing shape (independent of P0) | `target` shoulder vertices or pocket/body texture | Diagnosis §7, §9 | Isolate the cause by layer toggling before proposing any vertex | Shoulder vertices are pinned by G3–G5 | A measured, attributable difference above the noise floor | n/a |
| Lip highlight along diagonals | Pocket render | Seen at 1x, unmeasured | Measure Ref07 rim brightness first | Risk of a painted-on look | Owner approval | n/a |
| Flap rim highlight | `flap-back` / `_drawFlap` | Seen against Ref04, 05, 07 | Sample rim colour from references; follow the existing outline | Flap contour gates, G7 | Contour gates unchanged; no halo | Revert |
| Left outer rim (≈3 px) | Body/pocket quad | Gradient measurement only | Overlay check first | Asset regeneration | Visible at 1x | Restore |
| Body bottom | Body/pocket/plate | Inconclusive | Visual check first | — | — | — |

Independent corner alignment as a gap fix is **not** needed: the exposed pixels show the same texture as the pocket (§7 of the diagnosis).

## 8. Suggested order

1. Owner answers D1, D2, D3.
2. Add a B2 QA workflow and the new tip gate; confirm it fails on the current engine.
3. A1 (standalone, zero visual change).
4. CP2 prototypes in isolation: T1+T2, and B+T1 if D2 allows; with and without N. Compare against Ref07 at 1x and 8x.
5. CP3 implements only the approved variant; A2 rides with its baseline update.

## 9. NO ACTION

| Item | Reason |
|---|---|
| Right V edge | −2..0 px |
| Card face | Identical to Ref07 |
| Corner exposed gaps as see-through | Same texture as pocket |
| Clip-vs-pixel agreement | p95 0.026 px |
| Apex step 1.90→1.92, clip above bitmap top | Not visible / not paintable |
| Flap tip tan sliver | Not visible at sampled times |
| Ref06 flat bottom, C7 timing | Owner Option A: **keep the V until Ref07** |
| Unreachable Ref06 pocket code | No visual effect; optional cleanup outside B2 geometry |
