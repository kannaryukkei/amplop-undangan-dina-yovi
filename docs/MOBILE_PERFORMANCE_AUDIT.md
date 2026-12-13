# Mobile performance audit

## Scope

Measure the B2 envelope prototype in `b2/cp2-rounded-apex` without changing the animation engine, visual geometry, artwork, main branch, or production invitation.

The audit records:
- Runtime image count, encoded bytes, dimensions, and largest assets.
- Time to engine-ready and first canvas frame.
- Image resource transfer/decoded sizes and work after the final image response.
- Main-thread long tasks during startup.
- Real-time animation frame intervals and JavaScript callback work over the 10.8-second timeline.
- Estimated backing-store memory for retained canvas surfaces and Chromium JavaScript heap.

## Reproduction

The workflow builds the generated D2 and D3 runtime images, then runs:

```bash
python -m pip install -r requirements-b1.txt
python -m playwright install --with-deps chromium
python qa/build_d2_rectangular_card.py
python qa/build_d3_hold_rim.py
python qa/mobile_performance_audit.py --out mobile-performance-output
```

It executes two browser-emulated scenarios:
1. Mobile viewport/touch mode with normal browser CPU and network.
2. The same mobile mode with 4x CPU throttling and a throttled 4G profile (150 ms latency, 1.6 Mbps down, 750 Kbps up).

## Interpretation

This is a repeatable CI proxy, not a physical Android benchmark. GitHub-hosted Linux Chromium does not reproduce a handset GPU, thermal behaviour, browser implementation, or real radio conditions. Absolute FPS and load times are therefore informational. Use frame intervals, callback work, startup long tasks, and asset sizes to identify bottlenecks; confirm conclusions on actual Android phones before making release claims.

No geometry or artwork change is justified by a slow metric alone. Any optimization must preserve the existing B2 visual regression gates and receive a separate visual review.
