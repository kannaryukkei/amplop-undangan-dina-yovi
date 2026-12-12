# B1-C7 — V2 prototype verification (engine NOT modified)

Source: `forensics/c7/c7_proto.py` at `e8203db2aa443f35093b9bbb310c5cbbe9728b41`, run in a fresh clone, Chromium (`/opt/pw-browsers`), 941x1672, 1 s-class run (~62 s total incl. full B1 checks).
Engine blob during the run: `8f2bd2b52f619c28952c5acb59462c3ceeee9898` (unchanged).

## Measured (verified by execution)
- Page errors: none (`metrics.json: page_errors = []`).
- Frames identical to the unmodified engine: t=1.90, 7.15, 10.80. V2 differs from the engine at every other sampled t in 1.92..6.38, as intended.
- V2 == V1 pixel-exact from t=2.04 onward (the easing finishes at 2.04). V2 differs from V1 only in 1.92..2.02.
- Cream-paper pixels (same detector as the prototype): t=1.92 1396, 1.96 8427, 2.00 32478, 2.04 63506, 2.10 105640, 2.40 114531 (engine before: 2505), 2.72 126855, 2.82 126987.
- Gate summary with V2 patched into the full B1 checks: 75 total, 68 PASS, 7 FAIL (the same 7 as V1; list in `gate_summary.json`). This is NOT a pass of C7 and the 75/75 C6 result is not claimed.

## Owner-annotation comparison (screenshot mapped with the CP1b mapping engine_x = 465 + (sx-274.5)/0.654, engine_y = 812 + (sy-523)/0.654)
- Owner white blob (largest white component, closed) engine bbox: x 130.9..779.2, y 839.5..1131.6.
- V2 paper silhouette at t=2.40 (cream mask, closed/filled): x 126..797, y 849..1156.
- Silhouette IoU vs owner blob: 0.881 at t=2.40 (0.803 at t=2.72, where the card has risen further above the pocket top).
- Owner-blob pixels NOT covered by V2 paper: 1995 px; V2 paper pixels outside the owner blob: 12381 px. Per-column (x=150/250/350/465/580/680): V2 top 852/849/852/852/851/851 vs owner 856/839/858/858/858/847; V2 bottom 896/982/1066/1155/1084/992 vs owner 901/970/1074/1132/1065/976.
- Reading: the hand-painted blob is slightly shorter than the V at the centre (owner bottom 1132 vs V2 1155 at x=465; consistent with the blob stopping above the seal) and the shoulders agree within roughly 5-20 px. This is a measurement against a hand-drawn shape, not a tolerance gate.

## Visual inspection (frames viewed)
Contact sheet before/V2 (t=1.90, 2.00, 2.10, 2.20, 2.40, 2.72, 2.82, 3.05), onset sheet V1/V2 (1.90..2.04), full frames t=2.00, 2.10, 2.40.
- t=1.90 closed, no paper. t=2.00: paper visible only as a thin V band between the lifting flap edge and the pocket V. t=2.10: textured cream card artwork (emboss, monogram, THE WEDDING OF, names) clearly visible. t=2.40: recognizable inverted-triangle paper with real artwork, no flat white.
- Layering is physically consistent: the existing `_drawCard` (drawn before `_drawPocket`) supplies the artwork; the override only changes the pocket clip, so the paper is the real card behind the pocket front.

## Prototype code review (override of `_drawPocket`)
- Preserved: same asset (`assets.pocket`), same BOX.pocket rect, same clip-to-contour technique, same 29-vertex Ref07 target polygon, C1.seam value (1.5), restore of the original outside 1.92 <= t < 7.15 (t=7.15 and 10.80 byte-identical).
- Not preserved (intentional for Option A): `_pocketLip(t)` baseline (flat 855.3 -> 890 -> 936 lip), Ref04 hairline path, Ref06 REF06_POCKET_PROFILE intermediate, the 6.38..7.15 directedMid -> Ref07 blend (V is held at the Ref07 contour from 2.04).
- Draw order unchanged (card -> pocket -> flap when flap < 0.52 open).

## Remaining defects / open points (not hidden)
1. t=2.00..2.10: the paper is fully exposed while the engine flap is still only partly lifted (flap progress ~0.33-0.46). This follows the owner's timing, but it is the most likely place for the owner to object visually; owner review needed.
2. The owner screenshot shows the gold seal still attached at the V tip with the flap fully open; the engine seal has fallen by t=2.40 (sealFall 2.02..2.40, protected scope). Hypothesis (unverified): the screenshot comes from a different reference moment. Not changed.
3. At t=2.72 the card top rises above the owner blob top (IoU 0.80) because the card continues extracting; the owner annotation only constrains the initial state.
4. 7 B1 gates conflict with the owner-approved shape; retargeting is CP3.
5. Evidence images (PNG/JPG) cannot be committed through the connector; renders were inspected in this session only.
