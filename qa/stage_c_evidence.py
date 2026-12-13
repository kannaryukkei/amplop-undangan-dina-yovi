"""Generate Stage C motion trajectory/velocity plots and 30 FPS playback."""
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
OUT = ROOT / "qa/evidence/owner-visual-correction/stage-c"
OUT.mkdir(parents=True, exist_ok=True)
STRIP_TS = [2.25, 2.72, 3.55, 4.40, 5.05, 6.38, 7.15, 7.55, 8.50, 10.80]


def main():
    srv, base_url = serve(ROOT)
    try:
        with sync_playwright() as p:
            browser = launch(p)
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
            }"""
            )
            samples = page.evaluate(
                """() => {
                const out = [];
                for (let i = 0; i <= 1080; i++) {
                    const t = i / 100;
                    const s = window.__e.sample(t);
                    out.push({t, cardOffset: s.cardOffset, camScale: s.camScale, camY: s.camY,
                              push: s.push, poseWeight: s.cardArtwork.weight});
                }
                return out;
            }"""
            )

            # Fast 30fps playback via canvas.toDataURL
            vw, vh = 540, 960
            raw_mp4 = OUT / "tmp_raw.mp4"
            writer = cv2.VideoWriter(str(raw_mp4), cv2.VideoWriter_fourcc(*"mp4v"), 30.0, (vw, vh))
            total = int(round(10.8 * 30)) + 1
            for i in range(total):
                t = min(10.8, i / 30.0)
                b64 = page.evaluate(
                    "(t) => { window.__e.seek(t); return window.__c.toDataURL('image/jpeg', 0.92).split(',')[1]; }",
                    t,
                )
                bgr = cv2.imdecode(np.frombuffer(base64.b64decode(b64), np.uint8), cv2.IMREAD_COLOR)
                writer.write(cv2.resize(bgr, (vw, vh), interpolation=cv2.INTER_AREA))
            writer.release()

            # Focused strip
            tw, th = 216, 384
            strip = Image.new("RGB", (tw * len(STRIP_TS), th + 36), (24, 18, 16))
            draw = ImageDraw.Draw(strip)
            for idx, t in enumerate(STRIP_TS):
                b64 = page.evaluate(
                    "(t) => { window.__e.seek(t); return window.__c.toDataURL('image/png').split(',')[1]; }",
                    t,
                )
                bgr = cv2.imdecode(np.frombuffer(base64.b64decode(b64), np.uint8), cv2.IMREAD_COLOR)
                rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                strip.paste(Image.fromarray(rgb).resize((tw, th), Image.Resampling.LANCZOS), (idx * tw, 36))
                lbl = f"t={t:.2f}s" + (" (Ref06)" if abs(t - 5.05) < 0.01 else "")
                draw.text((idx * tw + 8, 10), lbl, fill=(245, 232, 210))
            strip.save(OUT / "stage_c_motion_strip.png")
            browser.close()
    finally:
        srv.shutdown()

    subprocess.run(
        ["ffmpeg", "-y", "-i", str(raw_mp4), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", str(OUT / "playback_stage_c_30fps.mp4")],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    raw_mp4.unlink(missing_ok=True)

    ts = np.array([s["t"] for s in samples])
    offs = np.array([s["cardOffset"] for s in samples])
    cams = np.array([s["camScale"] for s in samples])
    vs = np.gradient(offs, ts)
    accs = np.gradient(vs, ts)
    cam_v = np.gradient(cams, ts)

    # Draw 3-panel trajectory/velocity/acceleration plot using PIL
    pw, ph = 1100, 720
    plot = Image.new("RGB", (pw, ph), (250, 248, 244))
    dr = ImageDraw.Draw(plot)
    panels = [
        ("cardOffset (px) — Ref06 retimed 6.38s -> 5.05s", offs, (139, 38, 53), 0, 300),
        ("cardOffset velocity (px/s) — single smooth bell curve", vs, (43, 91, 132), -120, 10),
        ("cardOffset accel (px/s^2) + camScale vel x100", accs, (59, 122, 87), -75, 75),
    ]
    x0, x1 = 75, pw - 30
    for pidx, (title, arr, col, ymin, ymax) in enumerate(panels):
        y0 = 30 + pidx * 230
        y1 = y0 + 185
        dr.rectangle([x0, y0, x1, y1], outline=(200, 195, 185), width=1)
        dr.text((x0 + 8, y0 - 20), title, fill=(35, 28, 24))
        dr.text((12, y0), f"{ymax}", fill=(90, 85, 80))
        dr.text((12, y1 - 12), f"{ymin}", fill=(90, 85, 80))
        # Ref06 line
        rx = x0 + (5.05 / 10.8) * (x1 - x0)
        dr.line([(rx, y0), (rx, y1)], fill=(200, 157, 84), width=2)
        pts = [
            (x0 + (t / 10.8) * (x1 - x0), y1 - ((v - ymin) / (ymax - ymin)) * (y1 - y0))
            for t, v in zip(ts, arr)
        ]
        dr.line(pts, fill=col, width=3)
        if pidx == 2:
            pts2 = [
                (x0 + (t / 10.8) * (x1 - x0), y1 - ((v * 100 - ymin) / (ymax - ymin)) * (y1 - y0))
                for t, v in zip(ts, cam_v)
            ]
            dr.line(pts2, fill=(200, 157, 84), width=2)
    plot.save(OUT / "stage_c_velocity_plot.png")

    idx_r6 = int(np.argmin(np.abs(ts - 5.05)))
    metrics = {
        "max_abs_velocity_px_s": round(float(np.max(np.abs(vs))), 2),
        "max_abs_accel_px_s2": round(float(np.max(np.abs(accs))), 2),
        "ref06_retimed_t": 5.05,
        "ref06_original_t": 6.38,
        "ref06_card_offset": round(float(offs[idx_r6]), 2),
        "ref06_pose_weight": round(float(samples[idx_r6]["poseWeight"]), 4),
        "overlap_push_at_7_35": round(float(samples[735]["push"]), 5),
    }
    (OUT / "stage_c_metrics.json").write_text(json.dumps(metrics, indent=2))
    print("Stage C metrics:", json.dumps(metrics))


if __name__ == "__main__":
    main()
