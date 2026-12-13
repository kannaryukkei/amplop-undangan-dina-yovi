#!/usr/bin/env python3
"""Generate complete owner visual correction review package in qa/evidence/owner-visual-correction/."""
from __future__ import annotations

import base64
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "qa"))
import b2_cp2_checks as cp2  # noqa: E402

OUT = ROOT / "qa" / "evidence" / "owner-visual-correction"
W, H = 941, 1672


def make_side_by_side(before_path: Path, after_path: Path, label: str, out_path: Path) -> None:
    b = Image.open(before_path).convert("RGB")
    a = Image.open(after_path).convert("RGB")
    w = max(b.width, a.width)
    panel = Image.new("RGB", (w, b.height + a.height + 64), (18, 13, 10))
    d = ImageDraw.Draw(panel)
    d.text((10, 8), f"BEFORE — {label}", fill=(240, 180, 160))
    panel.paste(b, (0, 30))
    d.text((10, b.height + 38), f"AFTER — {label}", fill=(180, 240, 180))
    panel.paste(a, (0, b.height + 64))
    panel.save(out_path)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    pb_dir = OUT / "playback_frames"
    pb_dir.mkdir(parents=True, exist_ok=True)

    # 1. Capture 30fps full playback (325 frames)
    srv, base = cp2.serve(ROOT)
    errors = []
    try:
        with sync_playwright() as pw:
            browser = cp2.launch(pw)
            page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.goto(base + "/index.html", wait_until="load")
            page.wait_for_function("!!window.DZEnvelopeEngine", timeout=30000)
            page.evaluate("""async () => {
              const c = document.createElement('canvas');
              c.style.cssText = 'position:fixed;left:0;top:0;width:941px;height:1672px;z-index:9999';
              document.body.appendChild(c);
              window.__e = new window.DZEnvelopeEngine(c, {assetBase: 'assets/'});
              await window.__e.preload();
            }""")
            for idx in range(325):
                t = min(10.80, idx / 30.0)
                url = page.evaluate("""(t) => {
                  window.__e.render(t);
                  return window.__e.canvas.toDataURL('image/png');
                }""", t)
                (pb_dir / f"frame_{idx:04d}.png").write_bytes(base64.b64decode(url.split(",", 1)[1]))
            browser.close()
    finally:
        srv.shutdown()

    mp4_after = OUT / "playback_after_30fps.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-framerate", "30",
            "-i", str(pb_dir / "frame_%04d.png"),
            "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
            str(mp4_after),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    # Contact sheet from 16 key timestamps
    checkpoints = [0.00, 0.45, 0.78, 1.48, 1.90, 2.40, 2.72, 3.55, 4.40, 5.50, 6.38, 7.15, 7.20, 8.05, 8.50, 10.80]
    tw, th = 235, 418
    sheet = Image.new("RGB", (tw * 4, (th + 26) * 4), (18, 13, 10))
    sd = ImageDraw.Draw(sheet)
    for i, t in enumerate(checkpoints):
        idx = min(324, round(t * 30))
        im = Image.open(pb_dir / f"frame_{idx:04d}.png").convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        x, y = (i % 4) * tw, (i // 4) * (th + 26)
        sheet.paste(im, (x, y + 26))
        sd.text((x + 8, y + 6), f"t={t:.2f}s", fill=(244, 232, 212))
    sheet.save(OUT / "contact_sheet_after.png")

    for f in pb_dir.glob("*.png"):
        f.unlink()
    pb_dir.rmdir()

    # 2. Before/after comparisons
    make_side_by_side(OUT / "baseline/def013_seal_strip.png", OUT / "after/def013_seal_strip.png", "DEF-013 Seal Opening & Detachment (1.80-2.40s)", OUT / "cmp_def013_seal.png")
    make_side_by_side(OUT / "baseline/def014_zoom_strip.png", OUT / "after/def014_zoom_strip.png", "DEF-014 Extraction & Final Zoom-In (6.38-10.80s)", OUT / "cmp_def014_zoom.png")
    make_side_by_side(OUT / "baseline/def015_consec_diff_x6.png", OUT / "after/def015_consec_diff_x6.png", "DEF-015 Consecutive Frame Diff x6 (5.70-7.30s)", OUT / "cmp_def015_shading_diff.png")
    make_side_by_side(OUT / "baseline/def016_upper_left_corner_3x.png", OUT / "after/def016_upper_left_corner_3x.png", "DEF-016 Upper-Left Corner 3x (0.00-10.80s)", OUT / "cmp_def016_corner.png")

    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Owner Visual Acceptance Review — Dina & Zulfan</title>
<style>
body{{margin:0;padding:24px;background:#16110e;color:#f4e8d4;font-family:system-ui,sans-serif;line-height:1.45}}
h1,h2{{color:#d0ad72}} .card{{background:#221a14;border:1px solid #4a3928;border-radius:10px;padding:16px;margin:18px 0}}
img,video{{max-width:100%;height:auto;border-radius:6px;display:block}}
</style></head><body>
<h1>Owner Visual Correction Review Package</h1>
<p>Branch: <code>fix/owner-visual-acceptance</code> | Browser errors during 325-frame capture: {len(errors)}</p>
<section class="card"><h2>Full Playback (After Fixes — 30 fps, 0.00–10.80s)</h2><video src="playback_after_30fps.mp4" controls loop muted playsinline style="max-height:720px"></video></section>
<section class="card"><h2>16-Checkpoint Contact Sheet (After Fixes)</h2><img src="contact_sheet_after.png"/></section>
<section class="card"><h2>DEF-013: Seal Red Artifacts (Before vs After)</h2><img src="cmp_def013_seal.png"/></section>
<section class="card"><h2>DEF-014: Letter Continuity &amp; Final Zoom-In (Before vs After)</h2><img src="cmp_def014_zoom.png"/><h3>t=10.80 vs Reference 08 (Ref | Engine | 50/50 Overlay)</h3><img src="after/cmp_10.80_vs_08.png"/></section>
<section class="card"><h2>DEF-015: 6–7s Shading &amp; Velocity Continuity (Before vs After Diff x6)</h2><img src="cmp_def015_shading_diff.png"/></section>
<section class="card"><h2>DEF-016: Upper-Left Envelope Corner 3x (Before vs After)</h2><img src="cmp_def016_corner.png"/></section>
</body></html>"""
    (OUT / "review.html").write_text(html, encoding="utf-8")
    print(json.dumps({"errors": errors, "mp4": str(mp4_after)}, indent=2))


if __name__ == "__main__":
    main()
