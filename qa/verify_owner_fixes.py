#!/usr/bin/env python3
"""Capture post-fix evidence for DEF-013..017 and compare against baseline & Ref08."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "qa"))
import b2_cp2_checks as cp2  # noqa: E402
from forensics_owner_defects import inspect_seal_assets, make_strip  # noqa: E402

OUT = ROOT / "qa" / "evidence" / "owner-visual-correction" / "after"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    seal_report = inspect_seal_assets()

    t_seal = [1.80, 1.90, 1.94, 1.98, 2.02, 2.06, 2.10, 2.166, 2.25, 2.40]
    t_shading = [5.70, 5.90, 6.10, 6.38, 6.60, 6.80, 7.00, 7.10, 7.12, 7.14, 7.15, 7.20, 7.30]
    t_zoom = [6.38, 7.15, 8.05, 8.50, 9.00, 9.50, 10.00, 10.80]
    t_corner = [0.00, 0.45, 0.78, 1.48, 1.90, 2.10, 2.40, 2.72, 6.38, 7.15, 8.50, 10.80]
    all_times = sorted(set(t_seal + t_shading + t_zoom + t_corner))

    frames = cp2.render(ROOT, tuple(all_times), [])

    make_strip(frames, t_seal, (350, 1040, 590, 1490), scale=2).save(OUT / "def013_seal_strip.png")
    zoom_strip = make_strip(frames, t_zoom, (0, 0, 941, 1672), scale=1)
    zoom_strip.resize((zoom_strip.width // 3, zoom_strip.height // 3), Image.Resampling.LANCZOS).save(OUT / "def014_zoom_strip.png")
    make_strip(frames, t_shading, (80, 550, 860, 1240), scale=1).resize((len(t_shading) * 260, 230), Image.Resampling.LANCZOS).save(OUT / "def015_shading_strip.png")

    diff_pairs = []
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

    make_strip(frames, t_corner, (40, 750, 190, 900), scale=3).save(OUT / "def016_upper_left_corner_3x.png")

    # Compare t=10.80 vs reference/08.webp
    ref08 = np.asarray(Image.open(ROOT / "reference" / "08.webp").convert("RGB"), dtype=np.int16)
    eng08 = frames[10.80].astype(np.int16)
    d08 = np.abs(ref08 - eng08)
    luma08 = np.abs((0.299 * ref08[..., 0] + 0.587 * ref08[..., 1] + 0.114 * ref08[..., 2]) - (0.299 * eng08[..., 0] + 0.587 * eng08[..., 1] + 0.114 * eng08[..., 2]))
    cmp08 = Image.new("RGB", (941 * 3, 1672), (18, 13, 10))
    cmp08.paste(Image.fromarray(ref08.astype(np.uint8)), (0, 0))
    cmp08.paste(Image.fromarray(eng08.astype(np.uint8)), (941, 0))
    cmp08.paste(Image.fromarray(np.clip((ref08 + eng08) * 0.5, 0, 255).astype(np.uint8)), (1882, 0))
    cmp08.resize((cmp08.width // 2, cmp08.height // 2), Image.Resampling.LANCZOS).save(OUT / "cmp_10.80_vs_08.png")

    summary = {
        "seal_assets": seal_report,
        "def015_consec_diffs": diff_pairs,
        "t10_80_vs_ref08": {
            "mean_abs_luma_diff": round(float(luma08.mean()), 3),
            "p95_luma_diff": round(float(np.percentile(luma08, 95)), 3),
            "pct_gt_12": round(float((luma08 > 12).mean() * 100), 2),
        },
    }
    (OUT / "after_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
