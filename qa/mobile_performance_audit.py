#!/usr/bin/env python3
"""Measure B2 envelope startup and real-time rendering under mobile Chromium emulation.

This is a repeatable CI proxy, not a substitute for testing on a physical Android device.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ASSET_FILES = (
    "scene-static.webp",
    "envelope-body-open.webp",
    "inner-mouth.webp",
    "front-pocket.webp",
    "foreground-plants.webp",
    "flap-front.webp",
    "flap-back.webp",
    "invitation-card-rect.webp",
    "invitation-card-shadow.webp",
    "hold-rim-ref07.webp",
    "dz-seal.webp",
    "dz-seal-coin.webp",
    "top-lip.webp",
)
VIEWPORT = {"width": 412, "height": 915}
DPR = 2.625
TIMELINE_SECONDS = 10.8

INSTRUMENTATION = r"""
(() => {
  const p = window.__mobilePerf = {
    previewAtMs: null,
    readyAtMs: null,
    firstCanvasFrameMs: null,
    longTasks: [],
    frameIntervalsMs: [],
    engineTickWorkMs: [],
    renderWorkMs: [],
    lastEngineFrameTimestamp: null,
    animationStartedAtMs: null,
    animationCompletedAtMs: null
  };

  if (window.CanvasRenderingContext2D) {
    const originalClearRect = CanvasRenderingContext2D.prototype.clearRect;
    CanvasRenderingContext2D.prototype.clearRect = function(...args) {
      if (this.canvas && this.canvas.id === 'envelope-canvas' && p.firstCanvasFrameMs === null) {
        p.firstCanvasFrameMs = performance.now();
      }
      return originalClearRect.apply(this, args);
    };
  }

  try {
    new PerformanceObserver((list) => {
      for (const entry of list.getEntries()) {
        p.longTasks.push({startTimeMs: entry.startTime, durationMs: entry.duration});
      }
    }).observe({entryTypes: ['longtask']});
  } catch (_) {}

  const observeReady = () => {
    const stage = document.querySelector('.stage');
    if (!stage) return;
    const mark = () => {
      if (stage.dataset.state === 'preview' && p.previewAtMs === null) {
        p.previewAtMs = performance.now();
      }
      if (stage.dataset.state === 'ready' && p.readyAtMs === null) {
        p.readyAtMs = performance.now();
      }
    };
    new MutationObserver(mark).observe(stage, {attributes: true, attributeFilter: ['data-state']});
    mark();
  };
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', observeReady, {once: true});
  } else {
    observeReady();
  }
})();
"""


def percentile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = (len(ordered) - 1) * q
    low = math.floor(index)
    high = math.ceil(index)
    if low == high:
        return round(ordered[low], 3)
    return round(ordered[low] * (high - index) + ordered[high] * (index - low), 3)


def distribution(values: list[float]) -> dict[str, Any]:
    if not values:
        return {"count": 0, "p50": None, "p95": None, "max": None, "mean": None}
    return {
        "count": len(values),
        "p50": percentile(values, 0.50),
        "p95": percentile(values, 0.95),
        "max": round(max(values), 3),
        "mean": round(statistics.fmean(values), 3),
    }


def get_asset_manifest() -> dict[str, Any]:
    rows = []
    for name in ASSET_FILES:
        path = ROOT / "assets" / name
        if not path.is_file():
            raise FileNotFoundError(f"Required runtime asset missing: {path}")
        with Image.open(path) as im:
            width, height = im.size
            fmt = im.format
        rows.append({
            "file": name,
            "bytes": path.stat().st_size,
            "dimensions": [width, height],
            "format": fmt,
        })
    return {
        "count": len(rows),
        "total_bytes": sum(row["bytes"] for row in rows),
        "total_kib": round(sum(row["bytes"] for row in rows) / 1024, 1),
        "largest_assets": sorted(rows, key=lambda row: row["bytes"], reverse=True)[:5],
        "files": rows,
    }


def summarize_frame_metrics(samples: dict[str, Any]) -> dict[str, Any]:
    intervals = samples.get("frameIntervalsMs", [])
    callbacks = samples.get("engineTickWorkMs", [])
    renders = samples.get("renderWorkMs", [])
    total_seconds = (
        (samples["animationCompletedAtMs"] - samples["animationStartedAtMs"]) / 1000
        if samples.get("animationCompletedAtMs") is not None
        and samples.get("animationStartedAtMs") is not None
        else None
    )
    average_interval = statistics.fmean(intervals) if intervals else None
    return {
        "wall_duration_seconds": round(total_seconds, 3) if total_seconds is not None else None,
        "observed_frame_intervals": distribution(intervals),
        "average_observed_fps": round(1000 / average_interval, 2) if average_interval else None,
        "intervals_over_20ms": sum(value > 20 for value in intervals),
        "intervals_over_33_3ms": sum(value > 33.3 for value in intervals),
        "intervals_over_50ms": sum(value > 50 for value in intervals),
        "engine_tick_work_ms": distribution(callbacks),
        "render_work_ms": distribution(renders),
    }


def canvas_surface_report() -> dict[str, Any]:
    return """() => {
      const engine = window.envelopeDemo && window.envelopeDemo.engine;
      const found = [];
      const seen = new Set();
      const add = (label, value) => {
        if (!(value instanceof HTMLCanvasElement) || seen.has(value)) return;
        seen.add(value);
        found.push({
          label,
          width: value.width,
          height: value.height,
          estimated_rgba_bytes: value.width * value.height * 4
        });
      };
      if (engine) {
        for (const key of Object.keys(engine)) add(key, engine[key]);
      }
      return {
        surfaces: found,
        estimated_rgba_bytes: found.reduce((sum, item) => sum + item.estimated_rgba_bytes, 0),
        estimated_rgba_mib: Number((found.reduce((sum, item) => sum + item.estimated_rgba_bytes, 0) / 1048576).toFixed(2))
      };
    }"""


def metric_value(metrics: list[dict[str, Any]], name: str) -> float | None:
    for item in metrics:
        if item.get("name") == name:
            return item.get("value")
    return None


def run_scenario(
    browser: Any,
    base_url: str,
    out: Path,
    name: str,
    cpu_throttle_rate: int,
    network_profile: str,
    render_dpr_override: float | None = None,
    staged_scene: bool = False,
) -> dict[str, Any]:
    context = browser.new_context(
        viewport=VIEWPORT,
        device_scale_factor=DPR,
        is_mobile=True,
        has_touch=True,
        locale="id-ID",
    )
    page = context.new_page()
    if render_dpr_override is not None:
        page.add_init_script(
            "Object.defineProperty(window, 'devicePixelRatio', "
            f"{{get: () => {render_dpr_override}}});"
        )
    page.add_init_script(INSTRUMENTATION)

    browser_errors: list[str] = []
    page.on("pageerror", lambda error: browser_errors.append(f"pageerror: {error}"))
    page.on("requestfailed", lambda request: browser_errors.append(f"requestfailed: {request.url}"))
    page.on("console", lambda message: browser_errors.append(f"console.error: {message.text}") if message.type == "error" else None)
    page.on("response", lambda response: browser_errors.append(f"HTTP {response.status}: {response.url}") if response.status >= 400 and not response.url.endswith("/favicon.ico") else None)

    cdp = context.new_cdp_session(page)
    cdp.send("Performance.enable")
    cdp.send("Network.enable")
    if cpu_throttle_rate > 1:
        cdp.send("Emulation.setCPUThrottlingRate", {"rate": cpu_throttle_rate})
    if network_profile == "slow-4g":
        cdp.send("Network.emulateNetworkConditions", {
            "offline": False,
            "latency": 150,
            "downloadThroughput": 1_600_000 / 8,
            "uploadThroughput": 750_000 / 8,
            "connectionType": "cellular4g",
        })

    started = time.monotonic()
    requests: list[dict[str, Any]] = []
    page.on("request", lambda request: requests.append({
        "url": request.url, "method": request.method, "resource_type": request.resource_type
    }))
    page.goto(base_url + "/index.html" + ("?stagedScene=1" if staged_scene else ""), wait_until="domcontentloaded", timeout=120_000)
    try:
        page.wait_for_function(
            "document.querySelector('.stage')?.dataset.state === 'ready'",
            timeout=120_000,
        )
    except PlaywrightTimeoutError as error:
        diagnostic = page.evaluate("""() => {
          const stage = document.querySelector('.stage');
          const canvas = document.querySelector('#envelope-canvas');
          const engine = window.envelopeDemo && window.envelopeDemo.engine;
          return {
            url: location.href,
            ready_state: document.readyState,
            stage_state: stage?.dataset.state ?? null,
            stage_class: stage?.className ?? null,
            canvas: canvas ? {width: canvas.width, height: canvas.height} : null,
            device_pixel_ratio: window.devicePixelRatio,
            mobile_perf: window.__mobilePerf ?? null,
            engine_present: !!engine,
            engine_state: engine?.state ?? null,
            engine_time: engine?.time ?? null,
            assets_loaded: engine?.assets ? Object.fromEntries(
              Object.entries(engine.assets).map(([key, value]) => [key, !!value])
            ) : null,
            resource_entries: performance.getEntriesByType('resource').map(entry => ({
              name: entry.name, duration_ms: Number(entry.duration.toFixed(1)),
              transfer_size: entry.transferSize
            }))
          };
        }""")
        diagnostic["browser_errors"] = browser_errors
        diagnostic["recent_requests"] = requests[-40:]
        diagnostic["elapsed_seconds"] = round(time.monotonic() - started, 2)
        out.mkdir(parents=True, exist_ok=True)
        (out / f"{name}-startup-timeout.json").write_text(
            json.dumps(diagnostic, indent=2) + "\\n", encoding="utf-8"
        )
        try:
            page.screenshot(path=str(out / f"{name}-startup-timeout.png"), timeout=10_000)
        except Exception as screenshot_error:
            diagnostic["screenshot_error"] = str(screenshot_error)
        raise RuntimeError(
            f"{name}: startup did not reach ready within 120s; "
            f"diagnostic={json.dumps(diagnostic, separators=(',', ':'))}"
        ) from error

    ready = page.evaluate("""() => {
      const nav = performance.getEntriesByType('navigation')[0];
      const resources = performance.getEntriesByType('resource')
        .filter(entry => entry.name.includes('/assets/'))
        .map(entry => ({
          url: new URL(entry.name).pathname,
          durationMs: Number(entry.duration.toFixed(2)),
          responseEndMs: Number(entry.responseEnd.toFixed(2)),
          transferSize: entry.transferSize,
          encodedBodySize: entry.encodedBodySize,
          decodedBodySize: entry.decodedBodySize
        }));
      const paint = performance.getEntriesByType('paint');
      return {
        previewAtMs: window.__mobilePerf.previewAtMs,
        readyAtMs: window.__mobilePerf.readyAtMs ?? performance.now(),
        firstCanvasFrameMs: window.__mobilePerf.firstCanvasFrameMs,
        navigation: nav ? {
          domContentLoadedMs: Number(nav.domContentLoadedEventEnd.toFixed(2)),
          loadEventMs: Number(nav.loadEventEnd.toFixed(2)),
          responseStartMs: Number(nav.responseStart.toFixed(2))
        } : null,
        firstContentfulPaintMs: (paint.find(entry => entry.name === 'first-contentful-paint') || {}).startTime ?? null,
        resources,
        longTasks: window.__mobilePerf.longTasks
      };
    }""")
    ready["preview_to_ready_ms"] = round(ready["readyAtMs"] - ready["previewAtMs"], 2) if ready["previewAtMs"] is not None else None
    ready["post_asset_processing_ms"] = round(
        ready["readyAtMs"] - max((row["responseEndMs"] for row in ready["resources"]), default=0),
        2,
    )
    ready["long_task_summary"] = {
        "count": len(ready["longTasks"]),
        "total_ms": round(sum(row["durationMs"] for row in ready["longTasks"]), 2),
        "max_ms": round(max((row["durationMs"] for row in ready["longTasks"]), default=0), 2),
        "over_100ms": sum(row["durationMs"] > 100 for row in ready["longTasks"]),
    }
    ready["resource_transfer_bytes"] = sum(row["transferSize"] for row in ready["resources"])
    ready["resource_decoded_bytes"] = sum(row["decodedBodySize"] for row in ready["resources"])
    ready["canvas_surfaces"] = page.evaluate(canvas_surface_report())

    out.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(out / f"{name}-initial.png"))

    page.evaluate("""() => {
      const engine = window.envelopeDemo.engine;
      const perf = window.__mobilePerf;
      const originalRender = engine.render.bind(engine);
      engine.render = (...args) => {
        const started = performance.now();
        try { return originalRender(...args); }
        finally { perf.renderWorkMs.push(performance.now() - started); }
      };
      const originalTick = engine._tick.bind(engine);
      engine._tick = (timestamp) => {
        if (perf.lastEngineFrameTimestamp !== null) {
          perf.frameIntervalsMs.push(timestamp - perf.lastEngineFrameTimestamp);
        }
        perf.lastEngineFrameTimestamp = timestamp;
        const started = performance.now();
        try { return originalTick(timestamp); }
        finally { perf.engineTickWorkMs.push(performance.now() - started); }
      };
      perf.renderStages = {};
      for (const method of ['_drawBackground', '_drawEnvelopeLayers', '_drawFlap', '_registeredCardArtwork', '_drawPocket', '_drawSeal', '_drawCurvedBackFlap', '_drawHoldRim']) {
        if (typeof engine[method] !== 'function') continue;
        const original = engine[method].bind(engine);
        engine[method] = (...args) => {
          const started = performance.now();
          try { return original(...args); }
          finally {
            const rows = perf.renderStages[method] || (perf.renderStages[method] = []);
            rows.push(performance.now() - started);
          }
        };
      }
      // Split _drawCard's own Canvas drawImage costs without touching engine code.
      const originalDrawCard = engine._drawCard.bind(engine);
      engine._drawCard = (ctx, ...args) => {
        const started = performance.now();
        const originalDrawImage = ctx.drawImage;
        ctx.drawImage = function(source, ...drawArgs) {
          const callStarted = performance.now();
          let label = 'other';
          if (source === engine.assets.cardShadow) label = 'card_shadow';
          else if (source === engine._cardArtworkCanvas) label = 'registered_card_artwork';
          else if (source === engine.assets.card) label = 'raw_card_artwork';
          try { return originalDrawImage.call(this, source, ...drawArgs); }
          finally {
            const rows = perf.renderStages['drawImage_' + label] || (perf.renderStages['drawImage_' + label] = []);
            rows.push(performance.now() - callStarted);
          }
        };
        try { return originalDrawCard(ctx, ...args); }
        finally {
          ctx.drawImage = originalDrawImage;
          const rows = perf.renderStages._drawCard_total || (perf.renderStages._drawCard_total = []);
          rows.push(performance.now() - started);
        }
      };
      // Attribute the expensive offscreen card-artwork work to its exact operation.
      const originalRegisteredArtwork = engine._registeredCardArtwork.bind(engine);
      engine._registeredCardArtwork = (...args) => {
        const target = engine._cardArtworkContext;
        if (!target) return originalRegisteredArtwork(...args);
        const originalDrawImage = target.drawImage;
        const originalClearRect = target.clearRect;
        const originalSetTransform = target.setTransform;
        const record = (name, started) => {
          const rows = perf.renderStages['card_cache_' + name] || (perf.renderStages['card_cache_' + name] = []);
          rows.push(performance.now() - started);
        };
        target.drawImage = function(source, ...drawArgs) {
          const started = performance.now();
          let label = 'other_source';
          if (source === engine._cardArtworkRgb) label = 'rgb_source';
          else if (source === engine.assets.cardShadow) label = 'shadow_mask';
          else if (source === engine.assets.card) label = 'card_mask';
          try { return originalDrawImage.call(this, source, ...drawArgs); }
          finally { record('draw_' + label, started); }
        };
        target.clearRect = function(...args) {
          const started = performance.now();
          try { return originalClearRect.apply(this, args); }
          finally { record('clear', started); }
        };
        target.setTransform = function(...args) {
          const started = performance.now();
          try { return originalSetTransform.apply(this, args); }
          finally { record('transform', started); }
        };
        try { return originalRegisteredArtwork(...args); }
        finally {
          target.drawImage = originalDrawImage;
          target.clearRect = originalClearRect;
          target.setTransform = originalSetTransform;
        }
      };
      perf.replayStages = [];
      perf.captureReplayTick = false;
      perf.replayFirstTickCacheFlags = null;
      for (const method of ['reset', '_buildSettleComposite', '_ensureLateCachesSync', '_buildCardArtworkCache']) {
        const original = engine[method].bind(engine);
        engine[method] = (...args) => {
          const started = performance.now();
          try { return original(...args); }
          finally { perf.replayStages.push({method, durationMs: performance.now() - started, atMs: performance.now()}); }
        };
      }
      const originalTickForReplay = engine._tick.bind(engine);
      engine._tick = (timestamp) => {
        if (perf.captureReplayTick && perf.replayFirstTickCacheFlags === null) {
          perf.replayFirstTickCacheFlags = {
            state: engine.state, time_seconds: engine.time,
            blurred_scene: !!engine._ref08BlurredScene,
            flap_blend: !!engine._ref08FlapBlend,
            card_context: !!engine._cardArtworkContext,
            settle_composite: !!engine.settleComposite,
            atMs: performance.now()
          };
        }
        return originalTickForReplay(timestamp);
      };
      const originalPlay = engine.play.bind(engine);
      engine.play = (...args) => {
        perf.animationStartedAtMs = performance.now();
        perf.lastEngineFrameTimestamp = null;
        const promise = originalPlay(...args);
        promise.then(() => { perf.animationCompletedAtMs = performance.now(); });
        return promise;
      };
    }""")
    page.locator("#open-button").click(timeout=10_000)
    page.wait_for_function(
        "document.querySelector('.stage')?.dataset.state === 'complete'",
        timeout=30_000,
    )
    page.screenshot(path=str(out / f"{name}-complete.png"))

    playback = page.evaluate("""() => ({
      frameIntervalsMs: window.__mobilePerf.frameIntervalsMs,
      engineTickWorkMs: window.__mobilePerf.engineTickWorkMs,
      renderWorkMs: window.__mobilePerf.renderWorkMs,
      animationStartedAtMs: window.__mobilePerf.animationStartedAtMs,
      animationCompletedAtMs: window.__mobilePerf.animationCompletedAtMs
    })""")
    playback_summary = summarize_frame_metrics(playback)
    playback_summary["render_stage_work_ms"] = page.evaluate("""() => {
      const result = {};
      for (const [name, values] of Object.entries(window.__mobilePerf.renderStages || {})) {
        const sorted = [...values].sort((a,b) => a-b);
        const at = q => sorted.length ? Number((sorted[(sorted.length-1)*q|0]).toFixed(3)) : null;
        result[name] = {
          count: values.length,
          total: Number(values.reduce((a,b)=>a+b,0).toFixed(3)),
          p50: at(.5),
          p95: at(.95),
          max: Number(Math.max(...values).toFixed(3))
        };
      }
      return result;
    }""")
    surfaces_after_playback = page.evaluate(canvas_surface_report())

    # A replay must recreate the released phase caches before ticking, then release
    # them again after the 10.8 s sequence completes.
    page.evaluate("window.__mobilePerf.captureReplayTick = true");
    page.locator("#replay-button").click(timeout=10_000)
    try:
        page.wait_for_function(
            "() => window.__mobilePerf.replayFirstTickCacheFlags !== null",
            timeout=20_000,
        )
    except PlaywrightTimeoutError as error:
        replay_diagnostic = page.evaluate("""() => {
          const e = window.envelopeDemo.engine, p = window.__mobilePerf;
          return {
            state: e.state, time_seconds: e.time,
            first_tick_cache_flags: p.replayFirstTickCacheFlags,
            cache_flags_at_timeout: {
              blurred_scene: !!e._ref08BlurredScene,
              flap_blend: !!e._ref08FlapBlend,
              card_context: !!e._cardArtworkContext,
              settle_composite: !!e.settleComposite
            },
            replay_stages: p.replayStages || [],
            late_cache_ready: e._lateCachesReady,
            late_cache_error: e._lateCacheError ? String(e._lateCacheError) : null,
            browser_errors: p.errors || []
          };
        }""")
        raise RuntimeError(f"{name}: replay did not reach first tick with cache evidence within 20s; diagnostic={replay_diagnostic}") from error
    replay_cache_rehydrated = page.evaluate("""() => {
      const flags = window.__mobilePerf.replayFirstTickCacheFlags;
      return {
        state: flags.state, time_seconds: flags.time_seconds,
        late_caches: flags.blurred_scene && flags.flap_blend,
        card_cache: flags.card_context, settle_cache: flags.settle_composite,
        first_tick_at_ms: flags.atMs
      };
    }""")
    page.wait_for_function(
        "document.querySelector('.stage')?.dataset.state === 'complete'",
        timeout=30_000,
    )
    replay_final_state = page.evaluate("""() => {
      const e = window.envelopeDemo.engine;
      return {
        state: e.state,
        time_seconds: e.time,
        late_caches_released: !e._ref08BlurredScene && !e._ref08FlapBlend,
        card_cache_released: !e._cardArtworkContext && !e._cardArtworkCanvas && !e._cardArtworkRgb,
        settle_cache_released: !e.settleComposite,
        canvas_surfaces: Object.keys(e).filter(k => e[k] instanceof HTMLCanvasElement).length
      };
    }""")
    replay_validation = {
        "cache_rehydrated_before_replay_ticks": bool(
            replay_cache_rehydrated["late_caches"]
            and replay_cache_rehydrated["card_cache"]
            and replay_cache_rehydrated["settle_cache"]
        ),
        "completed_full_timeline": replay_final_state["state"] == "complete"
            and abs(replay_final_state["time_seconds"] - TIMELINE_SECONDS) < 0.01,
        "phase_caches_released_again": bool(
            replay_final_state["late_caches_released"]
            and replay_final_state["card_cache_released"]
            and replay_final_state["settle_cache_released"]
        ),
        "rehydrated_state": replay_cache_rehydrated,
        "final_state": replay_final_state,
    }
    if not all((
        replay_validation["cache_rehydrated_before_replay_ticks"],
        replay_validation["completed_full_timeline"],
        replay_validation["phase_caches_released_again"],
    )):
        raise RuntimeError(f"{name}: replay/cache lifecycle validation failed: {replay_validation}")
    surfaces_after_replay = page.evaluate(canvas_surface_report())
    page.screenshot(path=str(out / f"{name}-replay-complete.png"))

    observed_intervals = playback_summary["observed_frame_intervals"]["count"]
    playback_summary["sample_quality"] = (
        "ADEQUATE" if observed_intervals >= 100 else "LOW_SAMPLE_COUNT"
    )
    playback_summary["sample_warning"] = (
        None if observed_intervals >= 100
        else f"Only {observed_intervals} frame intervals were captured; treat FPS and percentile estimates as low-confidence under this emulation."
    )
    cdp_metrics = cdp.send("Performance.getMetrics").get("metrics", [])
    js_heap_used = metric_value(cdp_metrics, "JSHeapUsedSize")
    js_heap_total = metric_value(cdp_metrics, "JSHeapTotalSize")

    result = {
        "scenario": name,
        "staged_scene_loading": staged_scene,
        "emulation": {
            "viewport_css_px": VIEWPORT,
            "device_scale_factor": DPR,
            "render_dpr_override": render_dpr_override,
            "effective_canvas_dpr_cap": render_dpr_override if render_dpr_override is not None else min(2, DPR),
            "mobile": True,
            "touch": True,
            "cpu_throttle_rate": cpu_throttle_rate,
            "network_profile": network_profile,
            "browser_version": browser.version,
        },
        "startup": ready,
        "playback": playback_summary,
        "replay_validation": replay_validation,
        "memory": {
            "js_heap_used_bytes_after_playback": js_heap_used,
            "js_heap_total_bytes_after_playback": js_heap_total,
            "canvas_surfaces_at_ready": ready["canvas_surfaces"],
            "canvas_surfaces_after_playback": surfaces_after_playback,
            "canvas_surfaces_after_replay": surfaces_after_replay,
        },
        "browser_errors": browser_errors,
        "scenario_elapsed_seconds": round(time.monotonic() - started, 2),
    }
    context.close()
    if browser_errors:
        raise RuntimeError(f"{name}: browser errors detected: " + "; ".join(browser_errors[:8]))
    return result


def write_markdown(report: dict[str, Any], path: Path) -> None:
    lines = [
        "# Mobile performance audit — B2 envelope",
        "",
        f"- Generated: {report['generated_at_utc']}",
        f"- Branch: {report['branch']}",
        f"- Tested commit: {report['tested_commit']}",
        "- Method: Chromium mobile emulation in GitHub Actions; not a physical-device benchmark.",
        "",
        "## Runtime asset weight",
        "",
        f"- {report['asset_manifest']['count']} images",
        f"- Total encoded image bytes: {report['asset_manifest']['total_kib']} KiB",
        "",
        "## Scenario results",
        "",
        "| Scenario | Preview (ms) | Ready (ms) | Preview→ready (ms) | Frame samples | Sample quality | Engine p95 interval (ms) | Average FPS | Render p95 (ms) | Canvas MiB after playback |",
        "|---|---:|---:|---:|---:|---|---:|---:|---:|---:|",
    ]
    for result in report["scenarios"]:
        startup = result["startup"]
        playback = result["playback"]
        lines.append(
            "| {name} | {preview} | {ready} | {preview_ready} | {samples} | {quality} | {p95} | {fps} | {render} | {canvas_mib} |".format(
                name=result["scenario"],
                preview=round(startup["firstCanvasFrameMs"], 1) if startup["firstCanvasFrameMs"] is not None else "n/a",
                ready=round(startup["readyAtMs"], 1),
                preview_ready=startup["preview_to_ready_ms"],
                samples=playback["observed_frame_intervals"]["count"],
                quality=playback["sample_quality"],
                p95=playback["observed_frame_intervals"]["p95"],
                fps=playback["average_observed_fps"],
                render=playback["render_work_ms"]["p95"],
                canvas_mib=result["memory"]["canvas_surfaces_after_playback"]["estimated_rgba_mib"],
            )
        )
    lines += [
        "",
        "## Replay and cache lifecycle",
        "",
        "The audit replays the full 10.8-second sequence after the first completion. It verifies that the settle, card and Ref08 caches are recreated before replay ticks, that replay reaches the complete state, and that all phase caches are released again.",
        "",
        "## Interpretation limits",
        "",
        "The viewport and touch mode emulate a mobile browser. CPU and network throttling are applied through Chromium DevTools Protocol. GitHub-hosted Linux Chromium is not an Android GPU or a representative handset; absolute FPS, memory and paint timings must be rechecked on real devices. Use these results to locate relative bottlenecks, not to claim a device-level pass.",
        "",
        "Scenarios with fewer than 100 frame intervals are retained as LOW_SAMPLE_COUNT; their FPS and percentile estimates are low-confidence rather than silently discarded.",
        "No renderer, geometry, source artwork, or production files were changed by this audit.",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=ROOT / "mobile-performance-output")
    parser.add_argument("--branch", default="audit/mobile-performance-baseline")
    parser.add_argument("--commit", default="unknown")
    args = parser.parse_args()

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    manifest = get_asset_manifest()
    scenarios = []

    class QuietHandler(__import__("http.server").server.SimpleHTTPRequestHandler):
        def log_message(self, *_: Any) -> None:
            pass

    import functools
    import http.server
    import socketserver
    import threading

    class ThreadingHTTPServer(socketserver.ThreadingTCPServer):
        allow_reuse_address = True
        daemon_threads = True

    handler = functools.partial(QuietHandler, directory=str(ROOT))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base_url = f"http://127.0.0.1:{server.server_address[1]}"

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
            scenarios.append(run_scenario(
                browser, base_url, out, "mobile-standard-baseline", 1, "unthrottled",
            ))
            scenarios.append(run_scenario(
                browser, base_url, out, "mobile-standard-staged", 1, "unthrottled", staged_scene=True,
            ))
            scenarios.append(run_scenario(
                browser, base_url, out, "mobile-constrained-baseline", 4, "slow-4g",
            ))
            scenarios.append(run_scenario(
                browser, base_url, out, "mobile-constrained-staged", 4, "slow-4g", staged_scene=True,
            ))
            browser.close()
    finally:
        server.shutdown()
        server.server_close()

    report = {
        "status": "MEASURED",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "branch": args.branch,
        "tested_commit": args.commit,
        "test_method": "Playwright Chromium mobile emulation; CPU x4 and throttled 4G scenario",
        "physical_device_test": False,
        "performance_thresholds": "informational only; no hard pass/fail FPS threshold on CI software rendering",
        "viewport_css_px": VIEWPORT,
        "device_scale_factor": DPR,
        "animation_duration_seconds": TIMELINE_SECONDS,
        "asset_manifest": manifest,
        "scenarios": scenarios,
    }
    (out / "MOBILE_PERFORMANCE_REPORT.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    write_markdown(report, out / "MOBILE_PERFORMANCE_SUMMARY.md")
    print(json.dumps(report, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
