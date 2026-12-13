"""Generate Stage B card-envelope-camera continuity evidence and 30 FPS playback."""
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
OUT = ROOT / "qa/evidence/owner-visual-correction/stage-b"
OUT.mkdir(parents=True, exist_ok=True)
TS = [7.15, 7.55, 8.05, 8.50, 9.00, 9.50, 10.00, 10.80]


def render_frames(base_url, browser, timestamps):
    page = browser.new_page(viewport={"width": 941, "height": 1672}, device_scale_factor=1)
    page.goto(f"{base_url}/index.html", wait_until="networkidle")
    page.evaluate(
        """async () => {
        const c = document.createElement('canvas');
        c.width = 941; c.height = 1672;
        c.style.cssText = 'position:fixed;inset:0;width:941px;height:1672px;z-index:99999';
        document.body.innerHTML = '';
        document.body.appendChild(c);
        window.__testEngine = new DZEnvelopeEngine(c);
        await window.__testEngine.preload();
    }"""
    )
    frames = []
    states = []
    for t in timestamps:
        st = page.evaluate(
            f"""(t) => {{
            window.__testEngine.seek(t);
            const s = window.__testEngine.sample(t);
            return {{t, push: s.push, camScale: s.camScale, camX: s.camX, camY: s.camY,
                     cardFraming: s.cardFraming}};
        }}""",
            t,
        )
        raw = page.screenshot(type="png")
        arr = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
        frames.append(cv2.cvtColor(arr, cv2.COLOR_BGR2RGB))
        states.append(st)
    page.close()
    return frames, states


def render_playback(base_url, browser, out_mp4):
    page = browser.new_page(viewport={"width": 941, "height": 1672}, device_scale_factor=1)
    page.goto(f"{base_url}/index.html", wait_until="networkidle")
    page.evaluate(
        """async () => {
        const c = document.createElement('canvas');
        c.width = 941; c.height = 1672;
        c.style.cssText = 'position:fixed;inset:0;width:941px;height:1672px;z-index:99999';
        document.body.innerHTML = '';
        document.body.appendChild(c);
        window.__testEngine = new DZEnvelopeEngine(c);
        await window.__testEngine.preload();
    }"""
    )
    vw, vh = 540, 960
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    raw_mp4 = OUT / "tmp_raw.mp4"
    writer = cv2.VideoWriter(str(raw_mp4), fourcc, 30.0, (vw, vh))
    total = int(round(10.8 * 30)) + 1
    for i in range(total):
        t = min(10.8, i / 30.0)
        page.evaluate("(t) => window.__testEngine.seek(t)", t)
        png = page.screenshot(type="png")
        bgr = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR)
        writer.write(cv2.resize(bgr, (vw, vh), interpolation=cv2.INTER_AREA))
    writer.release()
    page.close()
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(raw_mp4), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", str(out_mp4)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    raw_mp4.unlink(missing_ok=True)


def main():
    srv, base_url = serve(ROOT)
    try:
        with sync_playwright() as p:
            browser = launch(p)
            after_frames, after_states = render_frames(base_url, browser, TS)
            render_playback(base_url, browser, OUT / "playback_stage_b_30fps.mp4")
            browser.close()
    finally:
        srv.shutdown()

    # Build strip image
    tw, th = 270, 480
    strip = Image.new("RGB", (tw * len(TS), th + 40), (24, 18, 16))
    draw = ImageDraw.Draw(strip)
    for idx, (t, img) in enumerate(zip(TS, after_frames)):
        tile = Image.fromarray(img).resize((tw, th), Image.Resampling.LANCZOS)
        strip.paste(tile, (idx * tw, 40))
        draw.text((idx * tw + 10, 12), f"t={t:.2f}s (Unified)", fill=(245, 232, 210))
    strip.save(OUT / "stage_b_continuity_strip.png")

    report = {
        "timestamps": TS,
        "states": after_states,
        "card_to_envelope_ratio_constant": all(
            abs(s["cardFraming"]["scaleX"] - 1.0) < 1e-9
            and abs(s["cardFraming"]["scaleY"] - 1.0) < 1e-9
            and abs(s["cardFraming"]["dx"]) < 1e-9
            and abs(s["cardFraming"]["dy"]) < 1e-9
            for s in after_states
        ),
    }
    (OUT / "stage_b_metrics.json").write_text(json.dumps(report, indent=2))
    print("Stage B evidence written:", json.dumps(report["card_to_envelope_ratio_constant"]))


if __name__ == "__main__":
    main()
