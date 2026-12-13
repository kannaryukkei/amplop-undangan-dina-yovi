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
    round_comparisons = []
    # Alternate order to reduce systematic warm-up/order bias. Each scenario uses
    # a fresh browser context and a unique evidence prefix.
    schedule = [
        (("control", 2.0), ("candidate", 1.5)),
        (("candidate", 1.5), ("control", 2.0)),
        (("control", 2.0), ("candidate", 1.5)),
    ]
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
            for round_index, order in enumerate(schedule, start=1):
                round_rows = {}
                for variant, dpr in order:
                    label = "canvas-dpr-2-control" if variant == "control" else "canvas-dpr-1_5-candidate"
                    name = f"{label}-round-{round_index}"
                    row = run_scenario(
                        browser, base_url, out, name, 4, "slow-4g",
                        None if dpr == 2.0 else 1.5,
                    )
                    row["round"] = round_index
                    row["variant"] = variant
                    scenarios.append(row)
                    round_rows[variant] = name
                round_comparisons.append({
                    "round": round_index,
                    "complete_frame_screenshot_comparison": image_delta(
                        out / f"{round_rows["control"]}-complete.png",
                        out / f"{round_rows["candidate"]}-complete.png",
                    ),
                })
            browser.close()
    finally:
        server.shutdown()
        server.server_close()

    def median_metric(rows, getter):
        values = [value for row in rows if (value := getter(row)) is not None]
        return round(statistics.median(values), 3) if values else None

    grouped = {}
    for variant in ("control", "candidate"):
        rows = [row for row in scenarios if row["variant"] == variant]
        grouped[variant] = {
            "runs": len(rows),
            "median_preview_to_ready_ms": median_metric(rows, lambda row: row.get("startup", {}).get("preview_to_ready_ms")),
            "median_canvas_surfaces_before_playback_mib": median_metric(rows, lambda row: row.get("memory", {}).get("canvas_surfaces_at_ready", {}).get("estimated_rgba_mib")),
            "median_average_observed_fps": median_metric(rows, lambda row: row.get("playback", {}).get("average_observed_fps")),
            "median_render_p95_ms": median_metric(rows, lambda row: row.get("playback", {}).get("render_work_ms", {}).get("p95")),
            "sample_quality": [row.get("playback", {}).get("sample_quality") for row in rows],
        }
    report = {
        "status": "MEASURED",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "production_engine_changed": False,
        "artwork_changed": False,
        "physical_device_test": False,
        "repeat_design": {"paired_rounds": 3, "order": ["control_then_candidate", "candidate_then_control", "control_then_candidate"]},
        "scenario_medians": grouped,
        "round_comparisons": round_comparisons,
        "scenarios": scenarios,
        "decision": "REPEATED_BENCHMARK_ONLY_REQUIRES_VISUAL_REVIEW",
    }
    (out / "MOBILE_DPR_PROBE.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2), flush=True)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
