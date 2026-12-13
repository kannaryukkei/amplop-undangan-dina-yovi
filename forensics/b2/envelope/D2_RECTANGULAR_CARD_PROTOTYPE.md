# B2-D2 — Complete rectangular invitation-card prototype

Status: **prototype plan only; no engine, asset, or QA implementation changed yet.**
Branch: `b2/d2-rectangular-card-prototype`
Base: CP2 branch after D1 and CI artifact validation.

## 1. Governing decision

The repository's authoritative rules state:

- `CLAUDE_START_HERE.md` rule 5: the invitation remains a complete rectangular sheet; the visible inverted V is formed only by the foreground pocket occluding the card.
- `PROJECT_RULES.md` rule 8: the invitation stays rectangular; the V silhouette comes only from foreground pocket occlusion.

D2 therefore implements a **full rectangular physical card**. It does not change the approved visible V, its timing, or the envelope design. It restores the physical sheet geometry that the rules already require.

## 2. Strict scope

- Preserve D1 rounded-apex engine geometry, D1 acceptance window, card placement, pivot, scale, registration, timing, and all envelope/pocket geometry.
- Preserve the current card sprite dimensions: **684 × 612**. Do not change `BOX.card`, `CARD_PIVOT_X/Y`, offsets, or the card's top/side registration.
- Change only the card asset's lower alpha geometry and the RGB hidden beneath the existing pocket occlusion.
- The physical card alpha becomes a complete rectangle over the 684 × 612 sprite. The previously clipped lower V region becomes real card backing.
- For newly backed pixels, keep the visible Ref07 paper untouched. Extend RGB from the last valid paper pixel in each column; these pixels are required to remain occluded by the foreground pocket.
- The existing `_drawPocket` path remains the sole source of the visible inverted-V contour. No geometry retarget or tolerance change is permitted in D2.
- Work only on this branch. Do not modify `main`, B1 branches, `b2/card-envelope-geometry`, production, or the D1 checkpoint branch.

## 3. Implementation approach

1. Rebuild the current D1 asset deterministically from Ref07 using the already-reviewed generator path.
2. Retain all existing RGB values for the actual Ref07 paper.
3. For every sprite column, locate the last pixel belonging to the detected Ref07 paper component. Replicate that edge RGB vertically to the final row of the 612 px sprite; do not copy pocket pixels into the card backing.
4. Set the card alpha to fully opaque for the full 684 × 612 rectangular sheet.
5. Save as lossless WebP and record dimensions, visible-region pixel hash, full RGBA hash, and generator provenance.
6. Do not change the engine unless the visual comparison proves that the pocket or shadow does not fully occlude the new backing. Any such issue is a failing prototype, not a reason to relax a gate.

## 4. Required QA gates

### Asset invariants
- Exact dimensions 684 × 612.
- Alpha is 255 for every pixel in the physical sheet rectangle.
- The existing visible paper area retains the D1 RGB and D1 rounded-apex pixels exactly.
- Newly backed RGB comes from the last valid paper pixel in the same column; no black fill or pocket-colour contamination.
- Generator output is deterministic.

### Composite non-regression
Render the D1 baseline and D2 candidate with the same engine at:

`0.78, 1.90, 1.92, 2.04, 2.166, 2.40, 2.72, 3.55, 4.40, 5.50, 6.38, 6.80, 7.14, 7.15, 7.20, 8.50, 10.80`.

The complete composited frames must remain pixel-identical to D1 at every sampled time. This is the central D2 occlusion gate: the sheet is physically rectangular, but its added backing must never leak past the foreground pocket. Any difference must be diagnosed and shown as evidence; do not hide it with a tolerance.

### Positive controls
- With the pocket layer disabled, the D2 card must reveal its rectangular backing.
- The same detector must reject a deliberately exposed/leaking backing in the normal composite.
- Retain the D1 apex positive control: the old flat apex must still fail the ±2 px Ref07 gate.

### Regression and runtime
- Run the existing B1 suite on a scratch copy with only the already-approved D1 retargets plus the two D2 asset-contract retargets (silhouette-alpha → rectangular-alpha; transparent lower corners → opaque full rectangle).
- Retain card-tail-hidden, pocket contour, card reveal, seal pose, reference registration, and unrelated-region gates.
- No browser errors, failed requests, missing evidence, or inconclusive checks.
- Do not modify the baseline B1 test files in place; apply explicitly enumerated retargets only to a scratch copy.

## 5. Acceptance and rollback

D2 is accepted only when the asset is demonstrably rectangular, the pocket alone creates the visible V, the complete rendered frames are unchanged from D1 across the sample matrix, the B1 regression suite passes, and the owner can inspect the generated full-frame/crop evidence.

The D2 candidate remains isolated on this branch until visual review. No merge, release, or production integration is implied by a green CI run. Roll back the prototype by abandoning this branch; the D1 branch and its recorded CI evidence remain unchanged.

## 6. Independent open items

- OD-1 `c7-owner-silhouette-t2.40` remains open at approximately 30 px against 26 px. D2 does not waive or retarget it.
- D3 (hold-time baked pocket rim / dark crescent) remains untouched and requires its own diagnosis and owner acceptance.
