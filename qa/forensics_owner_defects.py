#!/usr/bin/env python3
"""Phase A forensics: inspect assets and capture focused baseline strips for DEF-013..017."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "qa"))
import b2_cp2_checks as cp2  # noqa: E402

OUT = ROOT / "qa" / "evidence" / "owner-visual-correction" / "baseline"


def inspect_seal_assets() -> dict:
    report = {}
    for name in ("dz-seal.webp", "dz-seal-coin.webp"):
        im = np.asarray(Image.open(ROOT / "assets" / name).convert("RGBA"))
        a = im[..., 3]
        r, g, b = im[..., 0].astype(np.int16), im[..., 1].astype(np.int16), im[..., 2].astype(np.int16)
        trans = a == 0
        semi = (a > 0) & (a < 255)
        red_dom = (r - g > 20) & (r > 35)
        report[name] = {
            "shape": list(im.shape),
            "transparent_px": int(trans.sum()),
            "transparent_nonzero_rgb_px": int((trans & (im[..., :3].max(axis=2) > 0)).sum()),
            "transparent_red_dom_px": int((trans & red_dom).sum()),
            "semi_px": int(semi.sum()),
            "semi_red_dom_px": int((semi & red_dom).sum()),
            "opaque_red_dom_px": int(((a == 255) & red_dom).sum()),
            "semi_mean_rgb": [round(float(im[..., i][semi].mean()), 2) for i in range(3)] if semi.any() else None,
            "trans_mean_rgb": [round(float(im[..., i][trans & (im[..., :3].max(axis=2) > 0)].mean()), 2) for i in range(3)] if (trans & (im[..., :3].max(axis=2) > 0)).any() else None,
        }
    return report


def make_strip(frames: dict[float, np.ndarray], times: list[float], box: tuple[int, int, int, int], scale: int = 1) -> Image.Image:
    cw, ch = box[2] - box[0], box[3] - box[1]
    sw, sh = cw * scale, ch * scale
    strip = Image.new("RGB", (sw * len(times), sh + 28), (18, 13, 10))
    draw = ImageDraw.Draw(strip)
    for idx, t in enumerate(times):
        crop = Image.fromarray(frames[t]).crop(box)
        if scale != 1:
            crop = crop.resize((sw, sh), Image.Resampling.NEAREST)
        strip.paste(crop, (idx * sw, 28))
        draw.text((idx * sw + 8, 6), f"t={t:.3f}s", fill=(244, 232, 212))
    return strip


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    seal_report = inspect_seal_assets()
    print("SEAL ASSETS:", json.dumps(seal_report, indent=2))

    # Save visual diagnostics of dz-seal.webp & dz-seal-coin.webp (RGB, Alpha, Red-contamination mask)
    for name in ("dz-seal.webp", "dz-seal-coin.webp"):
        im = np.asarray(Image.open(ROOT / "assets" / name).convert("RGBA"))
        rgb = Image.fromarray(im[..., :3], "RGB").resize((312, 312), Image.Resampling.NEAREST)
        alpha = Image.fromarray(np.repeat(im[..., 3:4], 3, axis=2), "RGB").resize((312, 312), Image.Resampling.NEAREST)
        r, g = im[..., 0].astype(np.int16), im[..., 1].astype(np.int16)
        red_mask = ((r - g > 20) & (r > 35)).astype(np.uint8) * 255
        red_vis = np.zeros_like(im[..., :3])
        red_vis[..., 0] = red_mask
        red_vis[..., 1] = ((im[..., 3] > 0) & (im[..., 3] < 255)).astype(np.uint8) * 180
        red_img = Image.fromarray(red_vis, "RGB").resize((312, 312), Image.Resampling.NEAREST)
        panel = Image.new("RGB", (312 * 3, 312), (18, 13, 10))
        panel.paste(rgb, (0, 0))
        panel.paste(alpha, (312, 0))
        panel.paste(red_img, (624, 0))
        panel.save(OUT / f"asset_{name.replace('.webp', '')}_rgb_alpha_red.png")

    t_seal = [1.80, 1.90, 1.94, 1.98, 2.02, 2.06, 2.10, 2.166, 2.25, 2.40]
    t_shading = [5.70, 5.90, 6.10, 6.38, 6.60, 6.80, 7.00, 7.10, 7.12, 7.14, 7.15, 7.20, 7.30]
    t_zoom = [6.38, 7.15, 8.05, 8.50, 9.00, 9.50, 10.00, 10.80]
    t_corner = [0.00, 0.45, 0.78, 1.48, 1.90, 2.10, 2.40, 2.72, 6.38, 7.15, 8.50, 10.80]
    all_times = sorted(set(t_seal + t_shading + t_zoom + t_corner))

    frames = cp2.render(ROOT, tuple(all_times), [])

    # DEF-013: Seal opening/detachment strip (zoomed 2x around seal)
    make_strip(frames, t_seal, (350, 1040, 590, 1490), scale=2).save(OUT / "def013_seal_strip.png")

    # DEF-014: Extraction + final zoom-in strip
    zoom_strip = make_strip(frames, t_zoom, (0, 0, 941, 1672), scale=1)
    zoom_strip.resize((zoom_strip.width // 3, zoom_strip.height // 3), Image.Resampling.LANCZOS).save(OUT / "def014_zoom_strip.png")

    # DEF-015: Shading 5.70..7.30 strip + consecutive frame diffs (x8)
    make_strip(frames, t_shading, (80, 550, 860, 1240), scale=1).resize((len(t_shading) * 260, 230), Image.Resampling.LANCZOS).save(OUT / "def015_shading_strip.png")
    diff_pairs = []
    dw, dh = 780, 690
    diff_strip = Image.new("RGB", (260 * (len(t_shading) - 1), 230 + 28), (18, 13, 10))
    d_draw = ImageDraw.Draw(diff_strip)
    for i in range(len(t_shading) - 1):
        t0, t1 = t_shading[i], t_shading[i + 1]
        a = frames[t0][550:1240, 80:860].astype(np.int16)
        b = frames[t1][550:1240, 80:860].astype(np.int16)
        d = np.abs(a - b)
        diff_pairs.append({"pair": f"{t0:.2f}->{t1:.2f}", "mean_abs": round(float(d.mean()), 3), "max": int(d.max())})
        vis = Image.fromarray(np.clip(d * 6, 0, 255).astype(np.uint8), "RGB").resize((260, 230), Image.Resampling.LANCZOS)
        diff_strip.paste(vis, (i * 260, 28))
        d_draw.text((i * 260 + 8, 6), f"{t0:.2f}->{t1:.2f}", fill=(244, 232, 212))
    diff_strip.save(OUT / "def015_consec_diff_x6.png")

    # DEF-016: Upper-left envelope corner (3x enlarged)
    make_strip(frames, t_corner, (40, 750, 190, 900), scale=3).save(OUT / "def016_upper_left_corner_3x.png")

    summary = {"seal_assets": seal_report, "def015_consec_diffs": diff_pairs}
    (OUT / "forensics_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("DEF015 CONSEC DIFFS:", json.dumps(diff_pairs, indent=2))


if __name__ == "__main__":
    main()
