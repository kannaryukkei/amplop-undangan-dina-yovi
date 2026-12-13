# Mobile performance audit — B2 envelope

- Generated: 2026-12-13T18:53:52.539614+00:00
- Branch: fix/owner-visual-acceptance
- Tested commit: working-tree
- Method: Chromium mobile emulation in GitHub Actions; not a physical-device benchmark.

## Runtime asset weight

- 13 images
- Total encoded image bytes: 1929.0 KiB

## Scenario results

| Scenario | Preview (ms) | Ready (ms) | Preview→ready (ms) | Frame samples | Sample quality | Engine p95 interval (ms) | Average FPS | Render p95 (ms) | Canvas MiB after playback |
|---|---:|---:|---:|---:|---|---:|---:|---:|---:|
| mobile-standard-baseline | 282.5 | 468.6 | 142.2 | 157 | ADEQUATE | 116.62 | 14.54 | 8.21 | 5.75 |
| mobile-standard-staged | 98.2 | 231.4 | 94.3 | 150 | ADEQUATE | 116.655 | 13.87 | 8.69 | 5.75 |
| mobile-constrained-baseline | 8718.5 | 11034.7 | 2151.8 | 35 | LOW_SAMPLE_COUNT | 488.28 | 3.2 | 30.74 | 5.75 |
| mobile-constrained-staged | 6154.9 | 7038 | 618.9 | 29 | LOW_SAMPLE_COUNT | 723.26 | 2.5 | 142.355 | 5.75 |

## Replay and cache lifecycle

The audit replays the full 10.8-second sequence after the first completion. It verifies that the settle, card and Ref08 caches are recreated before replay ticks, that replay reaches the complete state, and that all phase caches are released again.

## Interpretation limits

The viewport and touch mode emulate a mobile browser. CPU and network throttling are applied through Chromium DevTools Protocol. GitHub-hosted Linux Chromium is not an Android GPU or a representative handset; absolute FPS, memory and paint timings must be rechecked on real devices. Use these results to locate relative bottlenecks, not to claim a device-level pass.

Scenarios with fewer than 100 frame intervals are retained as LOW_SAMPLE_COUNT; their FPS and percentile estimates are low-confidence rather than silently discarded.
No renderer, geometry, source artwork, or production files were changed by this audit.
