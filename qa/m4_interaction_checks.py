#!/usr/bin/env python3
"""M4 runtime, interaction, responsive, reduced-motion, and standalone QA checks."""
from __future__ import annotations

import functools
import http.server
import json
import socketserver
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "qa" / "evidence" / "finalization-m4"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def start_server():
    handler = functools.partial(QuietHandler, directory=str(ROOT))
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{port}"


def record(results: list[dict], name: str, ok: bool, **details) -> None:
    results.append({"name": name, "result": "PASS" if ok else "FAIL", **details})
    print(("PASS " if ok else "FAIL ") + name + " " + json.dumps(details), flush=True)


def attach_listeners(page):
    page_errors, console_errors, failed_reqs = [], [], []
    page.on("pageerror", lambda err: page_errors.append(str(err)))
    page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
    page.on("requestfailed", lambda r: failed_reqs.append(f"{r.url}: {r.failure}"))
    return page_errors, console_errors, failed_reqs


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    results: list[dict] = []
    httpd, base = start_server()

    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()

            # 1. Standalone bundle check
            ctx = browser.new_context(viewport={"width": 412, "height": 915}, device_scale_factor=2)
            page = ctx.new_page()
            pe, ce, fr = attach_listeners(page)
            standalone_uri = (ROOT / "dist" / "standalone.html").resolve().as_uri()
            page.goto(standalone_uri, wait_until="load")
            page.wait_for_function("document.querySelector('.stage')?.dataset.state === 'ready'", timeout=15000)
            info = page.evaluate("""() => ({
              state: window.envelopeDemo.engine.state,
              disabled: document.getElementById('open-button').disabled,
              assets: Object.keys(window.envelopeDemo.engine.assets).length
            })""")
            record(results, "standalone-bundle-loads-13-assets",
                   info["state"] == "ready" and not info["disabled"] and info["assets"] == 13 and not pe and not ce and not fr,
                   **info, page_errors=pe, console_errors=ce, failed_requests=fr)
            ctx.close()

            # 2. Full lifecycle, Enter/Escape, Replay, and cache release/rehydration
            ctx = browser.new_context(viewport={"width": 412, "height": 915}, device_scale_factor=2.625, has_touch=True)
            page = ctx.new_page()
            pe, ce, fr = attach_listeners(page)
            page.add_init_script("""(() => {
              window.__states = [];
              const obs = new MutationObserver(() => {
                const s = document.querySelector('.stage')?.dataset.state;
                if (s && window.__states[window.__states.length - 1] !== s) window.__states.push(s);
              });
              document.addEventListener('DOMContentLoaded', () => {
                const st = document.querySelector('.stage');
                if (st) obs.observe(st, {attributes: true, attributeFilter: ['data-state']});
              });
            })();""")
            page.goto(base + "/index.html", wait_until="domcontentloaded")
            page.wait_for_function("document.querySelector('.stage')?.dataset.state === 'ready'", timeout=20000)

            # Verify Escape skip during play
            page.locator("#open-button").tap()
            page.wait_for_function("window.envelopeDemo.engine.state === 'playing'", timeout=10000)
            page.keyboard.press("Escape")
            page.wait_for_function("window.envelopeDemo.engine.state === 'complete'", timeout=5000)
            after_skip = page.evaluate("""() => ({
              time: window.envelopeDemo.engine.time,
              replayVisible: document.getElementById('replay-button').classList.contains('visible'),
              controlsHidden: document.getElementById('controls').hidden,
              lateReleased: !window.envelopeDemo.engine._ref08BlurredScene && !window.envelopeDemo.engine._ref08FlapBlend,
              cardReleased: !window.envelopeDemo.engine._cardArtworkContext,
              settleReleased: !window.envelopeDemo.engine.settleComposite
            })""")
            record(results, "escape-skip-completes-and-releases-caches",
                   abs(after_skip["time"] - 10.8) < 1e-6 and after_skip["replayVisible"] and after_skip["controlsHidden"]
                   and after_skip["lateReleased"] and after_skip["cardReleased"] and after_skip["settleReleased"],
                   **after_skip)

            # Verify Replay after caches were released
            page.locator("#replay-button").tap()
            page.wait_for_function("window.envelopeDemo.engine.state === 'playing'", timeout=10000)
            page.wait_for_function("window.envelopeDemo.engine.time > 0.3", timeout=5000)
            page.keyboard.press("Escape")
            page.wait_for_function("window.envelopeDemo.engine.state === 'complete'", timeout=5000)

            # Verify Enter key start after reset (blur replay button first so Enter tests document keydown path)
            page.evaluate("document.activeElement?.blur(); window.envelopeDemo.engine.reset();")
            page.keyboard.press("Enter")
            page.wait_for_function("window.envelopeDemo.engine.state === 'playing' || window.envelopeDemo.engine.state === 'complete'", timeout=10000)
            if page.evaluate("window.envelopeDemo.engine.state === 'playing'"):
                page.keyboard.press("Escape")
            page.wait_for_function("window.envelopeDemo.engine.state === 'complete'", timeout=5000)

            states = page.evaluate("window.__states")
            expected_order = ["preview", "loading-secondary", "ready", "preparing", "playing", "complete"]
            in_order = all(s in states for s in expected_order)
            record(results, "lifecycle-states-replay-and-keyboard",
                   in_order and not pe and not ce and not fr,
                   observed_states=states, page_errors=pe, console_errors=ce, failed_requests=fr)
            ctx.close()

            # 3. Early-click / Enter during loading before ready
            ctx = browser.new_context(viewport={"width": 412, "height": 915}, device_scale_factor=2)
            page = ctx.new_page()
            pe, ce, fr = attach_listeners(page)
            def delay_deferred(route):
                if "hold-rim-ref07.webp" in route.request.url:
                    page.wait_for_timeout(400)
                route.continue_()
            page.route("**/assets/**", delay_deferred)
            page.goto(base + "/index.html", wait_until="domcontentloaded")
            page.wait_for_function("document.querySelector('.stage')?.dataset.state === 'loading-secondary'", timeout=15000)
            early = page.evaluate("""() => {
              const btn = document.getElementById('open-button');
              btn.click();
              document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter'}));
              return {disabled: btn.disabled, state: window.envelopeDemo.engine.state};
            }""")
            page.wait_for_function("document.querySelector('.stage')?.dataset.state === 'ready'", timeout=15000)
            record(results, "early-interaction-before-ready-safe",
                   early["disabled"] and early["state"] == "loading-secondary" and not pe and not ce,
                   early=early, page_errors=pe, console_errors=ce)
            ctx.close()

            # 4. Asset failure handling (no unhandled rejections)
            for label, target_file in [("critical-asset-failure-graceful", "scene-static.webp"),
                                       ("deferred-asset-failure-graceful", "hold-rim-ref07.webp")]:
                ctx = browser.new_context(viewport={"width": 412, "height": 915}, device_scale_factor=2)
                page = ctx.new_page()
                pe, ce, _ = attach_listeners(page)
                page.route(f"**/{target_file}", lambda r: r.abort())
                page.goto(base + "/index.html", wait_until="domcontentloaded")
                page.wait_for_function("document.querySelector('.stage')?.dataset.state === 'error'", timeout=15000)
                err_ui = page.evaluate("""() => ({
                  state: document.querySelector('.stage')?.dataset.state,
                  disabled: document.getElementById('open-button').disabled,
                  hint: document.getElementById('hint').textContent
                })""")
                record(results, label,
                       err_ui["state"] == "error" and err_ui["disabled"] and not pe,
                       **err_ui, uncaught_page_errors=pe, console_error_count=len(ce))
                ctx.close()

            # 5. prefers-reduced-motion: reduce
            ctx = browser.new_context(viewport={"width": 412, "height": 915}, device_scale_factor=2, reduced_motion="reduce")
            page = ctx.new_page()
            pe, ce, fr = attach_listeners(page)
            page.goto(base + "/index.html", wait_until="load")
            page.wait_for_function("document.querySelector('.stage')?.dataset.state === 'ready'", timeout=15000)
            page.locator("#open-button").click()
            page.wait_for_function("window.envelopeDemo.engine.state === 'complete'", timeout=5000)
            rm = page.evaluate("""() => ({
              reduceMotion: window.envelopeDemo.engine.reduceMotion,
              time: window.envelopeDemo.engine.time,
              replayVisible: document.getElementById('replay-button').classList.contains('visible')
            })""")
            record(results, "reduced-motion-completes-immediately",
                   rm["reduceMotion"] and abs(rm["time"] - 10.8) < 1e-6 and rm["replayVisible"] and not pe and not ce,
                   **rm)
            ctx.close()

            # 6. Responsive viewports (mobile portrait, tablet, desktop)
            for vp_name, vp, dpr, touch in [
                ("mobile-portrait-412x915", {"width": 412, "height": 915}, 2.625, True),
                ("tablet-768x1024", {"width": 768, "height": 1024}, 2, True),
                ("desktop-1280x800", {"width": 1280, "height": 800}, 1, False),
            ]:
                ctx = browser.new_context(viewport=vp, device_scale_factor=dpr, has_touch=touch)
                page = ctx.new_page()
                pe, ce, fr = attach_listeners(page)
                page.goto(base + "/index.html", wait_until="load")
                page.wait_for_function("document.querySelector('.stage')?.dataset.state === 'ready'", timeout=15000)
                layout = page.evaluate("""() => {
                  const stage = document.getElementById('stage').getBoundingClientRect();
                  const canvas = document.getElementById('envelope-canvas');
                  const btn = document.getElementById('open-button').getBoundingClientRect();
                  return {
                    stageW: Math.round(stage.width), stageH: Math.round(stage.height),
                    canvasW: canvas.width, canvasH: canvas.height,
                    btnInView: btn.top >= 0 && btn.bottom <= window.innerHeight && btn.width >= 100 && btn.height >= 44
                  };
                }""")
                record(results, f"responsive-layout-{vp_name}",
                       layout["stageW"] > 0 and layout["canvasW"] > 0 and layout["btnInView"] and not pe and not ce and not fr,
                       **layout)
                ctx.close()

            browser.close()
    finally:
        httpd.shutdown()

    failures = [r for r in results if r["result"] != "PASS"]
    summary = {"total": len(results), "pass": len(results) - len(failures), "fail": len(failures), "results": results}
    (OUT / "M4_INTERACTION_RESULTS.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"M4 summary: {summary['pass']}/{summary['total']} PASS, {summary['fail']} FAIL")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
