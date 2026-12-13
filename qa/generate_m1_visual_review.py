#!/usr/bin/env python3
"""Generate M1 visual review evidence package for Dina & Zulfan envelope."""
from __future__ import annotations

import base64
import functools
import http.server
import json
import socketserver
import subprocess
import threading
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "qa" / "evidence" / "finalization-m1"
W, H = 941, 1672

CHECKPOINTS = [
    (0.00, "01.webp", "Initial pose (t=0.00 vs Ref 01)"),
    (0.45, None, "Mid object settle (t=0.45)"),
    (0.78, "02.webp", "Settled closed pose (t=0.78 vs Ref 02)"),
    (1.48, "03.webp", "Flap lift start (t=1.48 vs Ref 03)"),
    (1.90, None, "Seal peel onset / flap opening (t=1.90)"),
    (2.40, "04.webp", "Seal landed / flap open (t=2.40 vs Ref 04)"),
    (2.72, "05.webp", "Early card extraction (t=2.72 vs Ref 05)"),
    (3.55, None, "Mid extraction (t=3.55)"),
    (4.40, None, "Mid extraction (t=4.40)"),
    (5.50, None, "Late extraction (t=5.50)"),
    (6.38, "06.webp", "Card near full reveal (t=6.38 vs Ref 06)"),
    (7.15, "07.webp", "Full card reveal + Ref07 hold rim (t=7.15 vs Ref 07)"),
    (7.20, None, "Hold plateau (t=7.20)"),
    (8.05, None, "Hold rim fade-out / push-in onset (t=8.05)"),
    (8.50, None, "Early camera push-in (t=8.50)"),
    (10.80, "08.webp", "Final push-in frame (t=10.80 vs Ref 08)"),
]

DETAIL_CROPS = [
    ("0.78_contact_shadow", 0.78, "02.webp", (60, 1340, 880, 1520), "Settled bottom contact shadow (t=0.78 vs Ref 02)"),
    ("0.78_upper_right_plate", 0.78, "02.webp", (620, 680, 941, 980), "Upper-right plate & envelope corner (t=0.78 vs Ref 02)"),
    ("0.78_closed_flap_interior", 0.78, "02.webp", (100, 790, 840, 1200), "Closed flap & interior shading (t=0.78 vs Ref 02)"),
    ("2.40_seal_and_pocket", 2.40, "04.webp", (260, 820, 680, 1500), "Detached seal & pocket mouth (t=2.40 vs Ref 04)"),
    ("6.38_card_and_pocket", 6.38, "06.webp", (100, 650, 840, 1200), "Card reveal & pocket V (t=6.38 vs Ref 06)"),
    ("7.15_hold_rim", 7.15, "07.webp", (240, 1080, 700, 1260), "Ref07 hold rim & card V apex (t=7.15 vs Ref 07)"),
    ("10.80_final_card_seal", 10.80, "08.webp", (0, 100, 941, 1672), "Final push-in composition (t=10.80 vs Ref 08)"),
]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def start_server():
    handler = functools.partial(QuietHandler, directory=str(ROOT))
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


def annotate(img: Image.Image, text: str) -> Image.Image:
    out = img.copy()
    draw = ImageDraw.Draw(out)
    draw.rectangle([0, 0, out.width, 34], fill=(18, 13, 10))
    draw.text((12, 10), text, fill=(244, 232, 212))
    return out


def make_comparison(ref_img: Image.Image, eng_img: Image.Image, label: str):
    r = np.asarray(ref_img, dtype=np.int16)
    e = np.asarray(eng_img, dtype=np.int16)
    abs_diff = np.abs(r - e)
    luma_r = 0.299 * r[..., 0] + 0.587 * r[..., 1] + 0.114 * r[..., 2]
    luma_e = 0.299 * e[..., 0] + 0.587 * e[..., 1] + 0.114 * e[..., 2]
    luma_diff = np.abs(luma_r - luma_e)

    overlay = Image.fromarray(np.clip((r + e) * 0.5, 0, 255).astype(np.uint8), "RGB")
    diff_x4 = Image.fromarray(np.clip(abs_diff * 4, 0, 255).astype(np.uint8), "RGB")

    panel_w, panel_h = W, H
    quad = Image.new("RGB", (panel_w * 4, panel_h + 34), (18, 13, 10))
    quad.paste(annotate(ref_img, f"REFERENCE — {label}"), (0, 0))
    quad.paste(annotate(eng_img, f"ENGINE — {label}"), (panel_w, 0))
    quad.paste(annotate(overlay, "50/50 OVERLAY"), (panel_w * 2, 0))
    quad.paste(annotate(diff_x4, "DIFF x4"), (panel_w * 3, 0))

    metrics = {
        "mean_abs_luma_diff": round(float(luma_diff.mean()), 3),
        "p95_luma_diff": round(float(np.percentile(luma_diff, 95)), 3),
        "p99_luma_diff": round(float(np.percentile(luma_diff, 99)), 3),
        "max_channel_diff": int(abs_diff.max()),
        "pct_pixels_gt_12": round(float((luma_diff > 12).mean() * 100), 2),
    }
    return quad, overlay, diff_x4, metrics


def main() -> None:
    import sys
    post_only = "--postprocess-only" in sys.argv
    OUT.mkdir(parents=True, exist_ok=True)
    frames_dir = OUT / "checkpoints"
    comp_dir = OUT / "comparisons"
    crops_dir = OUT / "crops"
    playback_dir = OUT / "playback_frames"
    for d in (frames_dir, comp_dir, crops_dir, playback_dir):
        d.mkdir(parents=True, exist_ok=True)

    console_errors = []
    page_errors = []
    failed_requests = []
    captured = {}

    if post_only:
        for t, _, _ in CHECKPOINTS:
            out_path = frames_dir / f"t_{t:05.2f}.png"
            captured[t] = Image.open(out_path).convert("RGB")
    else:
        httpd, port = start_server()
        url = f"http://127.0.0.1:{port}/index.html?debug=1"
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))
                page.on("requestfailed", lambda req: failed_requests.append(f"{req.url}: {req.failure}"))

                page.goto(url, wait_until="networkidle")
                page.wait_for_function("() => window.envelopeDemo?.engine?.state === 'ready'", timeout=30000)
                page.evaluate("""async () => {
                  const c = document.createElement('canvas');
                  c.id = 'm1-exact-canvas';
                  c.style.cssText = 'position:fixed;left:0;top:0;width:941px;height:1672px;z-index:9999';
                  document.body.appendChild(c);
                  window.__m1Engine = new window.DZEnvelopeEngine(c, {assetBase: 'assets/'});
                  await window.__m1Engine.preload();
                }""")

                # Capture 16 checkpoints
                for t, ref_name, desc in CHECKPOINTS:
                    data_url = page.evaluate("""(t) => {
                      const e = window.__m1Engine;
                      e.render(t);
                      return e.canvas.toDataURL('image/png');
                    }""", t)
                    out_path = frames_dir / f"t_{t:05.2f}.png"
                    out_path.write_bytes(base64.b64decode(data_url.split(",", 1)[1]))
                    captured[t] = Image.open(out_path).convert("RGB")

                # Capture 30 fps playback frames (0.00 to 10.80 = 325 frames)
                total_frames = 325
                for idx in range(total_frames):
                    t = min(10.80, idx / 30.0)
                    data_url = page.evaluate("""(t) => {
                      const e = window.__m1Engine;
                      e.render(t);
                      return e.canvas.toDataURL('image/png');
                    }""", t)
                    (playback_dir / f"frame_{idx:04d}.png").write_bytes(base64.b64decode(data_url.split(",", 1)[1]))

                browser.close()
        finally:
            httpd.shutdown()

        # Encode MP4 video using ffmpeg
        mp4_path = OUT / "playback_30fps.mp4"
        subprocess.run(
            [
                "ffmpeg", "-y", "-framerate", "30",
                "-i", str(playback_dir / "frame_%04d.png"),
                "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                str(mp4_path),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    # Generate comparisons & metrics
    metrics_report = {
        "console_errors": console_errors,
        "page_errors": page_errors,
        "failed_requests": failed_requests,
        "checkpoints": {},
    }

    for t, ref_name, desc in CHECKPOINTS:
        eng_img = captured[t]
        if ref_name:
            ref_img = Image.open(ROOT / "reference" / ref_name).convert("RGB")
            quad, _, _, m = make_comparison(ref_img, eng_img, desc)
            quad_small = quad.resize((quad.width // 2, quad.height // 2), Image.Resampling.LANCZOS)
            quad_small.save(comp_dir / f"cmp_{t:05.2f}_vs_{ref_name.replace('.webp', '')}.png")
            metrics_report["checkpoints"][f"{t:.2f}"] = {"reference": ref_name, "description": desc, **m}
        else:
            metrics_report["checkpoints"][f"{t:.2f}"] = {"reference": None, "description": desc}

    # Generate enlarged detail crops (2x nearest/lanczos side-by-side + diff x4)
    for name, t, ref_name, box, desc in DETAIL_CROPS:
        ref_crop = Image.open(ROOT / "reference" / ref_name).convert("RGB").crop(box)
        eng_crop = captured[t].crop(box)
        r = np.asarray(ref_crop, dtype=np.int16)
        e = np.asarray(eng_crop, dtype=np.int16)
        diff = Image.fromarray(np.clip(np.abs(r - e) * 4, 0, 255).astype(np.uint8), "RGB")
        cw, ch = ref_crop.size
        scale = 2 if cw <= 500 else 1
        sw, sh = cw * scale, ch * scale
        panel = Image.new("RGB", (sw * 3, sh + 34), (18, 13, 10))
        panel.paste(annotate(ref_crop.resize((sw, sh), Image.Resampling.NEAREST), f"REF {ref_name}"), (0, 0))
        panel.paste(annotate(eng_crop.resize((sw, sh), Image.Resampling.NEAREST), f"ENGINE t={t:.2f}"), (sw, 0))
        panel.paste(annotate(diff.resize((sw, sh), Image.Resampling.NEAREST), "DIFF x4"), (sw * 2, 0))
        panel.save(crops_dir / f"crop_{name}.png")

    # Build 4x4 timeline contact sheet
    thumb_w, thumb_h = 235, 418
    sheet = Image.new("RGB", (thumb_w * 4, (thumb_h + 28) * 4), (18, 13, 10))
    draw = ImageDraw.Draw(sheet)
    for idx, (t, ref_name, desc) in enumerate(CHECKPOINTS):
        col, row = idx % 4, idx // 4
        x0, y0 = col * thumb_w, row * (thumb_h + 28)
        thumb = captured[t].resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (x0, y0 + 28))
        label = f"t={t:.2f}s" + (f" (vs {ref_name})" if ref_name else "")
        draw.text((x0 + 8, y0 + 6), label, fill=(244, 232, 212))
    sheet.save(OUT / "contact_sheet.png")

    # Clean up raw 325 playback PNGs to keep evidence folder compact (MP4 is preserved)
    for f in playback_dir.glob("*.png"):
        f.unlink()
    playback_dir.rmdir()

    (OUT / "metrics.json").write_text(json.dumps(metrics_report, indent=2), encoding="utf-8")

    # Generate HTML visual review viewer
    html_rows = []
    for t, ref_name, desc in CHECKPOINTS:
        m = metrics_report["checkpoints"][f"{t:.2f}"]
        cmp_img = f"comparisons/cmp_{t:05.2f}_vs_{ref_name.replace('.webp', '')}.png" if ref_name else f"checkpoints/t_{t:05.2f}.png"
        stats = (
            f"Mean luma diff: {m['mean_abs_luma_diff']} | p99: {m['p99_luma_diff']} | Max ch: {m['max_channel_diff']} | >12 luma: {m['pct_pixels_gt_12']}%"
            if ref_name else "Intermediate frame (no direct keyframe)"
        )
        html_rows.append(
            f"<section class='card'><h3>t={t:.2f}s — {desc}</h3><p class='meta'>{stats}</p><img src='{cmp_img}' loading='lazy'/></section>"
        )
    crop_rows = [
        f"<section class='card'><h3>{desc}</h3><img src='crops/crop_{name}.png' loading='lazy'/></section>"
        for name, _, _, _, desc in DETAIL_CROPS
    ]
    review_html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>M1 Visual Review — Dina & Zulfan</title>
<style>
body{{margin:0;padding:24px;background:#16110e;color:#f4e8d4;font-family:system-ui,sans-serif;line-height:1.45}}
h1,h2,h3{{color:#d0ad72}} .meta{{color:#c7b8a3;font-size:14px}}
.card{{background:#221a14;border:1px solid #4a3928;border-radius:10px;padding:16px;margin:18px 0}}
img,video{{max-width:100%;height:auto;border-radius:6px;display:block}}
.badge{{display:inline-block;padding:2px 8px;border-radius:999px;font-size:12px;font-weight:700;margin-right:6px}}
.p0{{background:#8c1d18;color:#fff}} .p1{{background:#9a6700;color:#fff}} .p2{{background:#3b4d36;color:#fff}}
</style></head><body>
<h1>M1 Visual Baseline Review Package</h1>
<p class="meta">Branch: <code>finalization/release-candidate</code> | Console errors: {len(console_errors)} | Page errors: {len(page_errors)} | Failed requests: {len(failed_requests)}</p>
<section class="card">
  <h2>Consolidated Visual Findings Summary (for Owner Review)</h2>
  <ul>
    <li><span class="badge p1">P1</span><strong>D3 Hold-Rim Fade-Out Jump (t=8.00–8.05s) &amp; Push-In Groove (t=8.05–10.80s):</strong> <code>holdRim</code> fades out at t=8.00–8.05 while the card is stationary, revealing the stale lower pocket crease ~11 px below the V apex through t=10.80.</li>
    <li><span class="badge p1">P1</span><strong>Final Push-In Frame (t=10.80 vs Ref08):</strong> Card framing/text offset, unblurred <code>foreground-plants.webp</code> vs Ref08 bokeh, upper curtain/window blur contrast, and seal brightness/crop differences.</li>
    <li><span class="badge p1">P1</span><strong>Upper-Right Plate Trace &amp; Corner Slit (t=0.78–1.90s):</strong> Faint horizontal keyframe-01 edge band remains in <code>scene-static.webp</code> above the upper-right envelope edge, plus a small step at the top-right corner under <code>top-lip.webp</code>.</li>
    <li><span class="badge p1">P1</span><strong>Closed-Flap Doubled Crease &amp; Shading (t=0.78–1.90s vs Ref02/03):</strong> Open-pose pocket crease lines remain faintly visible just outside the closed flap edges; interior pocket velvet shading differs slightly from Ref02.</li>
    <li><span class="badge p1">P1</span><strong>Settled Contact Shadow (t=0.78 vs Ref02):</strong> Bottom contact shadow on the sunlit wooden table reads greyer and softer than Ref02.</li>
    <li><span class="badge p1">P1 / OWNER DECISION</span><strong>Early Reveal Sequence (t=1.98–2.10s):</strong> Follows B1-C7 Option A (paper V appears at 2.04s while flap is edge-on/closing and seal is mid-pocket). Requires owner confirmation on whether to keep Option A or refine timing.</li>
    <li><span class="badge p2">P2</span><strong>Detached Seal Contrast &amp; Card Side Borders (t=2.40–7.15s):</strong> Seal highlight/drop shadow is slightly softer than Ref04/07; 1–2 px dark edge line on card sides and sunlit pocket-band difference between Ref04-derived pocket and Ref07-derived hold rim.</li>
  </ul>
</section>
<section class="card"><h2>Full Playback (30 fps, 0.00s – 10.80s)</h2><video src="playback_30fps.mp4" controls loop muted playsinline style="max-height:720px"></video></section>
<section class="card"><h2>16-Checkpoint Timeline Contact Sheet</h2><img src="contact_sheet.png"/></section>
<section class="card"><h2>Critical Transition Strips</h2>
  <h3>Seal Peel / Fall &amp; V-Onset (t=1.900s – 2.400s)</h3><img src="transitions/seal_and_v_onset_strip.png"/>
  <h3>Hold-Rim Fade-Out &amp; Push-In Groove (t=7.150s – 10.800s)</h3><img src="transitions/hold_rim_fadeout_strip.png"/>
</section>
<h2>Keyframe Comparisons (Reference | Engine | 50/50 Overlay | Diff x4)</h2>
{''.join(html_rows)}
<h2>Enlarged Detail Crops</h2>
{''.join(crop_rows)}
</body></html>"""
    (OUT / "review.html").write_text(review_html, encoding="utf-8")
    print(json.dumps(metrics_report, indent=2))


if __name__ == "__main__":
    main()
