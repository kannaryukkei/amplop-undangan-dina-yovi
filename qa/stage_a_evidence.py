#!/usr/bin/env python3
"""Stage A verification: 30fps playback, isolated seal strip, and B1 seal QA."""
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
OUT = ROOT / "qa" / "evidence" / "owner-visual-correction" / "stage-a"
sys.path.insert(0, str(ROOT / "qa"))
import b2_cp2_checks as cp2  # noqa: E402

W, H = 941, 1672


def to_rgb(data_url: str) -> np.ndarray:
    return np.asarray(Image.open(io.BytesIO(base64.b64decode(data_url.split(",", 1)[1]))).convert("RGB"))


import io


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    pb_dir = OUT / "pb_frames"
    pb_dir.mkdir(parents=True, exist_ok=True)

    srv, base = cp2.serve(ROOT)
    errors = []
    t_seal = [1.80, 1.90, 1.94, 1.98, 2.02, 2.06, 2.10, 2.166, 2.25, 2.40]
    try:
        with sync_playwright() as pw:
            browser = cp2.launch(pw)
            page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.goto(base + "/index.html", wait_until="load")
            page.wait_for_function("!!window.DZEnvelopeEngine", timeout=20000)
            page.evaluate("""async () => {
              const c = document.createElement('canvas');
              c.style.cssText = 'position:fixed;left:0;top:0;width:941px;height:1672px;z-index:9999';
              document.body.appendChild(c);
              window.__e = new window.DZEnvelopeEngine(c, {assetBase: 'assets/'});
              await window.__e.preload();
            }""")

            # 1. Seal isolation strip (Row 1: Normal | Row 2: Isolated on cream)
            cw, ch = 200, 440
            strip = Image.new("RGB", (cw * len(t_seal), ch * 2 + 60), (18, 13, 10))
            d = ImageDraw.Draw(strip)
            d.text((10, 6), "STAGE A — ROW 1: Normal Render | ROW 2: _drawSeal Isolated on Cream", fill=(244, 232, 212))
            burg_on_cream = []
            for i, t in enumerate(t_seal):
                u_n = page.evaluate("(t) => { window.__e.render(t); return window.__e.canvas.toDataURL('image/png'); }", t)
                u_oc = page.evaluate("""(t) => {
                  const e = window.__e;
                  const c = document.createElement('canvas'); c.width = 941; c.height = 1672;
                  const g = c.getContext('2d');
                  g.fillStyle = '#e8d9c3'; g.fillRect(0, 0, 941, 1672);
                  e._drawSeal(g, t);
                  return c.toDataURL('image/png');
                }""", t)
                im_n = Image.fromarray(to_rgb(u_n)).crop((370, 1050, 570, 1490))
                im_oc = Image.fromarray(to_rgb(u_oc)).crop((370, 1050, 570, 1490))
                oc = np.asarray(im_oc, dtype=np.int16)
                burg = ((oc[..., 0] - oc[..., 1]) > 20) & (oc[..., 1] < 55)
                burg_on_cream.append({"t": t, "burgundy_px_on_cream": int(burg.sum())})
                d.text((i * cw + 8, 28), f"t={t:.3f}s", fill=(220, 200, 170))
                strip.paste(im_n, (i * cw, 50))
                strip.paste(im_oc, (i * cw, 50 + ch + 10))
            strip.resize((strip.width // 2, strip.height // 2), Image.Resampling.LANCZOS).save(OUT / "stage_a_seal_strip.png")

            # 2. Full 30fps playback
            for idx in range(325):
                t = min(10.80, idx / 30.0)
                u = page.evaluate("(t) => { window.__e.render(t); return window.__e.canvas.toDataURL('image/png'); }", t)
                (pb_dir / f"frame_{idx:04d}.png").write_bytes(base64.b64decode(u.split(",", 1)[1]))
            browser.close()
    finally:
        srv.shutdown()

    mp4 = OUT / "playback_stage_a_30fps.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-framerate", "30", "-i", str(pb_dir / "frame_%04d.png"),
         "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", str(mp4)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    for f in pb_dir.glob("*.png"):
        f.unlink()
    pb_dir.rmdir()

    summary = {"errors": errors, "burgundy_on_cream": burg_on_cream, "mp4": str(mp4)}
    (OUT / "stage_a_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
