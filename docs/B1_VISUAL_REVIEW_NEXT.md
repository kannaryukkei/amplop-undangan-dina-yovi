# B1 Visual Review — Partial Checkpoint (2026-12-11)

**Status: PARTIAL — NOT FINAL. Review B is not completed. Diagnosis only; no implementation changes.**

## Repository state and preflight

- Repository: `kannaryukkei/amplop-undangan-dina-yovi`
- Branch: `b1/scene-static-reconstruction`
- Live branch HEAD was reported by the reviewing Claude session as `e5e5ae7b4897f0e7affa10b3bb1428ac23ebab78`.
- Latest documented CI run at review time: [48683163550](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48683163550), recorded as failed on the existing `card-exposure-centerline-matches-06` check. The review session read repository records; it did not independently query the Actions API.
- Task 8 CI validation was not independently verified in that session. Existing repository records report seal gates passing, but this checkpoint does not certify the latest Task 8 implementation.
- `CONTINUATION.md` was stale relative to the reported live HEAD. Do not rely on its older status block without reconciliation.
- The reviewer regenerated assets locally. `dz-seal-coin.webp` was uncommitted in that local sandbox; no evidence indicates it was pushed. This checkpoint does not include generated assets.

## Review A — intermediate flap pose at t=1.90

### Reference mapping

- `reference/03.webp`: closed flap with lifted seal; valid target for the seal pose, not the engine's intermediate open-flap geometry.
- `reference/04.webp`: fully open flap with the seal already on the tabletop and only a narrow card glimpse.
- `reference/05.webp`: open flap with a later card-reveal pose; existing QA associates this with t=2.40.
- No approved keyframe directly represents the engine's reported intermediate flap angle of approximately 28.9° at t=1.90. The acceptance criterion for this intermediate pose remains unresolved. Do not treat Ref03 as a direct flap-geometry target merely because it is the seal target.

### Preliminary visual findings

- **Seal:** repository QA records and reviewer observations should be considered separately. The reviewer reported the seal position/size as matching Ref03 within existing gates, but noticed a burgundy backing disc around the gold rim. The asset alpha channel was not inspected. Verdict: **CORRECTION REQUIRED — visual backing difference observed; root cause not confirmed**.
- **Flap:** comparison against the fully open pose in Ref04/05 indicated a geometry difference. Preliminary measurements reported:
  - Reference apex y≈453; engine apex y≈474–479.
  - At y=700, reference width x≈158–776; engine x≈205–725.
  - Approximate measured area: reference 132k px vs engine 162k px.
  - Reference has rounded shoulders and a visible rim; engine appears more triangular with a sharper edge.
  - These measurements are preliminary and are not acceptance-grade until the crop, mask, and measurement method are attached/reproduced.
- **Card pop-in:** the reviewer reported `_drawCard()` starts at t=1.92 at full opacity, with approximate cream-pixel counts of 330 at t=1.90, 16.5k at t=1.94, and 81k at t=2.14. These are threshold-based estimates, not a validated QA gate. Potential discontinuity: **CORRECTION REQUIRED for further investigation**.
- **Flap acceptance:** no keyframe directly represents the intermediate t=1.90 pose. Whether this should be evaluated as an interpolation between Ref03 and Ref04 remains an open decision.

## Review B — pale cream strips at t=7.2 and t=10.8

**NOT REVIEWED.** The reviewer reported rendering t=7.15, t=7.20, and t=10.80, but did not inspect those frames. No verified coordinates, root cause, or verdict are available. Do not infer a cause from the current notes.

## Scope and handover

- This is a partial checkpoint of the findings already reported in the review conversation.
- No source code, assets, QA thresholds, or workflows were intentionally modified as part of the visual diagnosis.
- No visual approval of B1 is granted.
- Next: inspect t=7.15/t=7.20/t=10.80 against the correct approved reference(s), establish coordinates and root cause for the cream strips, then reconcile the t=1.90 flap acceptance criterion.
- Do not implement corrections, start Phase 2/3, or begin B2 without explicit operator authorization.
