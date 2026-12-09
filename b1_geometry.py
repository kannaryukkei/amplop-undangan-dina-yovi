"""B1 geometry helpers: envelope silhouettes (velvet colour rule + robust straight-edge fits) and foliage matte
(green-leaf hue rule + seeded GrabCut for the burgundy blooms). Imported by prepare_assets_b1.py and qa/b1_checks.py."""
from pathlib import Path
import numpy as np, cv2
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parent
REF = ROOT / 'reference'
W, H = 941, 1672
ROI = (0, 1040, 620, 1672)  # x0,y0,x1,y1 foliage region of interest

def load_rgb(path):
    from PIL import Image
    return np.asarray(Image.open(path).convert('RGB')).astype(np.uint8)

def velvet_mask(a):
    a = a.astype(int); R, G, B = a[..., 0], a[..., 1], a[..., 2]
    return ((R - G) > 22) & ((B - G) > -6) & (R > 35)

def _clean(mask, y0=600, y1=1470):
    m = mask.copy(); m[:y0] = 0; m[y1:] = 0
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    lab, n = ndi.label(m)
    if n == 0: return m.astype(bool)
    sizes = ndi.sum(m, lab, range(1, n + 1)); m = lab == (1 + int(np.argmax(sizes)))
    return ndi.binary_fill_holes(m)

def _fit(u, v, iters=3):
    """fit v = m*u + c with outlier rejection"""
    u = np.asarray(u, float); v = np.asarray(v, float); keep = np.ones(len(u), bool)
    for _ in range(iters):
        m, c = np.polyfit(u[keep], v[keep], 1); r = np.abs(v - (m * u + c)); s = max(1.0, r[keep].std())
        keep = r < 2.5 * s
    m, c = np.polyfit(u[keep], v[keep], 1)
    return float(m), float(c)

def _intersect(lv, ht):
    """lv: x = ml*y + cl ; ht: y = mt*x + ct"""
    ml, cl = lv; mt, ct = ht
    x = (ml * ct + cl) / (1 - ml * mt); y = mt * x + ct
    return (x, y)

def silhouette_quad(a, left_rows=(870, 1060), right_rows=(840, 1300), top_cols=(220, 800), bot_cols=(340, 820), top=None):
    """Return dict(quad=[TL,TR,BR,BL], lines=...) for a closed envelope image `a`."""
    m = _clean(velvet_mask(a))
    L = []; R = []
    for y in range(left_rows[0], left_rows[1], 8):
        xs = np.where(m[y, 40:])[0]
        if len(xs): L.append((y, xs[0] + 40))
    for y in range(right_rows[0], right_rows[1], 8):
        xs = np.where(m[y, :])[0]
        if len(xs): R.append((y, xs[-1]))
    T = []; Bt = []
    for x in range(top_cols[0], top_cols[1], 8):
        ys = np.where(m[:, x])[0]
        if len(ys): T.append((x, ys[0])); Bt.append((x, ys[-1]))
    lv = _fit([p[0] for p in L], [p[1] for p in L]); rv = _fit([p[0] for p in R], [p[1] for p in R])
    ht = _fit([p[0] for p in T], [p[1] for p in T]) if top is None else (0.0, float(top))
    bt = _fit([p[0] for p in Bt if bot_cols[0] <= p[0] <= bot_cols[1]], [p[1] for p in Bt if bot_cols[0] <= p[0] <= bot_cols[1]])
    quad = [_intersect(lv, ht), _intersect(rv, ht), _intersect(rv, bt), _intersect(lv, bt)]
    return dict(quad=quad, mask=m, lines=dict(left=lv, right=rv, top=ht, bottom=bt))

def quad_mask(quad, shape=(H, W), aa=True):
    m = np.zeros(shape, np.uint8)
    cv2.fillPoly(m, [np.round(np.array(quad) * 16).astype(np.int32)], 255, lineType=cv2.LINE_AA, shift=4)
    return m.astype(np.float32) / 255.0

BLOOM_SEEDS = [
    [(0,1245),(20,1236),(60,1228),(110,1226),(150,1243),(200,1273),(232,1296),(238,1302),(228,1310),(205,1318),(170,1336),(135,1355),(112,1385),(100,1415),(95,1445),(85,1500),(0,1520)],
    [(60,1500),(75,1455),(100,1425),(130,1416),(170,1413),(215,1416),(245,1432),(262,1470),(250,1530),(235,1555),(180,1558),(120,1556),(70,1545)],
]

def leaf_mask(a):
    hsv = cv2.cvtColor(cv2.cvtColor(a, cv2.COLOR_RGB2BGR), cv2.COLOR_BGR2HSV)
    h = hsv[..., 0].astype(int) * 2; s = hsv[..., 1] / 255.0; v = hsv[..., 2] / 255.0
    g = (h >= 35) & (h <= 110) & (s > 0.20) & (v > 0.08)
    roi = np.zeros_like(g); x0, y0, x1, y1 = ROI; roi[y0:y1, x0:x1] = True; g &= roi
    g = cv2.morphologyEx(g.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    lab, n = ndi.label(g)
    keep = np.zeros_like(g, bool)
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        touches = sl[1].start <= 2 or sl[0].stop >= H - 2   # leaves touch left/bottom border; the seal ring does not
        if touches and (lab[sl] == i).sum() > 300: keep |= lab == i
    return keep

def foliage_matte(a, band=9, iters=6):
    """Foliage = hue-rule leaves + GrabCut-refined bloom seeds. Returns float matte 0..1 (full frame)."""
    leaves = leaf_mask(a)
    seed = np.zeros((H, W), np.uint8)
    for poly in BLOOM_SEEDS: cv2.fillPoly(seed, [np.array(poly, np.int32)], 255)
    seed = seed > 0
    x0, y0, x1, y1 = ROI
    inner = cv2.erode(seed.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * band + 1,) * 2)) > 0
    outer = cv2.dilate(seed.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * band + 1,) * 2)) > 0
    gc = np.full((H, W), cv2.GC_BGD, np.uint8)
    gc[outer] = cv2.GC_PR_BGD; gc[seed] = cv2.GC_PR_FGD; gc[inner] = cv2.GC_FGD
    gc[leaves] = cv2.GC_FGD
    bgr = cv2.cvtColor(a, cv2.COLOR_RGB2BGR)
    sub = gc[y0:y1, x0:x1].copy(); img = bgr[y0:y1, x0:x1].copy()
    bg = np.zeros((1, 65), np.float64); fg = np.zeros((1, 65), np.float64)
    cv2.grabCut(img, sub, None, bg, fg, iters, cv2.GC_INIT_WITH_MASK)
    res = np.zeros((H, W), bool); res[y0:y1, x0:x1] = (sub == cv2.GC_FGD) | (sub == cv2.GC_PR_FGD)
    res |= leaves
    res = cv2.morphologyEx(res.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    res = cv2.morphologyEx(res, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(bool)
    res = ndi.binary_fill_holes(res)
    return cv2.GaussianBlur(res.astype(np.float32), (0, 0), 0.8)
