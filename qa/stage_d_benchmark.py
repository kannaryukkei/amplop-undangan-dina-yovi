"""Measure mobile (412x915, 4x CPU throttle) frame pacing and render cost."""
import json
import sys
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qa._browser import launch, serve

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "qa/evidence/owner-visual-correction/stage-d"
OUT.mkdir(parents=True, exist_ok=True)


def run_bench(label):
    srv, base_url = serve(ROOT)
    try:
        with sync_playwright() as p:
            browser = launch(p)
            context = browser.new_context(
                viewport={"width": 412, "height": 915},
                device_scale_factor=2.625,
                has_touch=True,
                is_mobile=True,
            )
            page = context.new_page()
            cdp = context.new_cdp_session(page)
            cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})

            page.goto(f"{base_url}/index.html", wait_until="networkidle")
            metrics = page.evaluate(
                """async () => {
                const c = document.createElement('canvas');
                c.style.cssText = 'position:fixed;inset:0;width:412px;height:915px;z-index:99999';
                document.body.innerHTML = '';
                document.body.appendChild(c);
                const e = new DZEnvelopeEngine(c);
                await e.preload();
                const intervals = [];
                const renderTimes = [];
                let last = performance.now();
                const origRender = e.render.bind(e);
                e.render = (t) => {
                    const t0 = performance.now();
                    origRender(t);
                    renderTimes.push(performance.now() - t0);
                };
                const origTick = e._tick.bind(e);
                e._tick = (now) => {
                    intervals.push(now - last);
                    last = now;
                    origTick(now);
                };
                await e.play();
                return {
                    canvasW: c.width,
                    canvasH: c.height,
                    frames: renderTimes.length,
                    intervals: intervals.slice(1),
                    renderTimes,
                    memMB: performance.memory ? +(performance.memory.usedJSHeapSize / 1048576).toFixed(2) : null
                };
            }"""
            )
            browser.close()
    finally:
        srv.shutdown()

    ivs = np.array(metrics["intervals"], dtype=float)
    rts = np.array(metrics["renderTimes"], dtype=float)
    summary = {
        "label": label,
        "emulated": True,
        "viewport": "412x915",
        "dpr": 2.625,
        "cpu_throttle": "4x",
        "canvas_dims": [metrics["canvasW"], metrics["canvasH"]],
        "frames": int(metrics["frames"]),
        "median_interval_ms": round(float(np.median(ivs)), 2),
        "p95_interval_ms": round(float(np.percentile(ivs, 95)), 2),
        "max_interval_ms": round(float(np.max(ivs)), 2),
        "approx_median_fps": round(1000.0 / float(np.median(ivs)), 1),
        "median_render_ms": round(float(np.median(rts)), 2),
        "p95_render_ms": round(float(np.percentile(rts, 95)), 2),
        "max_render_ms": round(float(np.max(rts)), 2),
        "js_heap_mb": metrics["memMB"],
    }
    (OUT / f"{label}.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary))
    return summary


if __name__ == "__main__":
    run_bench(sys.argv[1] if len(sys.argv) > 1 else "before")
