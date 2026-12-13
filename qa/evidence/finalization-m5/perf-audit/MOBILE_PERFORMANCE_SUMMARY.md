# Mobile performance audit — B2 envelope

- Generated: 2026-12-13T17:56:24.313914+00:00
- Branch: finalization/release-candidate
- Tested commit: working-tree
- Method: Chromium mobile emulation in GitHub Actions; not a physical-device benchmark.

## Runtime asset weight

- 13 images
- Total encoded image bytes: 1909.4 KiB

## Scenario results

| Scenario | Preview (ms) | Ready (ms) | Preview→ready (ms) | Frame samples | Sample quality | Engine p95 interval (ms) | Average FPS | Render p95 (ms) | Canvas MiB after playback |
|---|---:|---:|---:|---:|---|---:|---:|---:|---:|
| mobile-standard-baseline | 1517.8 | 1748.3 | 190.5 | 156 | ADEQUATE | 83.4 | 14.36 | 8.515 | 5.75 |
| mobile-standard-staged | 91 | 224.9 | 93.8 | 150 | ADEQUATE | 100.0 | 13.89 | 9.38 | 5.75 |
| mobile-constrained-baseline | 8677.2 | 11042.9 | 2140.1 | 28 | LOW_SAMPLE_COUNT | 543.355 | 2.57 | 50.56 | 5.75 |
| mobile-constrained-staged | 5698 | 6464.3 | 550.6 | 28 | LOW_SAMPLE_COUNT | 577.455 | 2.42 | 168.45 | 14.82 |

## Replay and cache lifecycle

The audit replays the full 10.8-second sequence after the first completion. It verifies that the settle, card and Ref08 caches are recreated before replay ticks, that replay reaches the complete state, and that all phase caches are released again.

## Interpretation limits

The viewport and touch mode emulate a mobile browser. CPU and network throttling are applied through Chromium DevTools Protocol. GitHub-hosted Linux Chromium is not an Android GPU or a representative handset; absolute FPS, memory and paint timings must be rechecked on real devices. Use these results to locate relative bottlenecks, not to claim a device-level pass.

Scenarios with fewer than 100 frame intervals are retained as LOW_SAMPLE_COUNT; their FPS and percentile estimates are low-confidence rather than silently discarded.
No renderer, geometry, source artwork, or production files were changed by this audit.
