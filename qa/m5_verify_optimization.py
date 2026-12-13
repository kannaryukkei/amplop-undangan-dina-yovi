#!/usr/bin/env python3
"""Verify M5 _bgCache pixel-identity and stagedSceneLoading safety."""
from __future__ import annotations

import base64
import functools
import http.server
import io
import json
import shutil
import socketserver
import subprocess
import tempfile
import threading
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BASELINE_ENGINE_REF = "a2c621da54c66d6177592c182bad79fa96324dac"
OUT = ROOT / "qa" / "evidence" / "finalization-m5"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def serve(directory: Path):
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=str(directory)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{httpd.server_address[1]}"


def capture_viewport(base_url: str, width: int, height: int, times: list[float]) -> dict[float, np.ndarray]:
    out = {}
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        page = b.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
        page.goto(base_url + "/index.html", wait_until="load")
        page.wait_for_function("document.querySelector('.stage')?.dataset.state === 'ready'", timeout=20000)
        for t in times:
            url = page.evaluate("""(t) => {
              const e = window.envelopeDemo.engine;
              e.render(t);
              return e.canvas.toDataURL('image/png');
            }""", t)
            out[t] = np.asarray(Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))).convert("RGB"))
        b.close()
    return out


def record(results: list[dict], name: str, ok: bool, **details) -> None:
    results.append({"name": name, "result": "PASS" if ok else "FAIL", **details})
    print(("PASS " if ok else "FAIL ") + name + " " + json.dumps(details), flush=True)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    results: list[dict] = []

    # Prepare temp baseline copy with exact old src/engine.js
    base_dir = Path(tempfile.mkdtemp(prefix="m5-base-"))
    for sub in ("assets", "src"):
        shutil.copytree(ROOT / sub, base_dir / sub)
    shutil.copy2(ROOT / "index.html", base_dir / "index.html")
    old_engine = subprocess.check_output(["git", "show", f"{BASELINE_ENGINE_REF}:src/engine.js"], cwd=ROOT)
    (base_dir / "src" / "engine.js").write_bytes(old_engine)

    srv_base, url_base = serve(base_dir)
    srv_new, url_new = serve(ROOT)
    try:
        # 1. Pixel identity across 3 aspect ratios
        for label, (w, h), times in [
            ("exact-941x1672", (941, 1672), [0.00, 0.45, 0.78, 1.48, 2.40, 6.38, 7.15, 8.50, 10.80]),
            ("mobile-412x915", (412, 915), [0.00, 2.40, 7.15, 10.80]),
            ("desktop-1280x800", (1280, 800), [0.00, 7.15, 10.80]),
        ]:
            old_frames = capture_viewport(url_base, w, h, times)
            new_frames = capture_viewport(url_new, w, h, times)
            worst_px, worst_delta = 0, 0
            for t in times:
                diff = np.abs(old_frames[t].astype(np.int16) - new_frames[t].astype(np.int16))
                px = int(np.any(diff != 0, axis=2).sum())
                delta = int(diff.max())
                worst_px = max(worst_px, px)
                worst_delta = max(worst_delta, delta)
            record(results, f"pixel-identical-{label}", worst_px == 0,
                   times=times, worst_changed_px=worst_px, max_channel_delta=worst_delta)

        # 2. Staged scene loading lifecycle + early click + upgrade pixel identity + destroy cleanup
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            ctx = b.new_context(viewport={"width": 412, "height": 915}, device_scale_factor=2)
            page = ctx.new_page()
            pe, ce = [], []
            page.on("pageerror", lambda e: pe.append(str(e)))
            page.on("console", lambda m: ce.append(m.text) if m.type == "error" else None)

            def slow_deferred(route):
                if "hold-rim-ref07.webp" in route.request.url or "scene-static.webp" in route.request.url:
                    page.wait_for_timeout(350)
                route.continue_()

            page.route("**/assets/**", slow_deferred)
            page.goto(url_new + "/index.html?stagedScene=1", wait_until="domcontentloaded")
            page.wait_for_function("document.querySelector('.stage')?.dataset.state === 'ready'", timeout=20000)
            # Click immediately while deferred assets and scene upgrade are still in flight
            page.locator("#open-button").click()
            early_state = page.evaluate("window.envelopeDemo.engine.state")
            page.wait_for_function("window.envelopeDemo.engine.state === 'playing' || window.envelopeDemo.engine.state === 'complete'", timeout=20000)
            has_all = page.evaluate("""async () => {
              const e = window.envelopeDemo.engine;
              await e.sceneUpgradePromise;
              return {
                hasCard: !!e.assets.card,
                hasHoldRim: !!e.assets.holdRim,
                hasFlapBack: !!e.assets.flapBack,
                sceneSrc: e.assets.scene?.src || ''
              };
            }""")
            page.evaluate("window.envelopeDemo.engine.destroy()")
            after_destroy = page.evaluate("""() => {
              const e = window.envelopeDemo.engine;
              return {
                state: e.state,
                settle: !!e.settleComposite,
                card: !!e._cardArtworkCanvas,
                blur: !!e._ref08BlurredScene,
                bg: !!e._bgCache
              };
            }""")
            record(results, "staged-scene-early-click-upgrade-and-destroy",
                   early_state in ("preparing", "playing") and has_all["hasCard"] and has_all["hasHoldRim"]
                   and has_all["hasFlapBack"] and "scene-static.webp" in has_all["sceneSrc"]
                   and after_destroy["state"] == "destroyed" and not after_destroy["settle"]
                   and not after_destroy["card"] and not after_destroy["blur"] and not after_destroy["bg"]
                   and not pe and not ce,
                   early_state=early_state, has_all=has_all, after_destroy=after_destroy, page_errors=pe, console_errors=ce)
            ctx.close()

            # 3. Staged deferred failure -> clean error state without unhandled rejection
            ctx = b.new_context(viewport={"width": 412, "height": 915}, device_scale_factor=2)
            page = ctx.new_page()
            pe, ce = [], []
            page.on("pageerror", lambda e: pe.append(str(e)))
            page.route("**/hold-rim-ref07.webp", lambda r: r.abort())
            page.goto(url_new + "/index.html?stagedScene=1", wait_until="domcontentloaded")
            page.wait_for_function("document.querySelector('.stage')?.dataset.state === 'error'", timeout=20000)
            record(results, "staged-deferred-failure-no-unhandled-rejection", len(pe) == 0, page_errors=pe)
            ctx.close()
            b.close()
    finally:
        srv_base.shutdown()
        srv_new.shutdown()
        shutil.rmtree(base_dir, ignore_errors=True)

    fails = [r for r in results if r["result"] != "PASS"]
    (OUT / "M5_VERIFICATION.json").write_text(json.dumps({"results": results}, indent=2), encoding="utf-8")
    print(f"M5 verify: {len(results) - len(fails)}/{len(results)} PASS, {len(fails)} FAIL")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
