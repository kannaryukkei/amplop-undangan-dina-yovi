# C7 CP1b: owner target measured (engine NOT modified)

Base HEAD: 15515b9fd7579e3e73c09cd99bfd34cfff19155e. engine.js blob 8f2bd2b (C6). The earlier "6-line _drawPocket prototype" is not on the remote.

## Measurement of Screenshot_2026-12-12_154451.png (521x1077)
Approximate mapping (estimated from envelope edge, flap axis and hinge row): engine_x = 465 + (sx-274.5)/0.654, engine_y = 812 + (sy-523)/0.654.
- Red top line: engine y ~855 (current card top at offset 284 is 844).
- Red shoulders: engine x 108..802 (card spans 120..804).
- Red lower edges vs the existing Ref07 pocket contour (`target` in `_drawPocket`): slopes 0.85 / -0.96; mean offset 12 px left, 21 px right; max 26 px. Hand-drawn lines.

Conclusion: target = current card position behind the Ref07 V pocket contour. No card translation, extraction retiming or flap change appears necessary (computed from code, NOT rendered).

## Conflicts with existing gates (predicted from gate code, not run), option A = Ref07 V from t=1.92 to 7.15
- ref04-hairline-matches-engine-t2.40, ref04-no-card-body-exposed-at-t2.40
- card-exposure-centerline-matches-05
- card-reveal-monotonic-2.40-3.00
- card-exposure-centerline-matches-owner-directed-mid-extraction
- card-pocket-edge-matches-owner-directed-mid-extraction-profile
- unrelated-regions-unchanged-vs-approved-baseline (t2.40, t6.38)

Option B = V early, then morph back to the 35% C6 contour by Ref06: keeps the Ref06 frame, but the pocket mouth visibly changes shape. Still conflicts with the Ref04/Ref05 gates.

## Environment
This session: sandbox has no network (no clone, no local engine render). GitHub connector read/write works.

## Status
BLOCKED: awaiting owner approval to retarget Ref04/Ref05 (and Ref06 lower contour for option A). No thresholds changed.
