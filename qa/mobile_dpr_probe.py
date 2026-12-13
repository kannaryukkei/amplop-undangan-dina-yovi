#!/usr/bin/env python3
"""Benchmark canvas backing DPR 2.0 vs 1.5 without changing production code."""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import statistics
import threading
from datetime import datetime, timezone
from pathlib import Path
import socketserver

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

from mobile_performance_audit import ROOT, run_scenario

class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

class ThreadingHTTPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

def image_delta(a: Path, b: Path) -> dict:
    ia, ib = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    if ia.size != ib.size:
        ib = ib.resize(ia.size, Image.Resampling.LANCZOS)
    diff = ImageChops.difference(ia, ib)
    values = list(diff.convert("L").getdata())
    return {
        "size_px": ia.size,
        "mean_absolute_luminance_difference": round(statistics.mean(values), 4),
        "p95_absolute_luminance_difference": round(sorted(values)[int(.95 * (len(values)-1))], 2),
        "fraction_pixels_changed_over_8": round(sum(v > 8 for v in values) / len(values), 6),
        "note": "Screenshot difference is a diagnostic signal, not an automated visual-acceptance verdict."
    }

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=ROOT / "mobile-dpr-probe-output")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    handler = functools.partial(QuietHandler, directory=str(ROOT))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base_url = f"http://127.0.0.1:{server.server_address[1]}"
    scenarios = []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
            scenarios.append(run_scenario(browser, base_url, out, "canvas-dpr-2-control", 4, "slow-4g"))
            scenarios.append(run_scenario(browser, base_url, out, "canvas-dpr-1_5-candidate", 4, "slow-4g", 1.5))
            browser.close()
    finally:
        server.shutdown()
        server.server_close()

    comparison = image_delta(
        out / "canvas-dpr-2-control-complete.png",
        out / "canvas-dpr-1_5-candidate-complete.png",
    )
    report = {
        "status": "MEASURED",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "production_engine_changed": False,
        "artwork_changed": False,
        "physical_device_test": False,
        "scenarios": scenarios,
        "complete_frame_screenshot_comparison": comparison,
        "decision": "BENCHMARK_ONLY_REQUIRES_VISUAL_REVIEW",
    }
    (out / "MOBILE_DPR_PROBE.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2), flush=True)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
