# B1 Implementation Notes (checkpoint log)

Branch: `b1/scene-static-reconstruction`. Log of verified findings made while implementing
`docs/B1_CAPABILITY_AND_SPEC.md`. Each checkpoint is a separate commit. Date: 2026-12-09.

## Checkpoint 1: measured corrections to the spec (no assets changed yet)

All numbers below were measured on real bytes cloned from this branch (c63eac8), not estimated.

### Environment
- A real Chromium (Playwright headless shell) IS available in the authoring sandbox now, so the real engine can be run
  locally with `qa/capture_frames.py`. The spec's "browser missing" note no longer holds there.
- Binary assets still cannot be committed through the MCP write tools (UTF-8 string content only). Binary commits
  must come from the GitHub Actions runner with `GITHUB_TOKEN`, as the spec says.

### Envelope geometry (02, closed pose)
- Real silhouette is about x 84..862, y 798..1415. The generator assumed 80..852 x 812..1457.
- Consequence 1: body/pocket layers carry ~40 px of table below the envelope (y 1418..1458) that moves with the
  envelope during settle. Alpha must follow the real silhouette; the contact shadow must be a separate soft band.
- Consequence 2: a ~14 px top lip (y 798..812) is not covered by any moving layer when closed (engine BOX starts at 812).
  Needs an engine/box change, out of B1 scope. Recorded as a remaining defect.
- 01 is NOT a rigid rotation of 02 (right edge reaches x~905, top edge slanted). The plate must be built from the real
  01 and 02 silhouettes, not an assumed rotated rectangle.
- A velvet colour rule `(R-G>22) & (B-G>-6) & (R>35)` gives clean silhouettes for 01, 02, 04. It fails only in the lily
  blooms (burgundy too), which are handled geometrically. The spec's earlier "colour segmentation rejected" applies to the
  lily region only.

### Seal landing zone
- In 02 the table at x 330..620, y 1425..1560 is clean and exposed. The spec's claim that no keyframe shows it clean came
  from the wrong 1457 bottom edge. Only a ~5 px dark contact-shadow line under the envelope must be removed from the
  plate (mirror-fill from the table below) and moved into the envelope layer as a soft black-alpha band.

### Body alpha hole (defect #6), root cause
- The zeroed band `[27:54, 40:748]` (y 839..866) hides a **baked card top edge** (bright strip at y~846) visible in 04.
- The band is wider than `inner-mouth.webp` at its lower rows (inner-mouth spans x 60..723 at row 54, hole spans 40..748),
  so the ends leak whatever is behind. With a correct plate that leak shows wall.
- Fix: fill the band with the interior-mouth shade (inpaint between dark mouth above and pocket velvet below), alpha 255.
- `flap-front` also zeroes a hand-cut triangle `[(0,220),(100,220),(148,346),(0,346)]` (abs x 80..228, y 1032..1158):
  a stray-triangle source. Replace with real foliage handling.

### Foliage
- Much of the dark region x 85..300, y 1150..1400 is the lilies' **cast shadow on the velvet**. It belongs to the
  envelope layer, not to the foliage matte.
- Leaves: a hue rule (h 35..110 deg, s>0.20, v>0.08) matches well on 02 and 04 once the gold seal ring is dropped
  (keep only components touching the left/bottom image border).
- Blooms are burgundy and need seeded GrabCut (hand seed polygons, refined in a narrow band).
- Foliage is nearly identical between 02 and 04, but moving layers come from 04, so a matte is needed for each frame.
- Foreground region that actually overlaps the envelope: left leaf (x 0..155, y 1085..1240) and bloom 1
  (x 0..245, y 1225..1420); bloom 2 and lower leaves begin at y~1405.

## Plan for the next checkpoints
1. `prepare_assets_b1.py` (silhouettes, gain match, plate, matte, layers) + `requirements-b1.txt`.
2. B1 QA scripts (`qa/b1_checks.py`) + plate-only debug render.
3. Workflow `.github/workflows/b1-asset-build.yml` committed LAST (its own path filter triggers the first run).
4. Run, read evidence, fix, PR to `r5/milestone-a-baseline-audit` (never merged automatically).
