# B1 Task 7 — t=2.40 Card Exposure / Front-Pocket Diagnosis

**Date:** 2026-12-11  
**Repository:** `kannaryukkei/amplop-undangan-dina-yovi`  
**Branch:** `b1/scene-static-reconstruction`  
**Disposition:** Diagnosis and implementation complete; Task 7 regression suite passes 39/39. Overall B1 visual acceptance remains pending.

## Question

Why does the real-engine render at `t=2.40` expose substantially more invitation card than approved reference `05.webp`, and what is the smallest correction that preserves the later extraction?

## Evidence and provenance

- Visual comparison: Actions run [48581181071](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48581181071), artifact `b1-visual-review-48581181071`, ID `16423130536`.
- Comparison image: `compare/t2.40_card_and_envelope.jpg`; its panels are direct crops from reference 04, reference 05, and the real engine render at t=2.40. The engine was rendered on a 941×1672 canvas using the same canvas basis as B1 QA.
- Capture source commit: `c42bb5f5f9b8a22c681f571841eddb58f5116e90`.
- The relevant assets and generator are unchanged at current HEAD `5fd82e4`: `prepare_assets_b1.py` blob `5362f1e7`, `front-pocket.webp` blob `7f0ad274`, `invitation-card-rect.webp` blob `7e311abf`, and `reference/05.webp` blob `8c54c25b`. The card extraction timeline, `_drawCard` transform, and card-before-pocket draw order are also unchanged by the later t=0-only correction.

## Findings

### 1. Primary root cause: the front-pocket alpha silhouette is V-shaped, while ref05 has a horizontal card-retaining lip

In `prepare_assets_b1.py`, the front-pocket alpha mask is explicitly built from this polygon:

```python
[(80, 850), (466, 1158), (852, 850), (900, 850), (900, 1500), (60, 1500)]
```

It is intersected with the envelope silhouette (`Sa`). Therefore the opaque front-pocket layer begins at y=850 on both sides but its upper edge drops to y=1158 at the center. The card is visible through that V-shaped opening. This is the direct geometric reason the engine reveals a deep triangular section of the card.

Reference 05 instead shows a shallow, approximately horizontal opening: only a narrow rectangular band of the card is visible above the front-pocket lip. The V-shaped boundary in the generated asset is not a match for that pose.

A color-threshold measurement on the labeled comparison crop (caption row excluded; same crop box for both panels) gives an approximate exposed-card vertical span of:
- ref05: rows 445–539 in the crop, approximately **95 px**;
- engine t=2.40: rows 500–808 in the crop, approximately **309 px**.

These are approximate pixel spans from the JPEG evidence crop, not sub-pixel measurements. The engine exposes about **3.25×** the vertical card area in this region. In full-scene coordinates, the corresponding crop spans are approximately y=795–889 for ref05 and y=850–1158 for the engine. This agrees with the generator's V-mask coordinates.

### 2. Secondary issue: the card starts too low relative to ref05

The engine's current card box is `BOX.card={x:120,y:560,w:670,h:598}`. Card extraction begins at t=1.92 and ends at t=6.38.

At t=2.40:
- normalized extraction time = `(2.40 - 1.92) / (6.38 - 1.92) = 0.10762`;
- eased extraction = `easeInOut(0.10762) = 0.004986`;
- `cardOffset = lerp(280, 0, 0.004986) = 278.60 px`;
- nominal card origin y = `560 + 278.60 = 838.60 px` before the small centered scale/rotation transform.

The visible top edge in the engine evidence is roughly 55 px lower than the top edge in ref05. This is secondary to the pocket silhouette, but it should be calibrated after the horizontal lip is corrected. A translation alone cannot solve the discrepancy: moving the card cannot turn the V-shaped reveal into the horizontal strip shown in ref05.

### 3. Draw order is not the primary defect

At t=2.40 the flap is already mostly open (`flap=0.892`, angle approximately `160.56°`). The card is drawn before `front-pocket.webp`, so the pocket is already intended to occlude the lower card. The card is also clipped at the envelope bottom. This order is appropriate; the problem is the shape of the pocket's alpha boundary, not that the card is drawn in front of the pocket.

The extraction easing is also not the main cause. At t=2.40 only about 0.5% of the offset interpolation has elapsed, but accelerating the timeline would not remove the V-shaped opening and could make the reveal even larger.

## Initial proposal (superseded by the implementation record below)

1. Build a card-insert/front-pocket matte whose upper opaque boundary is horizontal across the mouth, calibrated to the straight lip in ref05 (approximately y=890 in the 941×1672 scene). Treat the V fold as surface detail, not as a transparent aperture. Use appropriate velvet pixels for the newly opaque region; do not simply expose the existing interior RGB under a changed alpha mask.
2. Raise the initial card pose by approximately 45–55 px so the card top aligns with ref05 (provisional initial offset around 238 px rather than 280 px). Keep the final offset at 0 so the fully extracted card returns to its existing final position.
3. Re-capture t=2.40 against ref05, then inspect the next extraction keyframe(s), especially ref06 and the full-reveal pose, before accepting the curve or matte. Do not globally retime `cardExtract` or change the t=0 settle correction.

## Scope and status

- This was the initial diagnosis checkpoint; implementation was subsequently authorized and completed in the same isolated B1 branch.
- B1 remains **NOT VISUALLY APPROVED** overall. Automated PASS is supporting evidence only.
- B2 remains out of scope.
- Do not implement the proposed correction until the owner authorizes a separate code/asset change.


## Calibration update — baseline crop measured at full-resolution centerline (2026-12-11)

The earlier 225 px card-offset proposal was provisional. A direct centerline inspection of the 941×1672 comparison at scene x=465 gives:
- Ref05 cream-card pixels: y=802..887 (86 detected pixels).
- Baseline engine t=2.40: y=844..1156 (313 detected pixels).
- The measured card-top displacement is 42 px downward in the baseline render.
- The reference pocket lip at the centerline is y≈890; the card must be occluded immediately below that lip.

The implementation is therefore calibrated to:
- horizontal front-pocket alpha lip at **y=890**;
- card initial offset **238 px** (42 px less than the previous 280 px);
- final card offset remains 0 px.

Two regression checks now guard the new geometry and the rendered exposure: `front-pocket-horizontal-mouth-matches-05` and `card-exposure-centerline-matches-05`. The latter compares the detected card bounds and pixel count in the actual engine render at t=2.40 against ref05. Captures at t=2.40, t=6.38 and t=7.15 are included for visual review.


## Iteration 2 — preserve the card reveal through ref06/ref07 (2026-12-11)

The first horizontal-only alpha mask passed the ref05 card-exposure regression but flattened the pocket opening permanently. Visual review against ref06/ref07 exposed the later-pose regression. The correction is now time-dependent:

- The `front-pocket.webp` source texture carries the full envelope silhouette alpha. This preserves the velvet surface across the complete region without making the mouth geometry permanently transparent.
- The engine clips the pocket using a staged mouth path: original V at the initial pose, horizontal at t=2.40 (ref05), shallow center dip at t=6.38 (ref06), and full V again at t=7.15 (ref07).
- Card offset is staged separately: 238 px initially, 116 px at t=6.38, and 0 px at t=7.15. The final extracted card position is unchanged.

Regression tests now compare centerline card bounds and visible area directly to ref05, ref06, and ref07. The visual-review comparison for t=7.15 must use ref07.


## Final implementation and verification (2026-12-11)

Task 7 is implemented. The first horizontal-only mask iteration was replaced after later-frame review showed that the pocket mouth must morph back toward a V as the card is extracted.

- `prepare_assets_b1.py`: `front-pocket.webp` source alpha now carries the full envelope silhouette, allowing the mouth boundary to be controlled by the renderer instead of baking one fixed opening into the asset.
- `src/engine.js`: `_pocketLip(t)` and `_drawPocket(ctx,t)` animate the pocket boundary through the key poses: original V before reveal; horizontal lip at t=2.40; shallow center dip at t=6.38; V at t=7.15.
- Card vertical offset is staged: 238 px initially, 116 px at t=6.38, 0 px at t=7.15. The final extracted card remains at its original final location.
- `qa/b1_checks.py`: source-alpha guard plus actual-render centerline comparison for 05/06/07. The detector filters isolated color flecks smaller than 10 pixels.

**Final regression metrics (39 B1 checks total):**

| Reference | Reference card bounds | Engine card bounds | Top / bottom error | Pixel-count ratio | Result |
|---|---:|---:|---:|---:|---|
| ref05 / t=2.40 | y=802–884 | y=803–889 | 1 / 5 px | 1.155 | PASS |
| ref06 / t=6.38 | y=676–936 | y=676–935 | 0 / 1 px | 1.056 | PASS |
| ref07 / t=7.15 | y=563–1162 | y=560–1157 | 3 / 5 px | 0.996 | PASS |

- Build and full project pipeline: [Actions run 48611928898](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48611928898) — **SUCCESS**, 39/39 checks.
- Visual comparison: [Actions run 48610528360](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48610528360), artifact ID `16435472455`. Includes ref05/ref06/ref07 comparisons at t=2.40, 6.38 and 7.15.
- Generated evidence and assets: [Actions run 48611928898](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48611928898), artifact ID `16437551067`.
- Implementation commit `37033c81`; QA refinement commit `63b517d1`; generated-asset commit `76026d29`.

**Remaining visual note:** pale cream strips beside the card remain visible near t=7.15 and are tracked separately in `docs/B1_RESULTS.md` (deferred defect). Task 7 has corrected measured card exposure across the three compared poses; it does not approve B1 as a whole.
