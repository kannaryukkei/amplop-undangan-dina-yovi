# B2-D3 — Hold-time baked pocket rim diagnosis

Status: **diagnosis only — no rendering code, assets, references, or QA files changed.**
Branch: `b2/d3-hold-rim-diagnosis`
Base: D2 technical prototype checkpoint `1387f2cb5d1464b6acc088c66f6e677b394bfb5b`.
Purpose: define the hold-time rim discrepancy and the evidence required before any correction is approved.

## 1. Confirmed finding

The baked notch in `assets/front-pocket.webp` and `assets/envelope-body-open.webp` is identical over the measured 142-column region. Its lowest point is approximately scene coordinate **(470, 1177.58)**.

The source comparison recorded the following lowest rim positions:

| Source | Lowest rim y (scene px) |
|---|---:|
| Ref04 | 1177.48 |
| Ref05 | 1176.56 |
| Ref06 | 1175.72 |
| Current baked pocket/body textures | 1177.58 |
| Ref07 | 1166.08 at x≈473.5 |

At the Ref07 hold, the baked rim is therefore about **11.5 px lower** than the reference rim. In the composite, it appears as a second arc below the rounded card tip, with a dark crescent between the card/pocket edge and the baked rim. CP1B3 classified this as visible at 1x and a verified deviation against Ref07.

The baked rim is not simply wrong in every frame: its position agrees closely with Ref04–06. A static texture cannot simultaneously match both the earlier references and Ref07.

## 2. Current hold window and implementation boundary

The current engine timeline defines:
- Ref07 full reveal ends at `t=7.15`.
- The Ref07 V contour is held at that endpoint.
- Push-in begins at `t=8.05` and runs to `t=10.8`.

In `_drawPocket`, the Ref07 profile remains selected from `t=7.15` until the push-in blend starts. The D3 decision is therefore specifically about the baked rim during the **hold interval [7.15, 8.05)**, not the Ref04–06 extraction states or the Ref08 push-in.

Relevant source files, if a correction is later approved:
- `assets/front-pocket.webp`
- `assets/envelope-body-open.webp`
- or a hold-only rim overlay drawn from `_drawPocket`.

No correction is implemented in this branch.

## 3. Owner decision required

**D3: Should the baked pocket rim move up to the Ref07 position during the hold, while Ref04–06 retain their current rim position?**

Two valid directions remain:

### Option A — preserve the current baked rim
Keep both textures unchanged. Ref04–06 remain faithful; the Ref07 hold retains the second rim/dark crescent. This is the lowest-risk option and preserves existing source artwork.

### Option B — hold-only Ref07 rim treatment
Introduce a hold-specific rim treatment aligned to Ref07 while preserving the current Ref04–06 textures. Candidate mechanisms:
1. a time-gated overlay in `_drawPocket`, using measured Ref07 rim pixels; or
2. a hold-specific pair of pocket/body texture variants.

Option B must not be implemented until its transition and asset strategy are demonstrated. Changing only one of the two duplicated textures risks a seam or mismatched texture. A hard texture swap at (t=7.15) risks a visible pop; a blended overlay risks a double edge during the blend.

## 4. Evidence required before implementation

A D3 prototype must be compared against the D2 checkpoint with the following controls:

**Reference and hold review**
- Ref04, Ref05 and Ref06 notch positions remain unchanged.
- At (t=7.15), (7.20), and a mid-hold sample, the rim follows Ref07 at 1x and in an enlarged crop.
- The second arc and dark crescent are reduced without painting over the card edge or changing its rounded apex.

**Transition continuity**
- Capture the frames immediately before and after the hold boundary: (7.14), (7.15), (7.20).
- Capture the hold-to-push boundary: (8.00), (8.049), (8.05), and (8.10).
- Verify there is no rim pop, flicker, doubled highlight, or temporal drift.
- Ref08 push-in frames (8.50), (9.50), and (10.80) must remain visually stable unless a measured D3 dependency is demonstrated.

**Regression and confinement**
- Keep the D2 rectangular-card backing and D1 safety-mask implementation unchanged.
- Declare a small D3-only rim region and prove all pixels outside it remain identical to the D2 baseline at the affected times.
- Earlier extraction states (t=2.40), (3.55), (4.40), (5.50), and (6.38) must remain identical.
- Keep the current D1 apex gates, 88-pass B1 retargets, browser checks, and the open OD-1 classification. Do not widen tolerances or rewrite references.
- Include positive controls proving the detector catches a deliberately shifted rim and a deliberate transition pop.

## 5. Rollback and scope

D3 must be prototyped on a branch separate from D1, B1, and the D2 checkpoint. It may change only the two named texture assets or one explicitly reviewed hold-only overlay. Any implementation should be one reversible commit containing its QA evidence and artifact.

No merge, release, or production integration is implied by this diagnosis. D3 remains blocked pending the owner's selection of Option A or Option B.

## 6. Source provenance

Measurements and classifications are carried forward from:
- `forensics/b2/envelope/CP1B3_CONSOLIDATED_GEOMETRY_DIAGNOSIS.md`, §5 and §6.
- `forensics/b2/envelope/CP1B3_CORRECTION_SPECIFICATION.md`, §7 (item N).
- `src/engine.js`, `TIMELINE.pushIn = [8.05, 10.8]` and `_drawPocket` hold/push selection.
- D2 verification artifact from run `49049188172`, which confirms the base composite and rectangular-card prototype remain stable before any D3 work.
