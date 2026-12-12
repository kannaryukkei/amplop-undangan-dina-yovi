# B1-C7 — Seal timing discrepancy investigation (engine NOT modified)

Engine blob during measurement: `8f2bd2b52f619c28952c5acb59462c3ceeee9898`. Branch HEAD at start: `101f77fd71ab62395080d875eb539b2c9866a345`.

## Question
The owner-annotated screenshot shows the seal still attached near the V tip. The earlier note assumed this was t≈2.40 (the engine seal has landed on the table by t=2.40). Which is right?

## Evidence
1. Approved Ref04 (`reference/04.webp`, flap fully open, hairline paper) and Ref05/Ref06 already show the seal DETACHED on the table. So "seal on table once the flap is open" is the approved behaviour and the engine's seal landing (sealFall 2.02..2.40, landing pose (474,1401)) is consistent with the references. Ref05 detached-seal gate: centre error 0.45 px, radius error 0.82 px (unchanged).
2. The screenshot flap is only PARTLY open (the earlier note wrongly called it fully open). Measured in the screenshot with the CP1b mapping (engine_x = 465+(sx-274.5)/0.654, engine_y = 812+(sy-523)/0.654):
   - flap apex row sy=449 -> engine y = 698.9
   - gold seal centre (274.5, 767.0) -> engine (465, 1185.1); seal width 83 sx px -> 127 engine px
3. Engine state sampled with `sample(t)` / `_flapPoint(465, flapAngle)` / `_sealPose(t)` (unchanged engine, 20 ms steps):

| t | flap tip y | seal (x, y) | seal scale |
|---|---|---|---|
| 2.14 | 762.0 | (475.2, 1159.7) | 1.134 |
| 2.16 | 712.9 | (476.2, 1177.5) | 1.124 |
| 2.18 | 668.9 | (477.0, 1203.9) | 1.111 |
| 2.24 | 568.1 | (476.9, 1325.7) | 1.059 |
| 2.30 | 508.8 | (474.8, 1385.6) | 1.029 |
| 2.40 | 468.7 | (474.0, 1401.0) | 1.020 |

   Linear interpolation: flap apex 698.9 -> t = 2.166; seal y 1185.1 -> t = 2.166. Two independent measurements agree on t ≈ 2.166, not 2.40.
4. Engine rendered at t=2.166 (gold detector): seal bbox width 130 px, centre (475, 1181) vs screenshot-derived 127 px, (465, 1185). Side-by-side of the screenshot, the unmodified engine at t=2.166 and V2 at t=2.166 shows the same flap height, seal position/size and hairline strip in the screenshot and the unmodified engine (viewed visually).

## Conclusion
The owner screenshot is a frame of the current engine playback at t≈2.17, where the seal is mid-fall and still near the V tip. It is NOT a state at t=2.40, and there is no evidence of a seal-timing defect. Seal behaviour must not be changed. (Limit: the screenshot player-frame time is inferred from geometry, not read from a timestamp.)

## V2 vs the owner paint at t=2.166
Silhouette IoU 0.893 (0.894 above the seal); at t=2.40 IoU 0.882. Measurement against a hand-drawn shape, not a tolerance gate.
