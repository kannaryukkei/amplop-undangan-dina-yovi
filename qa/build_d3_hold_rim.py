#!/usr/bin/env python3
"""Build a Ref07-derived, hold-only patch that covers the duplicated baked pocket rim."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(ROOT))
import prepare_assets_b1 as P  # noqa: E402
from b1_geometry import W, H, REF, load_rgb  # noqa: E402

OUT = P.AS / "hold-rim-ref07.webp"
REPORT_DIR = ROOT / "forensics" / "b2" / "envelope" / "d3"
X_RANGE = (252, 690)      # scene x range after adding a horizontal feather around the central rim patch.
X_CORE = (300, 643)       # full-strength central rim span; previous bounds remain fully covered.
HORIZONTAL_FEATHER = 48  # smooth 48 px fade at each side to avoid vertical texture seams.
CARD_X0, CARD_Y0 = 120, 560
CARD_W, CARD_H = 684, 612
CORE_ROWS = 30            # fully opaque band covers the old rim (~11.5 px below Ref07).
FEATHER_ROWS = 24         # feather blends the Ref07 velvet texture back into the original pocket.


def sha256(a: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def main() -> None:
    ref07 = load_rgb(REF / "07.webp")
    if ref07.shape != (H, W, 3) or (W, H) != (941, 1672):
        raise RuntimeError(f"Unexpected Ref07 dimensions: {ref07.shape}")

    crop = ref07[CARD_Y0:CARD_Y0 + CARD_H, CARD_X0:CARD_X0 + CARD_W]
    r, g, b = (crop[..., i].astype(np.int16) for i in range(3))
    paper = (r > 150) & (g > 125) & (b > 90) & ((g - b) > 10)
    closed = ndi.binary_closing(paper, structure=np.ones((3, 3), dtype=bool))
    labels, count = ndi.label(closed)
    if count == 0:
        raise RuntimeError("Ref07 card-paper component not detected")
    sizes = ndi.sum(closed, labels, range(1, count + 1))
    body = labels == (1 + int(np.argmax(sizes)))

    last_row = np.full(CARD_W, np.nan, dtype=np.float64)
    for x in range(CARD_W):
        ys = np.flatnonzero(body[:, x])
        if len(ys):
            last_row[x] = float(ys[-1])
    valid = np.isfinite(last_row)
    if int(valid.sum()) < int(CARD_W * 0.98):
        raise RuntimeError(f"Ref07 lower card edge incomplete: {int(valid.sum())}/{CARD_W} columns")
    last_row = np.interp(np.arange(CARD_W), np.flatnonzero(valid), last_row[valid])
    last_row = ndi.median_filter(last_row, size=3)

    # Full-scene RGBA patch. The alpha starts strictly below the detected paper
    # edge; the opaque core replaces the stale Ref04-derived rim and notch.
    # Feathering occurs only farther down the velvet face. The card itself is
    # never covered by this layer.
    overlay = np.zeros((H, W, 4), dtype=np.uint8)
    filled = 0
    horizontal_weights: dict[int, float] = {}
    for scene_x in range(X_RANGE[0], X_RANGE[1]):
        local_x = scene_x - CARD_X0
        if local_x < 0 or local_x >= CARD_W:
            continue
        if scene_x < X_CORE[0]:
            u = max(0.0, min(1.0, (scene_x - X_RANGE[0]) / HORIZONTAL_FEATHER))
            horizontal_weight = u * u * (3 - 2 * u)
        elif scene_x >= X_CORE[1]:
            u = max(0.0, min(1.0, (X_RANGE[1] - scene_x) / HORIZONTAL_FEATHER))
            horizontal_weight = u * u * (3 - 2 * u)
        else:
            horizontal_weight = 1.0
        horizontal_weights[scene_x] = horizontal_weight
        if horizontal_weight <= 0:
            continue
        edge_y = CARD_Y0 + int(round(last_row[local_x]))
        start_y = edge_y + 1
        end_y = min(H, start_y + CORE_ROWS + FEATHER_ROWS)
        for y in range(start_y, end_y):
            delta = y - edge_y
            if delta <= CORE_ROWS:
                vertical_alpha = 255
            else:
                vertical_alpha = int(round(255 * (1 - (delta - CORE_ROWS) / FEATHER_ROWS)))
            alpha = int(round(vertical_alpha * horizontal_weight))
            # Keep the fractional side feather below full opacity, even where rounding
            # would otherwise turn a 0.998x weight into 255 at the core boundary.
            if horizontal_weight < 1.0:
                alpha = min(alpha, 254)
            if alpha <= 0:
                continue
            overlay[y, scene_x, :3] = ref07[y, scene_x]
            overlay[y, scene_x, 3] = alpha
            filled += 1

    alpha = overlay[..., 3]
    core = alpha == 255
    if not core.any():
        raise RuntimeError("D3 hold-rim overlay has no opaque core")
    if np.any(core & (np.indices((H, W))[1] < X_CORE[0])) or np.any(core & (np.indices((H, W))[1] >= X_CORE[1])):
        raise AssertionError("D3 opaque core escaped its declared central span")
    if int(alpha[:, X_RANGE[0]].max()) != 0 or int(alpha[:, X_RANGE[1] - 1].max()) > 2:
        raise AssertionError("D3 horizontal feather does not reach zero at both patch endpoints")
    if not np.array_equal(overlay[..., :3][alpha > 0], ref07[alpha > 0]):
        raise AssertionError("D3 overlay RGB does not exactly come from Ref07")

    Image.fromarray(overlay, "RGBA").save(OUT, "WEBP", lossless=True, method=6, exact=True)
    decoded = np.asarray(Image.open(OUT).convert("RGBA"))
    if not np.array_equal(decoded, overlay):
        raise RuntimeError("D3 overlay failed lossless RGBA round-trip")

    notch_x = 473.5
    x0 = int(np.floor(notch_x))
    edge_at_notch = CARD_Y0 + float(np.interp(notch_x - CARD_X0, np.arange(CARD_W), last_row))
    report = {
        "status": "BUILT",
        "source": "reference/07.webp",
        "source_dimensions_wh": [W, H],
        "overlay_dimensions_wh": [W, H],
        "output": "assets/hold-rim-ref07.webp",
        "horizontal_scene_range_inclusive_exclusive": list(X_RANGE),
        "horizontal_full_strength_core_inclusive_exclusive": list(X_CORE),
        "horizontal_feather_px_each_side": HORIZONTAL_FEATHER,
        "horizontal_edge_alpha_samples": {
            str(x): round(float(horizontal_weights.get(x, 0.0)), 6)
            for x in (X_RANGE[0], X_RANGE[0] + 12, X_RANGE[0] + 24, X_CORE[0],
                      X_CORE[1] - 1, X_CORE[1], X_CORE[1] + 23, X_RANGE[1] - 1)
        },
        "paper_edge_detection": {
            "method": "largest 3x3-closed component using the approved Ref07 cream-paper threshold",
            "valid_columns": int(valid.sum()),
            "notch_x_scene": notch_x,
            "paper_edge_y_at_notch_x_scene": round(edge_at_notch, 3),
            "diagnostic_ref07_rim_y_scene": 1166.08,
            "rim_offset_below_detected_paper_edge_px": round(1166.08 - edge_at_notch, 3),
            "old_baked_rim_y_scene": 1177.58,
            "left_edge_y_scene": round(CARD_Y0 + float(last_row[X_RANGE[0] - CARD_X0]), 3),
            "right_edge_y_scene": round(CARD_Y0 + float(last_row[X_RANGE[1] - 1 - CARD_X0]), 3),
        },
        "alpha_profile": {
            "transparent_before_paper_edge": True,
            "opaque_core_rows_below_edge": CORE_ROWS,
            "feather_rows": FEATHER_ROWS,
            "opaque_pixels": int(core.sum()),
            "nonzero_pixels": int(np.count_nonzero(alpha)),
            "filled_pixels": int(filled),
            "min_max_alpha": [int(alpha.min()), int(alpha.max())],
        },
        "overlay_rgb_exactly_matches_ref07": True,
        "overlay_rgba_sha256": sha256(decoded),
        "source_ref07_sha256": sha256(ref07),
        "note": "Overlay only replaces velvet immediately below the Ref07 card edge. It never covers cream-card pixels; engine time-gates it to the hold and fades it out before the Ref08 push."
    }
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    (REPORT_DIR / "D3_HOLD_RIM_ASSET_REPORT.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    Image.fromarray(decoded, "RGBA").save(REPORT_DIR / "D3_HOLD_RIM_OVERLAY_PREVIEW.png")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
