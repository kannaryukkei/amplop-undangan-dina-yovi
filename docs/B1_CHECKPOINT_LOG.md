# B1 checkpoint log (continuation of B1_IMPLEMENTATION_NOTES.md)

Each checkpoint is its own commit on `b1/scene-static-reconstruction`.

| # | Commit | What |
|---|---|---|
| 1 | bd34877 | Measured corrections to the spec (docs only) |
| 2 | 66b4f6d | `b1_geometry.py`: velvet-rule silhouettes with straight-edge fits, foliage matte (hue rule + seeded GrabCut), `requirements-b1.txt` |
| 3 | 33f561b | `prepare_assets_b1.py` first working version |
| 4 | 927c3fe | Generator final: velvet-only fill with real grain, top-lip reflection, exact static foliage |
| 5 | a06da88 | `qa/b1_checks.py` |
| 6 | a6d8f01 | `qa/b1_finalize.py` |
| W | 05a791d | Workflow (committed last; this proved OAuth may write `.github/workflows/`) |
| 7 | f395b8e, fadcc00 | Engine card clip + `card-tail-hidden-below-envelope` test |
| 8 | this commit | Workflow builds the branch tip instead of the triggering SHA |

## Defects found by eye that numbers alone did not show
1. Foliage replacement in the 04 body layer leaked a yellow-green haze at the leaf edge (fill sampled the cream wall and leaf fringe). Fixed: fill only from velvet inside the silhouette; leaf fringe removal by a loose hue rule; real velvet grain tiled from a clean patch.
2. A smooth fill above the envelope top read as a blur band against the sharp wall. Fixed by reflecting the wall rows into the 36 px zone.
3. Fixing the silhouette alpha exposed a latent card defect: the card box ends ~22 px below the true envelope bottom, which the old fake 40 px table strip had been hiding. Fixed with a one-line clip in `src/engine.js` and a regression test (pale px below the envelope at t=2.0..2.6: old assets 31, true-alpha without clip ~4000, with clip 30).

## Process finding
With a queued run, the workflow built the triggering SHA and then `git rebase`d onto the earlier bot commit; both commits add the same result files, so the rebase would conflict and the commit step would fail without leaving any commit. Fix: check out the current branch tip.

## Tests that were weak and were replaced
- Gold-pixel seal test: matched tan fill (30k false px). Template matching with a positive control scored only 0.52 vs 0.37, too weak. Final test measures detail energy inside the seal disc (plate 0.36 vs 02 22.4).
- Notch test counted 1 px raster slivers and the soft contact shadow. Now measures the opaque silhouette only, after a 3x3 opening.
