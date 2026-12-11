"""Task 1K flap-silhouette detector (read-only helper). Replaces the F2 'first burgundy run from y=400' detector, which latched
onto static non-flap pixels at y=400. Here: burgundy+dark mask -> closing -> 7x7 opening -> connected component seeded INSIDE the flap ->
dilate-and-intersect (restores the tip) -> hole fill, restricted to the flap window (rows Y_MIN..Y_MAX, cols X0..X1).
Per row only the contiguous run on the flap axis is used (curtain/pillar leaks that join far below are ignored).
Cross-checked per row by an independent luma-gradient edge. v2 overlays showed leaks into warm shadow / pillar lines, hence LUMA_MAX + opening."""
import numpy as np
from scipy import ndimage as ndi

X0, X1, Y_MIN, Y_MAX = 40, 900, 400, 796
SEED = (465, 700)            # (x, y) inside the open flap body in Ref04/05 and the engine
ROW_STEP = 6
MIN_W = 6
LUMA_MAX = 75                # warm shadowed background passes the chroma test; the flap is much darker

def flap_mask(img):
    r, g, b = (img[..., i].astype(np.int16) for i in range(3))
    return (r > 28) & (r < 150) & (g < 95) & (r > g * 1.35) & (r > b * 1.15) & ((r * 3 + g * 6 + b) // 10 < LUMA_MAX)

def component(img):
    sub = img[Y_MIN:Y_MAX + 9, X0:X1]   # +8 rows of padding: scipy closing erodes at the array border
    m = flap_mask(sub)
    m = ndi.binary_closing(m, np.ones((5, 5), bool))
    mo = ndi.binary_opening(m, np.ones((7, 7), bool))   # cuts thin leaks (pillar lines, shadow strips) before labelling
    lab, n = ndi.label(mo)
    sy, sx = SEED[1] - Y_MIN, SEED[0] - X0
    px = {str(y): [[int(v) for v in img[y, x]] for x in range(X0, 520, 8)] for y in (470, 560, 633)}   # raw RGB diagnostics, x = 40 + 8*i
    l = int(lab[sy, sx])
    if l == 0:
        ids = lab[:, sx][lab[:, sx] > 0]
        if not len(ids): return None, {'mask_px': int(m.sum()), 'seed_in_mask': False, 'components': int(n), 'px': px}
        l = int(np.bincount(ids).argmax())
    comp = ndi.binary_fill_holes(ndi.binary_dilation(lab == l, np.ones((3, 3), bool), iterations=4) & m)   # restore the tip trimmed by the opening
    return comp, {'mask_px': int(m.sum()), 'seed_in_mask': bool(m[sy, sx]), 'components': int(n), 'area': int(comp.sum()), 'px': px}

def _luma(img):
    return img[..., 0] * 0.299 + img[..., 1] * 0.587 + img[..., 2] * 0.114

def extents(comp, y):
    """Edges of the contiguous run nearest the flap axis (x=SEED[0]); must lie within 25 px of the axis. Isolated leaks beside the
    flap (curtain stem, window pillar) that join the component only far below are therefore ignored."""
    row = comp[y - Y_MIN].astype(np.int8)
    d = np.diff(np.r_[0, row, 0]); s = np.flatnonzero(d == 1); e = np.flatnonzero(d == -1)
    if not len(s): return None
    cx = SEED[0] - X0
    dist = [max(s[i] - cx, cx - (e[i] - 1), 0) for i in range(len(s))]
    k = int(np.argmin(dist))
    return (int(s[k] + X0), int(e[k] - 1 + X0)) if dist[k] <= 25 and e[k] - s[k] >= MIN_W else None

def grad_edge(L, y, x, side, win=10):
    row = L[y, max(x - win - 2, 0):x + win + 3]
    d = np.diff(row.astype(np.float64))
    lo = max(x - win, 0) - max(x - win - 2, 0)
    seg = d[lo:lo + 2 * win + 1]
    if not len(seg): return None
    k = int(seg.argmin() if side == 'L' else seg.argmax())   # left: bright->dark (neg); right: dark->bright (pos)
    return max(x - win, 0) + k + 1 if side == 'L' else max(x - win, 0) + k

def contour(img, ys=None):
    comp, info = component(img)
    out = {'info': info, 'crest': None, 'apex40': None, 'rows': [], 'grad_agree': None}
    if comp is None: return out, None
    for y in range(Y_MIN, Y_MAX + 1):
        e = extents(comp, y)
        if e: out['crest'] = [y, (e[0] + e[1]) // 2, e[1] - e[0] + 1]; break
    for y in range(Y_MIN, Y_MAX + 1):
        e = extents(comp, y)
        if e and e[1] - e[0] + 1 >= 40: out['apex40'] = [y, (e[0] + e[1]) // 2, e[1] - e[0] + 1]; break
    L = _luma(img); dl, dr = [], []
    for y in (ys or range(430, Y_MAX + 1, ROW_STEP)):
        e = extents(comp, y)
        if not e: out['rows'].append([y, None, None]); continue
        out['rows'].append([y, e[0], e[1]])
        gl, gr = grad_edge(L, y, e[0], 'L'), grad_edge(L, y, e[1], 'R')
        if gl is not None: dl.append(gl - e[0])
        if gr is not None: dr.append(gr - e[1])
    if dl and dr:
        out['grad_agree'] = {'mean_dl': round(float(np.mean(dl)), 2), 'mean_dr': round(float(np.mean(dr)), 2),
                             'max_abs': int(max(np.abs(dl + dr))), 'median_abs': round(float(np.median(np.abs(dl + dr))), 2)}
    return out, comp

def overlay(img, comps, colors, y0=420, y1=830, x0=60, x1=880):
    """Draw each contour (every 2 rows) on a copy of img and crop."""
    o = img.copy()
    for comp, col in zip(comps, colors):
        if comp is None: continue
        for y in range(Y_MIN, Y_MAX + 1, 2):
            e = extents(comp, y)
            if e:
                for x in e: o[y:y + 2, max(x - 1, 0):x + 2] = col
    return o[y0:y1, x0:x1]
