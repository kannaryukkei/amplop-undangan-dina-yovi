#!/usr/bin/env python3
"""Stage A: Remove baked burgundy velvet ring from dz-seal.webp while preserving gold embossing."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]


def clean_seal(path: Path, target_alpha: np.ndarray | None = None) -> dict:
    im = np.asarray(Image.open(path).convert("RGBA")).copy()
    alpha = target_alpha.copy() if target_alpha is not None else im[..., 3].copy()
    rgb = im[..., :3].astype(np.float32)
    r, g = rgb[..., 0], rgb[..., 1]

    yy, xx = np.ogrid[:156, :156]
    rr = np.hypot(xx - 77.5, yy - 77.5)

    # Gold wax has warm amber RGB (g >= 55). Burgundy velvet has (r - g > 20) & (g < 55).
    burgundy = ((r - g) > 20) & (g < 55)
    # Clean gold rim source: opaque, not burgundy, and within the actual gold coin rim (r <= 62.5)
    clean_gold = (alpha >= 240) & (~burgundy) & (rr <= 62.5)
    _, indices = ndi.distance_transform_edt(~clean_gold, return_indices=True)
    nearest_rgb = rgb[indices[0], indices[1]]

    # Only replace:
    # 1) all transparent exterior pixels (alpha == 0) so bilinear sampling never bleeds velvet
    # 2) outer-rim burgundy contamination (rr >= 60.5 and burgundy, or semi-transparent outer edge rr >= 61.5 and (r - g > 14))
    replace_mask = (alpha == 0) | ((rr >= 60.5) & burgundy) | ((rr >= 61.5) & (alpha < 240) & ((r - g) > 14))
    rgb[replace_mask] = nearest_rgb[replace_mask]

    alpha[alpha < 24] = 0
    out = np.dstack([np.clip(np.round(rgb), 0, 255).astype(np.uint8), alpha])
    Image.fromarray(out, "RGBA").save(path, "WEBP", lossless=True, method=6, exact=True)

    im2 = np.asarray(Image.open(path).convert("RGBA"))
    r2, g2 = im2[..., 0].astype(np.int16), im2[..., 1].astype(np.int16)
    burg2 = ((r2 - g2) > 20) & (g2 < 55)
    return {
        "file": path.name,
        "replaced_px": int(replace_mask.sum()),
        "opaque_outer_burgundy_after": int(((im2[..., 3] > 0) & (rr >= 60.5) & burg2).sum()),
        "trans_burgundy_after": int(((im2[..., 3] == 0) & burg2).sum()),
    }


def main() -> None:
    coin_path = ROOT / "assets" / "dz-seal-coin.webp"
    seal_path = ROOT / "assets" / "dz-seal.webp"
    coin_alpha = np.asarray(Image.open(coin_path).convert("RGBA"))[..., 3]
    res_coin = clean_seal(coin_path, target_alpha=None)
    res_seal = clean_seal(seal_path, target_alpha=coin_alpha)
    print(json.dumps([res_coin, res_seal], indent=2))


if __name__ == "__main__":
    main()
