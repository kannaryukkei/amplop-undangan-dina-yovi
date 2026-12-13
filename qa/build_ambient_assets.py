"""Build derivative Stage E ambient environment layers without modifying scene-static.webp."""
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"


def main():
    scene_bgr = cv2.imread(str(ASSETS / "scene-static.webp"), cv2.IMREAD_COLOR)
    plants_rgba = cv2.imread(str(ASSETS / "foreground-plants.webp"), cv2.IMREAD_UNCHANGED)
    assert scene_bgr is not None and plants_rgba is not None
    H, W = scene_bgr.shape[:2]

    # 1. Extract top hanging vines (x: 220..500, y: 0..192)
    vx0, vy0, vx1, vy1 = 220, 0, 500, 192
    vine_roi = scene_bgr[vy0:vy1, vx0:vx1].copy()
    b, g, r = cv2.split(vine_roi.astype(np.float32))
    luma = 0.114 * b + 0.587 * g + 0.299 * r
    yy, xx = np.mgrid[vy0:vy1, vx0:vx1]
    not_curtain = (xx >= 240) & (xx < (435 + yy * 0.62)) & (yy < 165)
    # Vines are noticeably darker & greener than the warm plaster arch (luma ~165-225)
    vine_core = ((luma < 128) & (r < 140) & not_curtain).astype(np.uint8) * 255
    vine_alpha = cv2.GaussianBlur(vine_core, (5, 5), 1.0)
    vine_rgba = np.dstack([cv2.cvtColor(vine_roi, cv2.COLOR_BGR2RGB), vine_alpha])
    Image.fromarray(vine_rgba, "RGBA").save(ASSETS / "ambient-vines.webp", "WEBP", quality=92, method=6)

    # 2. Extract right-side velvet drapery fold (x: 445..941, y: 0..900)
    dx0, dy0, dx1, dy1 = 445, 0, W, 900
    drap_roi = scene_bgr[dy0:dy1, dx0:dx1].copy()
    db, dg, dr = cv2.split(drap_roi.astype(np.float32))
    dluma = 0.114 * db + 0.587 * dg + 0.299 * dr
    dyy, dxx = np.mgrid[dy0:dy1, dx0:dx1]
    # Exact diagonal curtain edge: x >= 448 + y * 0.675 for y < 580, or x >= 838 below
    curtain_geom = np.where(dyy < 580, dxx >= (448 + dyy * 0.675), dxx >= 838)
    curtain_mask = (curtain_geom & (dluma < 145)).astype(np.uint8) * 255
    curtain_alpha = cv2.GaussianBlur(curtain_mask, (5, 5), 1.0)
    drap_rgba = np.dstack([cv2.cvtColor(drap_roi, cv2.COLOR_BGR2RGB), curtain_alpha])
    Image.fromarray(drap_rgba, "RGBA").save(ASSETS / "ambient-drapery.webp", "WEBP", quality=92, method=6)

    # 3. Build derivative scene-ambient-plate.webp
    # Inpaint behind vines and behind the upper edge of foreground-plants
    inpaint_mask = np.zeros((H, W), dtype=np.uint8)
    inpaint_mask[vy0:vy1, vx0:vx1] = cv2.dilate(vine_core, np.ones((7, 7), np.uint8))
    pa = plants_rgba[:, :, 3]
    inpaint_mask = np.maximum(inpaint_mask, cv2.dilate((pa > 30).astype(np.uint8) * 255, np.ones((9, 9), np.uint8)))
    plate_bgr = cv2.inpaint(scene_bgr, inpaint_mask, 7, cv2.INPAINT_NS)
    plate_rgb = cv2.cvtColor(plate_bgr, cv2.COLOR_BGR2RGB)
    Image.fromarray(plate_rgb, "RGB").save(ASSETS / "scene-ambient-plate.webp", "WEBP", quality=92, method=6)

    print(json.dumps({
        "ambient_vines_size": [vx1 - vx0, vy1 - vy0],
        "ambient_drapery_size": [dx1 - dx0, dy1 - dy0],
        "inpainted_pixels": int((inpaint_mask > 0).sum()),
    }))


if __name__ == "__main__":
    main()
