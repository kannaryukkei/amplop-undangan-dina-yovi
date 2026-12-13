#!/usr/bin/env python3
"""Capture a deterministic 30 fps review playback of the combined B2 D2+D3 envelope."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import time
from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "qa"))
import b2_cp2_checks as cp2  # noqa: E402

WIDTH, HEIGHT = 941, 1672
FPS = 30
END_TIME = 10.8
# Chosen for visual review, with extra density around paper reveal and D3 hold/fade.
KEYFRAME_TIMES = (
    0.00, 0.78, 1.90, 2.00, 2.10, 2.40, 2.72, 3.55, 4.40, 5.50,
    6.38, 6.80, 7.00, 7.10, 7.133, 7.167, 7.20, 7.50, 8.00, 8.033,
    8.067, 8.50, 9.50, 10.80,
)

RENDER_JS = """async (t) => {
  if (!window.__e) {
    const c = document.createElement('canvas');
    c.id = 'b2c';
    c.style.cssText = 'position:fixed;left:0;top:0;width:941px;height:1672px';
    document.body.appendChild(c);
    window.__e = new window.DZEnvelopeEngine(c, {assetBase: 'assets/'});
    await window.__e.preload();
  }
  window.__e.render(t);
  return true;
}"""


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def save_contact_sheet(frames: dict[int, Image.Image], out_path: Path) -> None:
    keys = sorted(frames)
    tile_w, image_h, label_h = 235, 418, 26
    cell_h = image_h + label_h
    cols = 4
    rows = math.ceil(len(keys) / cols)
    sheet = Image.new("RGB", (cols * tile_w, rows * cell_h), (25, 25, 25))
    draw = ImageDraw.Draw(sheet)
    for pos, idx in enumerate(keys):
        x = (pos % cols) * tile_w
        y = (pos // cols) * cell_h
        im = frames[idx].resize((tile_w, image_h), Image.Resampling.LANCZOS)
        sheet.paste(im, (x, y + label_h))
        draw.text((x + 8, y + 6), f"t={idx / FPS:.3f}s", fill=(245, 245, 245))
    sheet.save(out_path, quality=92)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    video_path = out / "combined-envelope-playback-30fps.mp4"
    contact_path = out / "combined-envelope-playback-contact-sheet.jpg"
    report_path = out / "PLAYBACK_CAPTURE.json"
    frame_count = int(round(END_TIME * FPS)) + 1
    key_indices = {int(round(t * FPS)) for t in KEYFRAME_TIMES}
    keyframes: dict[int, Image.Image] = {}
    browser_errors: list[str] = []
    writer = None
    started = time.monotonic()
    server, base = cp2.serve(ROOT)

    try:
        with sync_playwright() as pw:
            browser = cp2.launch(pw)
            page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=1)
            page.on("pageerror", lambda e: browser_errors.append(f"pageerror: {e}"))
            page.on("requestfailed", lambda r: browser_errors.append(f"requestfailed: {r.url}"))
            page.on("console", lambda m: browser_errors.append(f"console.error: {m.text}") if m.type == "error" else None)
            page.on("response", lambda r: browser_errors.append(f"HTTP {r.status}: {r.url}") if r.status >= 400 and not r.url.endswith("/favicon.ico") else None)
            page.goto(base + "/index.html", wait_until="load")
            page.wait_for_function("!!window.DZEnvelopeEngine", timeout=30000)

            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            # MP4 encoders expect even dimensions; pad one rightmost pixel only.
            writer = cv2.VideoWriter(str(video_path), fourcc, FPS, (WIDTH + 1, HEIGHT))
            if not writer.isOpened():
                raise RuntimeError("OpenCV could not open the MP4V video writer")

            for i in range(frame_count):
                t = round(i / FPS, 6)
                page.evaluate(RENDER_JS, t)
                png = page.locator("#b2c").screenshot(animations="disabled", timeout=20000)
                frame = np.asarray(Image.open(io.BytesIO(png)).convert("RGB"))
                if frame.shape != (HEIGHT, WIDTH, 3):
                    raise RuntimeError(f"unexpected playback frame shape at t={t}: {frame.shape}")
                padded = np.zeros((HEIGHT, WIDTH + 1, 3), dtype=np.uint8)
                padded[:, :WIDTH] = frame
                writer.write(cv2.cvtColor(padded, cv2.COLOR_RGB2BGR))
                if i in key_indices:
                    keyframes[i] = Image.fromarray(frame.copy())
            browser.close()
    finally:
        if writer is not None:
            writer.release()
        server.shutdown()

    if browser_errors:
        raise RuntimeError("browser errors during playback capture: " + "; ".join(browser_errors[:10]))
    if not video_path.exists() or video_path.stat().st_size < 100_000:
        raise RuntimeError("playback MP4 missing or implausibly small")

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError("encoded MP4 cannot be reopened")
    encoded_frames = int(round(cap.get(cv2.CAP_PROP_FRAME_COUNT)))
    encoded_fps = float(cap.get(cv2.CAP_PROP_FPS))
    encoded_w = int(round(cap.get(cv2.CAP_PROP_FRAME_WIDTH)))
    encoded_h = int(round(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    cap.release()
    if encoded_frames != frame_count or abs(encoded_fps - FPS) > 0.01 or (encoded_w, encoded_h) != (WIDTH + 1, HEIGHT):
        raise RuntimeError(
            f"encoded MP4 metadata mismatch: frames={encoded_frames}/{frame_count}, "
            f"fps={encoded_fps}, size={encoded_w}x{encoded_h}"
        )

    save_contact_sheet(keyframes, contact_path)
    report = {
        "status": "PASS",
        "capture_mode": "deterministic engine.render(t) sampled at uniform playback intervals",
        "timeline_start_s": 0.0,
        "timeline_end_s": END_TIME,
        "fps": FPS,
        "frames_expected": frame_count,
        "frames_encoded": encoded_frames,
        "source_dimensions_px": [WIDTH, HEIGHT],
        "encoded_dimensions_px": [encoded_w, encoded_h],
        "right_padding_px": 1,
        "duration_seconds": round(encoded_frames / encoded_fps, 4),
        "keyframe_times_requested_s": list(KEYFRAME_TIMES),
        "keyframe_times_encoded_s": [round(i / FPS, 3) for i in sorted(keyframes)],
        "browser_errors": browser_errors,
        "elapsed_capture_seconds": round(time.monotonic() - started, 2),
        "video_file": video_path.name,
        "video_size_bytes": video_path.stat().st_size,
        "video_sha256": sha256_file(video_path),
        "contact_sheet_file": contact_path.name,
        "contact_sheet_size_bytes": contact_path.stat().st_size,
    }
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
