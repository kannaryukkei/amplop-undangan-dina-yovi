# TASK 1K — HANDOVER (Ref04 / Ref05 envelope animation correction)

Repository: `kannaryukkei/amplop-undangan-dina-yovi`
Authorized branch: `b1/scene-static-reconstruction`
Production repo `kannaryukkei/undangan-dina-yovi`: STRICTLY OFF-LIMITS.

GitHub is the source of truth. Chat history and session memory are not.

## 0. Verified repository state (at time of writing this file)

| Item | Value | Status |
|---|---|---|
| Remote branch HEAD before this commit | `044f4c6dfe07b0309d596bdbf81d26bf0803f714` | VERIFIED via GitHub API (list_commits) |
| HEAD commit nature | `build(b1): regenerated assets + QA evidence from Actions run 48873458408 [skip ci]` (github-actions[bot], 2026-12-11T20:55:29Z) | VERIFIED: bot evidence commit |
| Parent commit | `ff6adc731ae84c04ee4a67ade580ad6f12659781` `fix(b1): finalize Ref08 framing and deterministic QA capture` | VERIFIED |
| Existing `TASK1K_HANDOVER.md` before this commit | none | VERIFIED (root listing) |
| Newer commits than baseline | none | VERIFIED |
| Local working tree | NOT INSPECTED in this session (GitHub-API-only access; no local clone, sandbox network disabled) | LIMITATION |

Pre-existing related docs (not modified): `docs/B1_HANDOVER_LOG.md`, `docs/B1_CHECKPOINT_LOG.md`, `docs/B1_T2_40_CARD_DIAGNOSIS.md`, `docs/B1_RESULTS.md`, `docs/B1_IMPLEMENTATION_NOTES.md`.

Environment limitation: this session can read/write via the GitHub integration only. The bash sandbox has network disabled, so cloning, rendering the engine, and running QA locally may not be possible. Re-verify tooling at the start of Checkpoint 1; if rendering cannot be done, report BLOCKED rather than guessing.

## 1. Objective and reference mapping

Correct the Ref04 / Ref05 envelope animation: early card appearance, pocket-lip V-shaped reveal, open-flap geometry, and Ref05 timeline mapping. Approved reference images are the visual source of truth; visual fidelity outranks passing automated tests.

Working-hypothesis timeline (Ref05 timestamp is to be DETERMINED by actual comparison, not assumed):

| Reference | Timestamp |
|---|---|
| Ref04 | t = 2.40 |
| Ref05 | approx. t = 2.70–2.82 (previously mapped to t = 2.40; allowed to move) |
| Ref06 | t = 6.38 |
| Ref07 | t = 7.15 (t = 7.20 must remain identical) |
| Ref08 | t = 10.80 |

## 2. Findings carried over from the previous session (Checkpoint 1 forensic diagnosis)

Source: previous Claude session. No code was modified or committed by it. These findings are NOT yet independently re-verified in this session; treat them as measurements-to-reconfirm.

### Ref04 / Ref05 measurements

| Property | Ref04 | Ref05 |
|---|---:|---:|
| Card top | y≈852 | y≈801–806 |
| Pocket top edge | y≈855 | y≈889–890 |
| Flap crest | y≈452 | y≈451 |
| Seal | Landed | Same position |

Ref04 and Ref05 show nearly identical flap and seal poses but different card exposure and pocket-edge positions.

### Root causes identified

- **RC1 — Card appears too early.** Engine `cardOffset` ≈ 238 at t=1.92–2.40; card top ≈ y=802–805; Ref04 needs card top ≈ y=852. Card rendering begins at ≈ t=1.92.
- **RC2 — Pocket lip creates an incorrect V-shaped reveal.** Lip goes from ≈ y=850–890 at the sides while its center moves from ≈ y=1158 to y=890, exposing an unwanted V-shaped card wedge. Ref04 needs a nearly flat edge at y≈853–855; Ref05 needs an edge at y≈889–890.
- **RC3 — Flap switches.** Front/back texture transition ≈ t=2.121174; draw-order transition ≈ t=2.129461. Not the primary cause of the card-visibility change, but visual continuity must still be inspected.
- **RC4 — Seal landing.** Seal reaches landing position within ≈ 1 px only around t=2.36–2.38. At t=2.40 seal y ≈ 1400.5 vs landing y=1401.
- **RC5 — Open flap geometry.** Engine open-flap crest ≈ y=470 at t=2.40; fully open crest ≈ y=465; reference crest ≈ y=452. Flap also too narrow at certain fixed rows. Do NOT change `FLAP_DEPTH` (affects closed pose and Ref01–03 seal anchor). Investigate an open-pose-specific correction. Protect the Ref08 flap cache and later composition.

### Measurement caution (unresolved inconsistency)

A previous reviewer reported 73 qualifying card pixels; the previous Claude could not reproduce that metric. Its own engine render at t=2.40 showed card rows ≈ 802–889 and ≈ 58,262 total card pixels. Do not reuse inconsistent pixel-count definitions: use ONE measurement method for both reference and engine, and distinguish centerline visibility from total card pixel count.

Previous evidence/scripts lived in a temporary directory of the old session and are likely unavailable. Re-render when necessary.

## 3. Proposed corrections (working hypothesis)

1. Hold card offset near 287 until Ref04, then smoothly reveal the card toward the Ref05 target.
2. Keep pocket lip approximately flat at y=853–855 through Ref04, then smoothly transition toward y=890.
3. Correct open-flap geometry without changing closed-pose geometry (no `FLAP_DEPTH` change, no seal anchor change, no global scene translation).
4. Preserve Ref06–08 and all unrelated animation behavior.

## 4. Protected checkpoints / constraints

- Closed-pose geometry and Ref01–03 (seal anchor) — protected.
- `FLAP_DEPTH` — do not change.
- Ref06 (t=6.38), Ref07 (t=7.15 and 7.20 identical), Ref08 (t=10.80, incl. flap cache) — protected; any difference must be measured and justified.
- Timeline anchors from `B1 TECHNICAL CONTEXT`: 1.48 seal detachment, 1.90 Ref03 comparison, 2.40 Ref04 / card exposure, 2.72 seal landing transition, 2.82 flap opening completion. Preserve temporal continuity.
- Never weaken QA thresholds. Never force-push/reset/amend published commits. No production-repo access. No PR/merge.
- Known remaining (out of scope for this task unless evidence changes): genuine Ref06 pocket occlusion profile mismatch (partly addressed in `7a8d097`; re-check in regression).
- Bot commits (`github-actions[bot]`, `[skip ci]`) are evidence/status commits; distinguish from source changes and fast-forward safely.

## 5. Current implementation status

| Checkpoint | Status |
|---|---|
| C0 — Handover persistence | THIS COMMIT (see remote verification below) |
| C1 — Ref04 card and pocket correction | NOT STARTED |
| C2 — Open flap geometry correction | NOT STARTED |
| C3 — Ref05 timeline and QA mapping | NOT STARTED |
| C4 — Full regression | NOT STARTED |
| C5 — CI and final verification | NOT STARTED |

No animation code has been modified. No tests have been run in this session. No known test failures recorded by this session.

## 6. Exact next action for the next Claude session

1. Fetch `b1/scene-static-reconstruction`; verify actual HEAD (expect this handover commit on top of `044f4c6dfe07b0309d596bdbf81d26bf0803f714`, plus any newer bot commit).
2. Read this file, then `src/engine.js` functions `sample()`, `_sealPose()`, `_drawSeal()`, `_drawFlap()`, `_drawLip()`, `_flapPoint()`, `render()`, and `qa/b1-results.json`.
3. Confirm whether the engine can be rendered locally (clone + dependencies per `requirements-b1.txt`). If not, record BLOCKED.
4. Begin **Checkpoint 1**: re-render t=1.90…2.82 frames, re-measure Ref04 card top / pocket edge using one consistent method, then implement the minimal card-offset and pocket-lip correction. Update this file, run targeted tests, commit and push.

## 7. Resume instruction

Fetch branch `b1/scene-static-reconstruction` of `kannaryukkei/amplop-undangan-dina-yovi`, read `TASK1K_HANDOVER.md`, and continue at **Checkpoint 1** (C0 persisted).
