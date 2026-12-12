#!/usr/bin/env python3
"""Milestone B1 asset generator. NEVER run prepare_assets_r5.py for B1 (it re-encodes the plate lossy).

Rebuilds from the approved references 01/02/04/07 (no invented scene detail):
  assets/scene-static.webp        clean plate: gain-matched 01+02 composite, smooth always-covered fill, clean table
  assets/foreground-plants.webp   real foliage matte over the envelope footprint (pixels identical to the plate)
  assets/envelope-body-open.webp  velvet only, true silhouette alpha, hole repaired, foliage replaced by velvet
  assets/front-pocket.webp        velvet only, true silhouette alpha, foliage replaced by velvet
  assets/top-lip.webp             02's velvet rim above the hinge (closed pose)
flap-front / flap-back / inner-mouth / attached seal are preserved; a separate circular-alpha coin asset is generated for the tabletop pose. The card is extracted from ref07 with a true paper alpha silhouette.
Writes qa/b1-generator-report.json and debug images under qa/b1_debug/."""
import json, sys
from pathlib import Path
import numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi
import b1_geometry as G
from b1_geometry import W, H, REF, load_rgb, quad_mask, silhouette_quad, foliage_matte

ROOT = Path(__file__).resolve().parent; AS = ROOT / 'assets'; DBG = ROOT / 'qa' / 'b1_debug'; DBG.mkdir(parents=True, exist_ok=True)
SEAL04 = dict(box=(380, 1300, 580, 1500))
f32 = lambda a: a.astype(np.float32)
def gblur(a, s): return cv2.GaussianBlur(a, (0, 0), s)
def soft(m, s): return np.clip(gblur(m.astype(np.float32), s), 0, 1)
def dil(m, px): return cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*px+1, 2*px+1))) > 0
def dil_down(m, px):
    # OpenCV dilate takes the max over src(y + row - anchor_y): the anchor must be the LAST row to grow the mask downwards
    return cv2.dilate(m.astype(np.uint8), np.ones((px+1, 3), np.uint8), anchor=(1, px)) > 0

def push_pull(img, known):
    """Smoothly fill unknown pixels from known ones (multi-resolution push-pull). img HxWxC float, known HxW float 0..1"""
    img = f32(img); known = f32(known); C = [(img * known[..., None], known)]
    while min(C[-1][1].shape) > 4:
        c, w = C[-1]; C.append((cv2.pyrDown(c), cv2.pyrDown(w)))
    c, w = C[-1]; f = c / np.maximum(w[..., None], 1e-6)
    f = np.where(w[..., None] > 1e-6, f, f.reshape(-1, f.shape[-1]).mean(0))
    for c, w in reversed(C[:-1]):
        up = cv2.resize(f, (c.shape[1], c.shape[0]), interpolation=cv2.INTER_LINEAR)
        a = np.clip(w * 4, 0, 1)[..., None]; val = c / np.maximum(w[..., None], 1e-6)
        f = a * val + (1 - a) * up
    return f

def lowfreq_gain(src, ref, valid, sigma=45):
    v = f32(valid)[..., None]; num = gblur(f32(ref) * v, sigma); den = gblur(f32(src) * v, sigma); wt = gblur(v[..., 0], sigma)[..., None]
    g = (num + 1e-3) / (den + 1e-3); g = push_pull(g, np.clip(wt[..., 0] * 8, 0, 1))
    return np.clip(g, 0.80, 1.30)

def save_webp(arr, path, mode):
    Image.fromarray(arr, mode).save(path, 'WEBP', lossless=True, method=6, exact=False)

# B2-CP2 (D1 only): rounded card apex. These vertices must stay identical to the apex run of `target` in src/engine.js::_drawPocket
# (qa/b2_cp2_checks.py asserts the equality). Scene coordinates == Ref07 pixel coordinates.
D1_CARD_H = 612                      # 598 + 14 rows; the apex needs rows up to scene y=1165 (>= 606 rows), see CP2_PROGRESS.md
D1_X0, D1_X1 = 440, 510              # pixel columns 440..509 are rebuilt; all other columns keep the CP1 alpha/RGB
D1_GATE_X1 = 505                     # polyline-vs-Ref07 +-2 px guard covers x=440..504 (= formal acceptance window); x=505..509 sit on the unchanged shoulder segment (informational only)
D1_APEX_BOUNDARY = [(440, 1146), (446, 1152), (450, 1155), (454, 1159), (458, 1161), (462, 1162), (466, 1163), (470, 1164),
                    (474, 1164), (478, 1163), (482, 1163), (486, 1162), (490, 1161), (494, 1159), (498, 1157), (502, 1154), (510, 1147)]

def extend_card_apex_d1(K07, rgba598, rep):
    """Return the 684x612 card: rows/columns outside the D1 window are byte-identical to the 598-row asset (new rows are alpha 0).
    Inside the window the alpha edge is the engine's pocket-clip boundary plus a 1 px tuck (so only the clip defines the visible edge);
    RGB is real Ref07 paper down to its last paper row, then that row is replicated (no pocket-rim pixels are baked in)."""
    x0, y0, w = 120, 560, 684
    h_old = rgba598.shape[0]
    crop = K07[y0:y0 + D1_CARD_H, x0:x0 + w].copy()
    r, g, b = crop[..., 0].astype(np.int16), crop[..., 1].astype(np.int16), crop[..., 2].astype(np.int16)
    paper = (r > 150) & (g > 125) & (b > 90) & ((g - b) > 10)
    closed = ndi.binary_closing(paper, structure=np.ones((3, 3), dtype=bool))
    labels, count = ndi.label(closed)
    sizes = ndi.sum(closed, labels, range(1, count + 1))
    body = labels == (1 + int(np.argmax(sizes)))
    out = np.zeros((D1_CARD_H, w, 4), np.uint8)
    out[:h_old] = rgba598
    out[h_old:, :, :3] = 0
    bx = np.array([p[0] for p in D1_APEX_BOUNDARY], np.float64); by = np.array([p[1] for p in D1_APEX_BOUNDARY], np.float64)
    rows = (y0 + np.arange(D1_CARD_H, dtype=np.float64))
    last_rows, edges, inherited = {}, {}, {}
    for x in range(D1_X0, D1_X1):
        xl = x - x0
        ys = np.flatnonzero(body[:, xl])
        if not len(ys):
            raise ValueError(f"D1: no Ref07 paper in column {x}")
        last = int(ys[-1])                       # last paper row (local)
        L = y0 + last
        edge = float(np.interp(x + 0.5, bx, by)) + 1.0     # clip boundary + 1 px tuck (scene y)
        dev = (edge - 1.0) - (L + 1)
        if x < D1_GATE_X1 and abs(dev) > 2.0:
            raise ValueError(f"D1: polyline differs from Ref07 paper bottom by >2 px at x={x}: boundary {edge - 1:.2f} vs {L + 1}")
        if x >= D1_GATE_X1:
            inherited[x] = round(dev, 2)             # unchanged right-shoulder segment (500->540 line), deferred finding; recorded, not fixed
        if last + 1 >= D1_CARD_H or edge > y0 + D1_CARD_H - 1:
            raise ValueError(f"D1: card height {D1_CARD_H} is too small at x={x}")
        a_new = np.clip(edge - rows, 0, 1)
        a_old = out[:, xl, 3].astype(np.float64) / 255.0
        out[:, xl, 3] = np.round(np.maximum(a_old, a_new) * 255).astype(np.uint8)
        out[h_old:last + 1, xl, :3] = crop[h_old:last + 1, xl, :3]   # real Ref07 paper in the rows added below the old crop
        out[last + 1:, xl, :3] = crop[last, xl, :3]      # replicate the last real paper pixel downwards
        last_rows[x] = L; edges[x] = round(edge, 2)
    rep['d1_apex'] = {'height': D1_CARD_H, 'window_columns': [D1_X0, D1_X1 - 1], 'last_paper_row': {str(k): v for k, v in last_rows.items() if k % 10 == 0},
                      'alpha_edge_with_tuck': {str(k): v for k, v in edges.items() if k % 10 == 0},
                      'inherited_shoulder_deviation_px_x505_509': {str(k): v for k, v in inherited.items()}}
    return out

def rebuild_card_from_ref07(K07, rep):
    """Rebuild the card from the approved final keyframe, with alpha at its true paper silhouette.

    The previous invitation-card-rect asset carried opaque flat-cream pixels in the lower corners.
    They were rendered as two pale wedges beside the exposed card. Ref07 gives the intended paper
    boundary in the final pose; preserve its actual texture and discard everything outside that edge.
    """
    x0, y0, x1, y1 = 120, 560, 804, 1158
    crop = K07[y0:y1, x0:x1].copy()
    h, w = crop.shape[:2]
    if (w, h) != (684, 598):
        raise ValueError(f"Unexpected ref07 card crop size: {(w, h)}")
    r, g, b = crop[..., 0].astype(np.int16), crop[..., 1].astype(np.int16), crop[..., 2].astype(np.int16)
    paper = (r > 150) & (g > 125) & (b > 90) & ((g - b) > 10)
    # Lace/text create holes in the colour mask; close tiny gaps and retain only the connected paper body.
    closed = ndi.binary_closing(paper, structure=np.ones((3, 3), dtype=bool))
    labels, count = ndi.label(closed)
    if count == 0:
        raise ValueError("Could not detect the ref07 card body")
    sizes = ndi.sum(closed, labels, range(1, count + 1))
    card_component = labels == (1 + int(np.argmax(sizes)))
    edge = np.full(w, np.nan, np.float32)
    for x in range(w):
        ys = np.flatnonzero(card_component[:, x])
        if len(ys):
            edge[x] = float(ys[-1])
    valid = np.isfinite(edge)
    if int(valid.sum()) < int(w * 0.98):
        raise ValueError(f"Ref07 paper contour incomplete: {int(valid.sum())}/{w} columns")
    edge = np.interp(np.arange(w), np.flatnonzero(valid), edge[valid]).astype(np.float32)
    # Wider median rejects isolated lace pixels at the card's extreme side corners.
    edge = ndi.median_filter(edge, size=31)
    rows = np.arange(h, dtype=np.float32)[:, None]
    alpha = np.clip(edge[None, :] + 0.5 - rows, 0, 1)
    rgba = np.dstack([crop, np.round(alpha * 255).astype(np.uint8)])
    rgba = extend_card_apex_d1(K07, rgba, rep)
    save_webp(rgba, AS / 'invitation-card-rect.webp', 'RGBA')
    Image.fromarray(rgba, 'RGBA').save(DBG / 'card_mask_preview.png')
    rep['card_from_ref07'] = {
        'crop': [x0, y0, x1, y1], 'size': [w, rgba.shape[0]],
        'opaque_px': int((alpha > .5).sum()),
        'edge_samples': {str(x): round(float(edge[x]), 1)
                         for x in (0, 5, 20, 100, 220, 300, 342, 380, 420, 500, 580, 650, 669, 680, 683)}
    }

def rebuild_detached_seal(rep):
    """Extract the gold seal as a clean circular RGBA asset for its tabletop landing pose.

    dz-seal.webp includes the burgundy envelope surface around the medallion, which is correct
    while attached but becomes an obvious red halo when the seal moves onto the wooden table.
    Keep the original coin pixels and remove only the surrounding envelope plate.
    """
    src = Image.open(AS / 'dz-seal.webp').convert('RGBA')
    arr = np.asarray(src).copy()
    h, w = arr.shape[:2]
    if (w, h) != (156, 156):
        raise ValueError(f"Unexpected DZ seal source dimensions: {(w, h)}")
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = (w - 1) / 2, (h - 1) / 2
    radius = min(w, h) * 0.412
    # One-pixel antialiased edge. The radius follows the outer gold medallion rim,
    # excluding the burgundy envelope texture baked into the square source.
    alpha = np.clip(radius + 0.5 - np.hypot(xx - cx, yy - cy), 0, 1)
    arr[..., 3] = np.round(alpha * 255).astype(np.uint8)
    save_webp(arr, AS / 'dz-seal-coin.webp', 'RGBA')
    rep['detached_seal'] = {
        'source': 'assets/dz-seal.webp',
        'output': 'assets/dz-seal-coin.webp',
        'size': [w, h],
        'matte': 'antialiased circular alpha',
        'radius_px': round(float(radius), 2),
        'opaque_px': int((alpha >= .5).sum()),
        'corner_alpha_max': int(arr[0, 0, 3])
    }


def main():
    rep = {}
    K01, K02, K04, K07 = (load_rgb(REF / f'{k}.webp') for k in ('01', '02', '04', '07'))
    rebuild_card_from_ref07(K07, rep)
    rebuild_detached_seal(rep)
    s01 = silhouette_quad(K01); s02 = silhouette_quad(K02)
    # 04 body: left/right from 04's own fits, hinge y=812 at top, bottom = 02's bottom line (04's own edge sits ~15px higher; extended below)
    s04 = silhouette_quad(K04, top=812.0, bot_cols=(600, 820))
    ln = s04['lines']; b02 = s02['lines']['bottom']
    # right edge: 04's own right line sits 2-3 px right of 02's (measured, same method), and 02 is the settled frame the moving layers
    # must reproduce, so take 02's right line (as the bottom already does). The left edge keeps 04's fit.
    r02 = s02['lines']['right']
    quad04 = [G._intersect(ln['left'], (0.0, 812.0)), G._intersect(r02, (0.0, 812.0)),
              G._intersect(r02, b02), G._intersect(ln['left'], b02)]
    rep['quad01'] = [[round(x, 1), round(y, 1)] for x, y in s01['quad']]
    rep['quad02'] = [[round(x, 1), round(y, 1)] for x, y in s02['quad']]
    rep['quad04_body'] = [[round(x, 1), round(y, 1)] for x, y in quad04]
    m02 = G.foliage_matte(K02); m04 = G.foliage_matte(K04)
    rep['matte_px'] = dict(m02=int((m02 > .5).sum()), m04=int((m04 > .5).sum()))
    np.save(DBG / 'matte02.npy', m02.astype(np.float16))

    # ---------------- plate ----------------
    S02 = quad_mask(s02['quad']) > .5; S01 = quad_mask(s01['quad']) > .5
    # RIM: the fitted quads sit a few px inside the real rim highlight; a narrower margin leaves a ghost envelope outline in the plate
    RIM = 7
    A = dil(S02, RIM) | dil_down(S02, 14); B = dil(S01, RIM) | dil_down(S01, 14)
    fol_any = dil(np.maximum(m02, m04) > .3, 6)
    valid = ~(A | B | fol_any)
    gain = lowfreq_gain(K01, K02, valid)
    rep['gain_01_to_02_mean'] = [round(float(gain[..., i][valid].mean()), 3) for i in range(3)]
    K01g = np.clip(f32(K01) * gain, 0, 255)
    wA = soft(A, 2)[..., None]
    src = (1 - wA) * f32(K02) + wA * K01g          # exposed-in-01 pixels replace what 02 covers
    unknown = A & B                                 # covered in both keyframes: never visible in the settle sweep
    u_hard = dil(unknown, 2)
    fill = push_pull(src, 1.0 - f32(u_hard))
    u = soft(u_hard, 3)[..., None]
    plate = (1 - u) * src + u * fill
    # top lip: the 14px between the 02 envelope top and the engine hinge (y=812) is visible at t=0. A smooth fill reads as a blur band
    # against the sharp wall above, so continue the wall by reflecting the rows above the envelope top into the fill zone.
    mt, ct = s02['lines']['top']; ZH = 36
    ys, xs = np.mgrid[0:H, 0:W]; y0 = mt * xs + ct - 5
    dz = ys - y0; zone = unknown & (dz >= 0) & (dz < ZH)
    ysrc = np.clip(np.round(2 * y0 - ys), 0, H - 1).astype(int)
    refl = plate[ysrc, xs]; wz = (1 - np.clip(dz / ZH, 0, 1)); wz = (wz * wz * (3 - 2 * wz))[..., None] * zone[..., None]
    plate = plate * (1 - wz) + refl * wz
    # table under the envelope: smooth fill smears the wood grain and 01 brings its tilted contact shadow, so mirror
    # the real 02 table rows from below the masked zone
    mb, cb = s02['lines']['bottom']; ZB = 16
    y1 = mb * xs + cb + ZB
    wb = np.clip((ys - (mb * xs + cb) - 1) / 3.0, 0, 1) * (A & (ys < y1))
    wb = soft(wb, 1)[..., None] * (ys > mb * xs + cb)[..., None]
    plate = plate * (1 - wb) + plate[np.clip(np.round(2 * y1 - ys), 0, H - 1).astype(int), xs] * wb
    # keep foliage pixels from 02 exactly (static foliage in front of everything)
    fm = np.clip((m02 - 0.02) / 0.93, 0, 1)[..., None]   # fully static foliage pixels where the overlay is opaque
    plate = fm * f32(K02) + (1 - fm) * plate
    plate_u8 = np.clip(np.round(plate), 0, 255).astype(np.uint8)
    rep['plate'] = dict(unknown_px=int(unknown.sum()), a_px=int(A.sum()), b_px=int(B.sum()))
    save_webp(plate_u8, AS / 'scene-static.webp', 'RGB')

    # ---------------- plants overlay ----------------
    region = np.zeros((H, W), np.float32); region[:1500, :] = 1.0; region = gblur(region, 2)
    pa = np.clip(m02 * region, 0, 1)
    plants = np.dstack([K02, np.round(pa * 255).astype(np.uint8)])
    save_webp(plants, AS / 'foreground-plants.webp', 'RGBA')
    rep['plants_opaque_pct'] = round(100 * float((pa > .5).mean()), 2)

    # ---------------- cleaned 04 (seal gone, foliage -> velvet, hole filled) ----------------
    K04f = f32(K04).copy()
    x0, y0_, x1, y1 = SEAL04['box']
    gold = (K04[..., 0].astype(int) > 120) & (K04[..., 1].astype(int) > 80) & (K04[..., 2].astype(int) < 110) & ((K04[..., 0].astype(int) - K04[..., 2].astype(int)) > 60)
    gm = np.zeros((H, W), bool); gm[y0_:y1, x0:x1] = gold[y0_:y1, x0:x1]
    gm = ndi.binary_fill_holes(dil(gm, 3)); gm = dil(gm, 9)
    ring = dil(gm, 18) & ~gm & ~dil(m04 > .3, 8)
    g_loc = np.array([K04[..., i][ring].mean() / max(1, K02[..., i][ring].mean()) for i in range(3)])
    patch = np.clip(f32(K02) * g_loc, 0, 255); sw = soft(gm, 5)[..., None]
    K04f = (1 - sw) * K04f + sw * patch
    rep['seal04_px'] = int(gm.sum())
    # 04's velvet ends at y 1402..1409 (measured), 9..16 px above 02's bottom line, so the shared silhouette was filled with 04's
    # contact shadow and table (dark steps around the seal patch). Take 02's real bottom velvet (creases included) instead,
    # exposure-matched per column to the 04 velvet just above.
    ys, xs = np.mgrid[0:H, 0:W]; bottom = b02[0] * xs + b02[1]
    ref_rows = np.clip(np.round(bottom[0] - np.arange(24, 40)[:, None]), 0, H - 1).astype(int); cx = np.arange(W)
    col_gain = np.clip((K04f[ref_rows, cx].sum(0) + 1) / (f32(K02)[ref_rows, cx].sum(0) + 1), 0.75, 1.25)   # clamp: outside the envelope the ratio runs away
    col_gain = cv2.GaussianBlur(f32(col_gain)[None], (0, 0), 12, borderType=cv2.BORDER_REPLICATE)[0]
    src_y = np.minimum(ys, np.floor(bottom).astype(int) - 2)          # never sample 02's own contact shadow
    low_w = (np.clip((ys - (bottom - 24)) / 8.0, 0, 1) * (ys < bottom + 3))[..., None]
    K04f = (1 - low_w) * K04f + low_w * np.clip(f32(K02)[np.clip(src_y, 0, H - 1), xs] * col_gain[None], 0, 255)
    K04f = f32(K04f)
    SQ = quad_mask(quad04) > .5
    hsv4 = cv2.cvtColor(cv2.cvtColor(K04, cv2.COLOR_RGB2BGR), cv2.COLOR_BGR2HSV); h4 = hsv4[..., 0].astype(int) * 2; s4 = hsv4[..., 1] / 255.0
    loose_leaf = (h4 >= 20) & (h4 <= 125) & (s4 > .14)                     # yellow/green leaf fringe that the matte edge can leave behind
    base4 = (m04 > .25) | ((m02 > .25) & (low_w[..., 0] > 0))     # the bottom strip carries 02 pixels, so 02's foliage too
    fol4 = (dil(base4, 3) | (dil(base4, 30) & loose_leaf)) & dil(SQ, 8)
    known4 = ndi.binary_erosion(SQ, iterations=3) & ~dil(fol4, 3)           # fill ONLY from velvet inside the silhouette (no wall, no leaf)
    fv = push_pull(K04f, f32(known4)); rng = np.random.default_rng(2026)
    # real velvet grain: high-pass of a clean velvet patch, tiled, scaled by local brightness
    pt = K04f[1230:1380, 560:800]; hp = pt - gblur(pt, 2.6); hp = hp - hp.mean((0, 1), keepdims=True)
    tile = np.tile(hp, (H // hp.shape[0] + 2, W // hp.shape[1] + 2, 1))
    tile = np.roll(tile, (int(rng.integers(0, 150)), int(rng.integers(0, 240))), (0, 1))[:H, :W]
    lum = fv.mean(-1) / max(1.0, float(pt.mean())); grain = tile * np.clip(lum, .12, 1.3)[..., None]
    fw = soft(fol4, 1.5)[..., None]
    K04f = (1 - fw) * K04f + fw * (fv + grain)
    # hole band: baked card top edge at y~846. Replace with interior shade (dark mouth above -> pocket velvet below)
    ya, yb = 836, 870; xa, xb = 96, 836
    top = K04f[ya - 3:ya, xa:xb].mean(0); bot = K04f[yb:yb + 3, xa:xb].mean(0)
    t = np.clip((np.arange(ya, yb) - ya) / (yb - ya), 0, 1); t = (t * t * (3 - 2 * t))[:, None, None]
    band = top[None] * (1 - t) + bot[None] * t + rng.normal(0, 1.4, (yb - ya, xb - xa, 1)).astype(np.float32)
    edge = np.ones(xb - xa, np.float32); e = 12; edge[:e] = np.linspace(0, 1, e); edge[-e:] = np.linspace(1, 0, e)
    K04f[ya:yb, xa:xb] = (1 - edge[None, :, None]) * K04f[ya:yb, xa:xb] + edge[None, :, None] * band
    K04c = np.clip(np.round(K04f), 0, 255).astype(np.uint8)
    Image.fromarray(K04c).save(DBG / 'k04_clean.png')

    # ---------------- envelope-body-open ----------------
    bx, by, bw, bh = 75, 812, 792, 646
    Sa = quad_mask(quad04)
    # contact shadow below the silhouette bottom: black with alpha from 02 vs mirrored clean table
    bot_line = b02; shadow = np.zeros((H, W), np.float32)
    for x in range(bx, bx + bw):
        yb0 = int(round(bot_line[0] * x + bot_line[1]))
        for d in range(1, 13):
            ym = min(H - 1, yb0 + 13 + (13 - d)); y = yb0 + d
            l2 = K02[y, x].astype(np.float32).mean(); lr = max(8.0, K02[ym, x].astype(np.float32).mean())
            shadow[y, x] = np.clip(1 - l2 / lr, 0, .85)
    shadow = gblur(shadow, 2.0); shadow[Sa > .5] = 0
    rep['shadow_alpha_max'] = round(float(shadow.max()), 3)
    body_a = np.maximum(Sa, shadow)
    body_rgb = np.where((Sa > .02)[..., None], K04c, 8).astype(np.uint8)
    body = np.dstack([body_rgb, np.round(body_a * 255).astype(np.uint8)])[by:by + bh, bx:bx + bw]
    save_webp(body, AS / 'envelope-body-open.webp', 'RGBA')

    # ---------------- front-pocket ----------------
    px, py, pw, ph = 75, 850, 792, 608
    # Store the full silhouette as source alpha. The engine applies a time-varying
    # mouth clip: horizontal at ref05, shallow at ref06, and V-shaped at ref07.
    pa_ = Sa.astype(np.float32)
    pocket = np.dstack([body_rgb, np.round(pa_ * 255).astype(np.uint8)])[py:py + ph, px:px + pw]
    save_webp(pocket, AS / 'front-pocket.webp', 'RGBA')

    # ---------------- top-lip ----------------
    # 02's closed envelope reaches y~800 but every moving layer starts at the hinge (812) and flap-front's first rows are
    # transparent (dark mouth shows through). This strip of 02 sits on the hinge; the engine foreshortens it with the flap.
    lx, ly, lw, lh = 80, 796, 788, 24
    la = quad_mask(s02['quad']) * np.clip((ly + lh - np.arange(H, dtype=np.float32)) / 4.0, 0, 1)[:, None]
    lip = np.dstack([K02, np.round(la * 255).astype(np.uint8)])[ly:ly + lh, lx:lx + lw]
    save_webp(lip, AS / 'top-lip.webp', 'RGBA')

    Image.fromarray(plate_u8).save(DBG / 'plate_preview.png')
    (ROOT / 'qa' / 'b1-generator-report.json').write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))
    for n in ('scene-static', 'foreground-plants', 'envelope-body-open', 'front-pocket', 'top-lip', 'dz-seal-coin'):
        p = AS / f'{n}.webp'; im = Image.open(p); print(n, im.size, im.mode, p.stat().st_size)

if __name__ == '__main__':
    main()
