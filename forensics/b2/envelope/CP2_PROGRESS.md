# CP2 — Controlled rounded apex correction (D1 only)

Branch: `b2/cp2-rounded-apex`. Owner approval: D1 only. D2 (complete rectangular card) and D3 (hold-time pocket rim) are blocked.

## CP2-0 — Baseline verified (complete)

- Remote `b2/card-envelope-geometry` HEAD: `b956c0412edb450690e010c47f7bea626b4a9ea7` (CP1B3; not advanced).
- Remote `b1/scene-static-reconstruction` HEAD: `d50b28c31a523c0405f80e8ed0b8f5871aeb8aad`, confirmed ancestor of the CP2 base.
- `main` at `adc7039d3d6f19e739a72e45c438b408f4f5b7fc` (not touched).
- Working tree clean at branch creation.
- Read: CP1B3 diagnosis, CP1B3 correction specification, `B2_PROGRESS.md` (latest sections), `CLAUDE_START_HERE.md`, `PROJECT_RULES.md`.
- Tests executed: none yet.
- Noted tension: the specification lists A1 (black under alpha=0, finding C3) as a prerequisite of the tip change, while the CP2 task blocks fixing C3. CP2 will not fix C3; it will measure that the tip change adds no visible black pixels.

## CP2-1 — Implementation plan (complete)

- Plan: `forensics/b2/envelope/CP2_PLAN.md`. No rendering code modified yet.
- Tests on unmodified `00d5ca0` (scratch copy): `b1_checks.py` 89/89; `run_baseline_checks.py` 5/5 tests, 5/5 viewports.
- Card generator re-run reproduces the committed asset pixel for pixel.
- Next action: CP2-2 implement engine vertices, generator, asset.
