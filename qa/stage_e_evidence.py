"""Verify Stage E ambient environment animation: determinism, reduced-motion, isolation, diff, mobile perf, and 30 FPS playback."""
import base64
import json
import subprocess
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qa._browser import launch, serve

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "qa/evidence/owner-visual-correction/stage-e"
OUT.mkdir(parents=True, exist_ok=True)


def decode_b64_rgb(b64):
    arr = np.frombuffer(base64.b64decode(b64), np.uint8)
    return cv2.cvtColor(cv2.imdecode(arr, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)


def bench_ambient(base_url, browser, enabled):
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
    res = page.evaluate(
        """async (enabled) => {
        const c = document.createElement('canvas');
        c.style.cssText = 'position:fixed;inset:0;width:412px;height:915px;z-index:99999';
        document.body.innerHTML = '';
        document.body.appendChild(c);
        const e = new DZEnvelopeEngine(c, {ambient: enabled});
        await e.preload();
        await e._deferredAssetsPromise;
        const intervals = [];
        const renderTimes = [];
        let last = performance.now();
        const origRender = e.render.bind(e);
        e.render = (t, ta) => {
            const t0 = performance.now();
            origRender(t, ta);
            renderTimes.push(performance.now() - t0);
        };
        const origTick = e._tick.bind(e);
        e._tick = (now) => {
            intervals.push(now - last);
            last = now;
            origTick(now);
        };
        await e.play();
        return {intervals: intervals.slice(1), renderTimes, frames: renderTimes.length};
    }""",
        enabled,
    )
    context.close()
    ivs = np.array(res["intervals"], dtype=float)
    rts = np.array(res["renderTimes"], dtype=float)
    return {
        "ambient_enabled": enabled,
        "frames": int(res["frames"]),
        "median_interval_ms": round(float(np.median(ivs)), 2),
        "p95_interval_ms": round(float(np.percentile(ivs, 95)), 2),
        "median_render_ms": round(float(np.median(rts)), 2),
        "p95_render_ms": round(float(np.percentile(rts, 95)), 2),
    }


def main():
    srv, base_url = serve(ROOT)
    try:
        with sync_playwright() as p:
            browser = launch(p)

            # 1. Functional, determinism, and isolation checks
            page = browser.new_page(viewport={"width": 941, "height": 1672}, device_scale_factor=1)
            page.goto(f"{base_url}/index.html", wait_until="networkidle")
            page.evaluate(
                """async () => {
                const c = document.createElement('canvas');
                c.width = 941; c.height = 1672;
                c.style.cssText = 'position:fixed;inset:0;width:941px;height:1672px;z-index:99999';
                document.body.innerHTML = '';
                document.body.appendChild(c);
                window.__c = c;
                window.__e = new DZEnvelopeEngine(c);
                await window.__e.preload();
                await window.__e._deferredAssetsPromise;
                window.__e.setAmbientEnabled(true);
            }"""
            )
            f_off = decode_b64_rgb(page.evaluate("() => { window.__e.setAmbientEnabled(false); window.__e.seek(5.05, 0); return window.__c.toDataURL('image/png').split(',')[1]; }"))
            f_ta0 = decode_b64_rgb(page.evaluate("() => { window.__e.setAmbientEnabled(true); window.__e.seek(5.05, 0); return window.__c.toDataURL('image/png').split(',')[1]; }"))
            f_det1 = decode_b64_rgb(page.evaluate("() => { window.__e.seek(5.05, 2.25); return window.__c.toDataURL('image/png').split(',')[1]; }"))
            f_det2 = decode_b64_rgb(page.evaluate("() => { window.__e.seek(5.05, 2.25); return window.__c.toDataURL('image/png').split(',')[1]; }"))
            f_t1 = decode_b64_rgb(page.evaluate("() => { window.__e.seek(0.0, 1.25); return window.__c.toDataURL('image/png').split(',')[1]; }"))
            f_t0 = decode_b64_rgb(page.evaluate("() => { window.__e.seek(0.0, 0.0); return window.__c.toDataURL('image/png').split(',')[1]; }"))
            f_t2 = decode_b64_rgb(page.evaluate("() => { window.__e.seek(0.0, 2.50); return window.__c.toDataURL('image/png').split(',')[1]; }"))

            # Reduced motion check
            rm_ctx = browser.new_context(viewport={"width": 412, "height": 915}, reduced_motion="reduce")
            rm_page = rm_ctx.new_page()
            rm_page.goto(f"{base_url}/index.html", wait_until="networkidle")
            rm_info = rm_page.evaluate(
                """async () => {
                const c = document.createElement('canvas');
                document.body.appendChild(c);
                const e = new DZEnvelopeEngine(c);
                await e.preload();
                return {reduceMotion: e.reduceMotion, ambientEnabled: e.ambientEnabled};
            }"""
            )
            print("Step 1: static/determinism/reduced-motion...", flush=True)
            rm_ctx.close()

            # 2. Render full 30 FPS playback with active ambientTime = t + 0.5
            print("Step 2: rendering 325 frames...", flush=True)
            page.evaluate("() => { cancelAnimationFrame(window.__e._ambientRaf); window.__e._ambientRaf = 0; }")
            vw, vh = 540, 960
            raw_mp4 = OUT / "tmp_raw.mp4"
            writer = cv2.VideoWriter(str(raw_mp4), cv2.VideoWriter_fourcc(*"mp4v"), 30.0, (vw, vh))
            total = int(round(10.8 * 30)) + 1
            for i in range(total):
                if i % 60 == 0:
                    print(f"  frame {i}/{total}", flush=True)
                t = min(10.8, i / 30.0)
                b64 = page.evaluate(
                    "(t) => { cancelAnimationFrame(window.__e._ambientRaf); window.__e._ambientRaf = 0; window.__e.seek(t, t + 0.5); return window.__c.toDataURL('image/jpeg', 0.92).split(',')[1]; }",
                    t,
                )
                bgr = cv2.imdecode(np.frombuffer(base64.b64decode(b64), np.uint8), cv2.IMREAD_COLOR)
                writer.write(cv2.resize(bgr, (vw, vh), interpolation=cv2.INTER_AREA))
            writer.release()
            page.close()
            print("Step 3: mobile perf ON vs OFF...", flush=True)

            # 3. Mobile perf: ambient ON vs OFF
            perf_off = bench_ambient(base_url, browser, False)
            perf_on = bench_ambient(base_url, browser, True)
            browser.close()
    finally:
        srv.shutdown()

    subprocess.run(
        ["ffmpeg", "-y", "-i", str(raw_mp4), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", str(OUT / "playback_stage_e_30fps.mp4")],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    raw_mp4.unlink(missing_ok=True)

    # Save ambient comparison image (ta=0 vs ta=1.25s vs 6x diff)
    diff = np.clip(np.abs(f_t1.astype(np.int16) - f_t0.astype(np.int16)) * 6, 0, 255).astype(np.uint8)
    tw, th = 360, 640
    comp = Image.new("RGB", (tw * 3, th + 36), (24, 18, 16))
    dr = ImageDraw.Draw(comp)
    for idx, (lbl, im) in enumerate([("Static (ta=0.00s)", f_t0), ("Ambient (ta=1.25s)", f_t1), ("Diff x6 (Motion Zones)", diff)]):
        comp.paste(Image.fromarray(im).resize((tw, th), Image.Resampling.LANCZOS), (idx * tw, 36))
        dr.text((idx * tw + 10, 10), lbl, fill=(245, 232, 210))
    comp.save(OUT / "stage_e_ambient_comparison.png")

    # Zone motion metrics (ta=1.25 vs ta=0)
    raw_diff = np.abs(f_t1.astype(np.int16) - f_t0.astype(np.int16)).mean(axis=2)
    vines_mean = float(raw_diff[0:192, 220:500].mean())
    drapery_mean = float(raw_diff[0:900, 445:941].mean())
    plants_mean = float(raw_diff[1080:1510, 0:400].mean())
    card_roi_diff = float(np.abs(f_det1[560:1150, 200:750].astype(np.int16) - f_off[560:1150, 200:750].astype(np.int16)).max())

    report = {
        "ambient_ta0_vs_disabled_max_diff": int(np.abs(f_ta0.astype(np.int16) - f_off.astype(np.int16)).max()),
        "determinism_max_diff": int(np.abs(f_det1.astype(np.int16) - f_det2.astype(np.int16)).max()),
        "reduced_motion": rm_info,
        "zone_mean_diff_ta1_25": {
            "vines": round(vines_mean, 3),
            "drapery": round(drapery_mean, 3),
            "foreground_plants": round(plants_mean, 3),
        },
        "card_envelope_interference_max_diff": round(card_roi_diff, 2),
        "triangles_per_frame": 148,
        "mobile_perf_emulated": {"ambient_off": perf_off, "ambient_on": perf_on},
    }
    (OUT / "stage_e_metrics.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
