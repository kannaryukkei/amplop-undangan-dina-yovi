# OD-1 disposition

**Status:** CLOSED — `ACCEPTED_DEVIATION`  
**Decision date:** 2026-12-13  
**Scope:** `b2/d2-rectangular-card-prototype` only

## Owner decision

Keep the D1 Ref07 V contour and the existing seal-fall timeline. Do not change card geometry, pocket geometry, seal timing, seal pose, source assets, or QA tolerances to force the hand-drawn owner-silhouette comparison to pass.

## Evidence and rationale

- The exact V contour is independently checked against approved Ref07 by `c7-v-contour-held-2.04-7.15` at 2 px; the previously measured worst contour error was 1.5 px.
- The D1 apex retarget changes the expected contour at x=465 from the earlier 1156.75 px point to approximately 1162.75 px.
- The hand-drawn annotation's lower point at x=465 is 1132 px, leaving an approximately 30 px diagnostic discrepancy against an unchanged 26 px threshold.
- The screenshot annotation is not a precision geometric trace. Its lower visible edge is also affected by the seal/reference visual state; it is not sufficient evidence to retime the seal or move the card.
- The seal guard and D1/Ref07 reference checks remain unchanged. No independent evidence establishes that the seal must remain attached at t=2.40.

## QA disposition

Only `c7-owner-silhouette-t2.40` is reclassified by the D2 aggregate wrapper as `ACCEPTED_DEVIATION`.

This is deliberately **not** reported as PASS. The original measured columns, discrepancy, and 26 px tolerance remain visible in the B1 regression evidence. All other failures remain blocking. The 2 px Ref07 V-contour gate and D1 apex gates remain mandatory.

The accepted deviation closes the owner decision without weakening or bypassing the authoritative contour validation.

## Explicitly unchanged

- `src/engine.js`
- D1/D2/D3 runtime geometry and seal timeline
- source/reference images and generated assets
- `C7_OWNER_TOL=26`
- `C7_V_TOL=2` and `C7_V_HOLD_TOL=2`
- `main` and production deployment
