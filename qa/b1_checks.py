#!/usr/bin/env python3
"""B1-specific checks. Real engine renders (Playwright/Chromium, exact 941x1672) + asset-level tests.
Usage: python qa/b1_checks.py [OUT_DIR]   (default qa/evidence/b1). Writes OUT_DIR/*.png and qa/b1-results.json.
Exit code 1 when any check FAILs. Arithmetic here is supporting evidence only; the rendered PNGs must be inspected by eye."""
import base64, datetime, json, os, subprocess, sys
from pathlib import Path
import numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'qa'))
import b1_geometry as G
import b1_c3
from b1_geometry import W, H, REF, load_rgb, velvet_mask, quad_mask
from _browser import launch, serve
from playwright.sync_api import sync_playwright

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'qa' / 'evidence' / 'b1'; OUT.mkdir(parents=True, exist_ok=True)
CARD_X0, CARD_Y0, CARD_X1, CARD_Y1 = 120, 560, 804, 1158
AS = ROOT / 'assets'; results = []
def rec(name, ok, **kw): results.append(dict(name=name, result='PASS' if ok else 'FAIL', **kw)); print(('PASS ' if ok else 'FAIL '), name, kw)
def rgba(n): return np.asarray(Image.open(AS / f'{n}.webp').convert('RGBA'))
def luma(a): return a[..., :3].astype(np.float32) @ np.array([.299, .587, .114], np.float32)
def edges(g): return np.abs(np.diff(g, axis=1))[:-1] + np.abs(np.diff(g, axis=0))[:, :-1]
def save(a, name): Image.fromarray(np.asarray(a).astype(np.uint8)).save(OUT / name)

PAGE_JS = """async (t) => {
  if (!window.__e) {
    const c = document.createElement('canvas'); c.id = 'b1c'; c.style.cssText = 'position:fixed;left:0;top:0;width:941px;height:1672px';
    document.body.appendChild(c); window.__e = new window.DZEnvelopeEngine(c, {assetBase: 'assets/'}); await window.__e.preload();
  }
  if (t === 'plate_only') {
    const e = window.__e, blank = document.createElement('canvas'); blank.width = blank.height = 2;
    const keep = {...e.assets}; for (const k of ['body','innerMouth','pocket','flapFront','flapBack','card','seal','lip']) e.assets[k] = blank;
    e.render(0.78); const url = e.canvas.toDataURL('image/png'); e.assets = keep; return url;
  }
  window.__e.render(t); return window.__e.canvas.toDataURL('image/png');
}"""

def render_frames():
    srv, base = serve(); errs = []; frames = {}; poses = {}; card_registration = {}; scene_states = {}
    with sync_playwright() as pw:
        b = launch(pw); p = b.new_page(viewport={'width': 941, 'height': 1672}, device_scale_factor=1)
        p.on('pageerror', lambda e: errs.append(str(e))); p.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        p.goto(base + '/index.html'); p.wait_for_function("!!window.DZEnvelopeEngine", timeout=20000)
        for key, t in (('t0.00', 0.0), ('t0.45', 0.45), ('t0.78', 0.78), ('t0.90', 0.9),
                       ('t1.48', 1.48), ('t1.70', 1.70), ('t1.90', 1.9), ('t2.10', 2.10),
                       ('t2.40', 2.4), ('t2.72', 2.72), ('t2.82', 2.82), ('t3.05', 3.05), ('t4.40', 4.4),
                       ('t6.379', 6.379), ('t6.38', 6.38), ('t6.381', 6.381), ('t6.80', 6.8),
                       ('t7.15', 7.15), ('t7.20', 7.2), ('t8.05', 8.05), ('t8.50', 8.5),
                       ('t9.00', 9.0), ('t9.50', 9.5), ('t10.00', 10.0), ('t10.40', 10.4),
                       ('t10.80', 10.8), ('plate_only', 'plate_only')):
            url = p.evaluate(PAGE_JS, t); frames[key] = np.asarray(Image.open(__import__('io').BytesIO(base64.b64decode(url.split(',')[1]))).convert('RGB'))
            if isinstance(t, (int, float)):
                poses[key] = p.evaluate('(t) => window.__e._sealPose(t)', t)
                card_registration[key] = p.evaluate('(t) => window.__e.sample(t).cardArtwork', t)
                scene_states[key] = p.evaluate("""t => {const s=window.__e.sample(t);return{push:s.push,camScale:s.camScale,camX:s.camX,camY:s.camY,cardFraming:s.cardFraming,sealFraming:s.sealFraming,sceneBlur:s.sceneBlur,bodyHeight:646+58*s.push,pocketProfileProgress:s.pocketProfileProgress};}""", t)
        probe_url = p.evaluate("""() => {const e=window.__e,draw=e._drawPocket;e._drawPocket=()=>{};e.render(6.38);const url=e.canvas.toDataURL('image/png');e._drawPocket=draw;e.render(6.38);return url;}""")
        frames['t6.38-no-pocket'] = np.asarray(Image.open(__import__('io').BytesIO(base64.b64decode(probe_url.split(',')[1]))).convert('RGB'))
        card_alpha = p.evaluate("""() => {const e=window.__e;e.render(6.38);const source=document.createElement('canvas');source.width=e.assets.card.naturalWidth;source.height=e.assets.card.naturalHeight;const g=source.getContext('2d');g.drawImage(e.assets.card,0,0);const a=g.getImageData(0,0,source.width,source.height).data,b=e._cardArtworkCanvas.getContext('2d').getImageData(0,0,source.width,source.height).data;let changed=0;for(let i=3;i<a.length;i+=4)if(a[i]!==b[i])changed++;return{size:[source.width,source.height],changed_alpha_pixels:changed};}""")
        silhouette_url = p.evaluate("""() => {const e=window.__e,c=document.createElement('canvas');c.width=941;c.height=1672;const g=c.getContext('2d');const s=e.sample(6.38);s.cardShadow=0;e._drawCard(g,s,6.38);return c.toDataURL('image/png');}""")
        silhouette = np.asarray(Image.open(__import__('io').BytesIO(base64.b64decode(silhouette_url.split(',')[1]))).convert('RGBA'))[..., 3]
        silhouette08_url = p.evaluate("""() => {const e=window.__e,c=document.createElement('canvas');c.width=941;c.height=1672;const g=c.getContext('2d');const s=e.sample(10.8);s.cardShadow=0;e._sceneTransform(g,941,1672,s);e._drawCard(g,s,10.8);return c.toDataURL('image/png');}""")
        silhouette08 = np.asarray(Image.open(__import__('io').BytesIO(base64.b64decode(silhouette08_url.split(',')[1]))).convert('RGBA'))[..., 3]
        b.close()
    srv.shutdown(); return frames, errs, poses, card_registration, scene_states, card_alpha, silhouette, silhouette08

# Phase 1B boundary diagnostic. The engine takes the settling-plane path while settle < 1-1e-8 and the direct attached path otherwise;
# settle converges to 1 so quickly that this switch happens at t* ~ 0.77894, i.e. BEFORE 0.7799. t* is found at run time by bisection.
REQUESTED_BOUNDARY_TIMES = {'req_0.7799': 0.7799, 'req_0.7800': 0.78, 'req_0.7801': 0.7801}
BOUNDARY_JS = """(t) => { const e = window.__e, s = e.sample(t), q = e._sealPose(t);
  return {settle: s.settle, settling_path: s.settle < 1 - 1e-8 && !!e.settleComposite, x: q.x, y: q.y, sx: q.sx, sy: q.sy, attached: q.attached}; }"""
SWITCH_JS = """() => { const e = window.__e; let lo = 0.7, hi = 0.78;
  for (let i = 0; i < 60; i++) { const m = (lo + hi) / 2; if (e.sample(m).settle < 1 - 1e-8) lo = m; else hi = m; } return hi; }"""

def render_boundary_frames():
    """Full frames + seal pose + active render path at the requested times and around the real path switch. Read-only use of the engine."""
    srv, base = serve(); frames = {}; info = {}
    with sync_playwright() as pw:
        b = launch(pw); p = b.new_page(viewport={'width': 941, 'height': 1672}, device_scale_factor=1)
        p.goto(base + '/index.html'); p.wait_for_function("!!window.DZEnvelopeEngine", timeout=20000)
        p.evaluate(PAGE_JS, 0)
        tstar = float(p.evaluate(SWITCH_JS)); eps = 1e-6
        times = dict(REQUESTED_BOUNDARY_TIMES); times.update({'sw_ctrl_below': tstar - 3 * eps, 'sw_below': tstar - eps, 'sw_above': tstar + eps, 'sw_ctrl_above': tstar + 3 * eps})
        for label, t in times.items():
            url = p.evaluate(PAGE_JS, t)
            frames[label] = np.asarray(Image.open(__import__('io').BytesIO(base64.b64decode(url.split(',')[1]))).convert('RGB'))
            info[label] = p.evaluate(BOUNDARY_JS, t); info[label]['t'] = t
        b.close()
    srv.shutdown(); return frames, info, tstar

def main():
    K01 = load_rgb(REF / '01.webp'); K02 = load_rgb(REF / '02.webp'); K03 = load_rgb(REF / '03.webp'); K04 = load_rgb(REF / '04.webp'); K05 = load_rgb(REF / '05.webp'); K06 = load_rgb(REF / '06.webp'); K07 = load_rgb(REF / '07.webp'); K08 = load_rgb(REF / '08.webp')
    save(K03, 'reference03.png'); save(K07, 'reference07.png')
    # Small visual crops allow a direct review of the coin isolation and landing pose.
    for label, image in (('04', K04), ('05', K05), ('06', K06), ('07', K07)):
        save(image[1280:1600, 350:600], f'seal_roi_reference{label}.png')
    gen = json.loads((ROOT / 'qa' / 'b1-generator-report.json').read_text())
    q02 = np.array(gen['quad02']); S02 = quad_mask(q02) > .5
    m02 = G.foliage_matte(K02) > .5; m04 = G.foliage_matte(K04) > .5
    plate = np.asarray(Image.open(AS / 'scene-static.webp')); plants = rgba('foreground-plants'); body = rgba('envelope-body-open'); pocket = rgba('front-pocket')
    card_asset = rgba('invitation-card-rect')
    seal_coin = rgba('dz-seal-coin')
    # Detached seal must be an isolated RGBA medallion, not a burgundy crop of its original flap.
    coin_h, coin_w = seal_coin.shape[:2]
    cy, cx = (coin_h - 1) / 2, (coin_w - 1) / 2
    yy_coin, xx_coin = np.mgrid[0:coin_h, 0:coin_w]
    rr_coin = np.hypot(xx_coin - cx, yy_coin - cy)
    center_opaque = int(seal_coin[coin_h // 2, coin_w // 2, 3]) == 255
    corners_clear = int(seal_coin[0, 0, 3]) == 0 and int(seal_coin[0, -1, 3]) == 0 and int(seal_coin[-1, 0, 3]) == 0 and int(seal_coin[-1, -1, 3]) == 0
    inside_opaque = float((seal_coin[..., 3][rr_coin <= 60] > 250).mean()) if coin_h == 156 and coin_w == 156 else 0.0
    coin_ys, coin_xs = np.where(seal_coin[..., 3] > 127)
    coin_bbox = [int(coin_xs.min()), int(coin_ys.min()), int(coin_xs.max()-coin_xs.min()+1), int(coin_ys.max()-coin_ys.min()+1)] if len(coin_xs) else [0,0,0,0]
    coin_aspect = coin_bbox[2] / max(1, coin_bbox[3])
    rec('detached-seal-isolated-alpha', coin_h == 156 and coin_w == 156 and center_opaque and corners_clear and inside_opaque > .995 and abs(coin_aspect-1) <= .02,
        size=[coin_w, coin_h], center_alpha=int(seal_coin[coin_h // 2, coin_w // 2, 3]),
        corner_alpha_max=int(seal_coin[[0, 0, -1, -1], [0, -1, 0, -1], 3].max()),
        inner_disc_opaque_ratio=round(inside_opaque, 4), alpha_bbox=coin_bbox, alpha_aspect=round(coin_aspect, 3))
    # Card alpha must follow the actual paper outline from ref07, not its old opaque cream matte.
    card_crop = K07[CARD_Y0:CARD_Y1, CARD_X0:CARD_X1]
    r, g, b = card_crop[..., 0].astype(np.int16), card_crop[..., 1].astype(np.int16), card_crop[..., 2].astype(np.int16)
    paper = (r > 150) & (g > 125) & (b > 90) & ((g - b) > 10)
    closed = ndi.binary_closing(paper, structure=np.ones((3, 3), dtype=bool))
    labels, count = ndi.label(closed)
    sizes = ndi.sum(closed, labels, range(1, count + 1)) if count else []
    card_component = labels == (1 + int(np.argmax(sizes))) if count else np.zeros_like(paper)
    expected_edge = np.full(card_crop.shape[1], np.nan, np.float32)
    for x in range(card_crop.shape[1]):
        ys = np.flatnonzero(card_component[:, x])
        if len(ys): expected_edge[x] = float(ys[-1])
    valid = np.isfinite(expected_edge)
    if count and card_crop.shape[:2] == (598, 684) and int(valid.sum()) >= int(card_crop.shape[1] * 0.98):
        expected_edge = np.interp(np.arange(len(expected_edge)), np.flatnonzero(valid), expected_edge[valid]).astype(np.float32)
        expected_edge = ndi.median_filter(expected_edge, size=31)
        actual_edge = np.array([np.flatnonzero(card_asset[:, x, 3] > 127)[-1]
                                if np.any(card_asset[:, x, 3] > 127) else -1
                                for x in range(card_asset.shape[1])], dtype=np.float32)
        edge_lengths_match = expected_edge.shape == actual_edge.shape
        if edge_lengths_match:
            edge_error = np.abs(actual_edge - expected_edge)
            max_edge_error = round(float(edge_error.max()), 2)
        else:
            max_edge_error = None
        alpha_match = (card_asset.shape[:2] == (598, 684) and edge_lengths_match
                       and max_edge_error is not None and max_edge_error <= 2.0)
    else:
        edge_lengths_match = False; alpha_match = False; max_edge_error = None
    rec('card-alpha-matches-ref07-silhouette', alpha_match,
        size=list(card_asset.shape[:2]), crop_size=list(card_crop.shape[:2]),
        edge_lengths_match=edge_lengths_match, max_edge_error_px=max_edge_error,
        opaque_px=int((card_asset[..., 3] > 127).sum()))
    lower_corners_clear = (int(card_asset[-8:, :24, 3].max()) == 0 and int(card_asset[-8:, -24:, 3].max()) == 0)
    rec('card-lower-corners-transparent', lower_corners_clear,
        left_corner_max_alpha=int(card_asset[-8:, :24, 3].max()),
        right_corner_max_alpha=int(card_asset[-8:, -24:, 3].max()))
    (ROOT / 'qa' / 'b1_debug').mkdir(parents=True, exist_ok=True)
    Image.fromarray(card_asset, 'RGBA').save(ROOT / 'qa' / 'b1_debug' / 'invitation-card-source.png')

    # ---- 1 plate: transparency + envelope-pixel contamination + seams
    pim = Image.open(AS / 'scene-static.webp'); rec('plate-opaque-rgb', pim.mode == 'RGB' and pim.size == (W, H), mode=pim.mode, size=list(pim.size))
    foot = ndi.binary_dilation(S02, iterations=10) & ~ndi.binary_dilation(m02, iterations=4)
    vel = velvet_mask(plate) & foot & (np.arange(H)[:, None] < 1415)
    rec('plate-no-envelope-pixels', vel.sum() / max(1, foot.sum()) < 0.02, velvet_px=int(vel.sum()), footprint_px=int(foot.sum()), frac=round(float(vel.sum() / foot.sum()), 4))
    # seal: the seal sits at (469,1149) r~64 in 02 (a high-detail gold disc). The plate there must be smooth fill: far less detail energy, not gold.
    yy, xx = np.mgrid[0:H, 0:W]; disc = (xx - 469) ** 2 + (yy - 1149) ** 2 < 66 ** 2
    lap = lambda a: np.abs(cv2.Laplacian(luma(a), cv2.CV_32F))
    e02, ep = float(lap(K02)[disc].mean()), float(lap(plate)[disc].mean())
    chroma = lambda a: float((a[..., 0].astype(int) - a[..., 2].astype(int))[disc].mean())
    rec('plate-no-seal', ep < 0.15 * e02 and chroma(plate) < 0.8 * chroma(K02), seal_disc_detail_plate=round(ep, 3), seal_disc_detail_02=round(e02, 3), chroma_plate=round(chroma(plate), 1), chroma_02=round(chroma(K02), 1))
    # seam: Laplacian energy along the footprint border vs a neighbouring ring
    ring = ndi.binary_dilation(S02, iterations=3) & ~ndi.binary_erosion(S02, iterations=3) & ~ndi.binary_dilation(m02, iterations=6)
    g = np.abs(cv2.Laplacian(luma(plate), cv2.CV_32F)); ring2 = ndi.binary_dilation(S02, iterations=40) & ~ndi.binary_dilation(S02, iterations=30) & ~ndi.binary_dilation(m02, iterations=6)
    ratio = float(g[ring].mean() / max(1e-3, g[ring2].mean())); rec('plate-no-rect-seam', ratio < 1.8, border_vs_neighbour_laplacian=round(ratio, 3))

    # wall just above the envelope top is visible in 02, so the plate must keep it (guards the dil_down direction bug: blur band, p99 69)
    top_y = np.where(S02.any(0), S02.argmax(0), 0); ys_ = np.arange(H)[:, None]
    band = (ys_ >= top_y - 30) & (ys_ < top_y - 6) & ((np.arange(W) >= 100) & (np.arange(W) <= 850))
    db = np.abs(luma(plate) - luma(K02))[band]
    rec('plate-wall-above-envelope-matches-02', db.mean() < 1.5 and np.percentile(db, 99) < 15, mean_abs_luma=round(float(db.mean()), 2), p99=round(float(np.percentile(db, 99)), 1))

    # ---- 2 foliage ownership
    def green_frac(layer):
        m = layer[..., 3] > 128
        hsv = cv2.cvtColor(cv2.cvtColor(layer[..., :3], cv2.COLOR_RGB2BGR), cv2.COLOR_BGR2HSV); h = hsv[..., 0].astype(int) * 2; s = hsv[..., 1] / 255.; v = hsv[..., 2] / 255.
        gr = (h >= 35) & (h <= 110) & (s > .2) & (v > .08) & m
        return int(gr.sum()), int(m.sum())
    for n, L in (('envelope-body-open', body), ('front-pocket', pocket)):
        gpx, tot = green_frac(L); rec(f'moving-{n}-no-leaf-pixels', gpx < 30, leaf_hue_px=gpx, opaque_px=tot)
    # moving layers must not carry the foliage: inside the 04 matte (placed in layer coords) they must not be a copy of the keyframe
    for n, L, ox, oy in (('envelope-body-open', body, 75, 812), ('front-pocket', pocket, 75, 850)):
        h, w = L.shape[:2]; inside = m04[oy:oy + h, ox:ox + w] & (L[..., 3] > 200)
        if inside.sum() == 0: rec(f'moving-{n}-matte-overlap', True, note='no overlap'); continue
        same = (np.abs(L[..., :3].astype(int) - K04[oy:oy + h, ox:ox + w].astype(int)).sum(-1) < 12) & inside
        rec(f'moving-{n}-foliage-replaced', same.sum() / inside.sum() < 0.05, overlap_px=int(inside.sum()), still_keyframe_pixels=int(same.sum()))
    solid = plants[..., 3] > 250; same = (np.abs(plants[..., :3].astype(int) - plate.astype(int)).sum(-1) == 0) | ~solid
    rec('plants-identical-to-plate-where-opaque', bool(same.all()), opaque_px=int(solid.sum()), mismatches=int((~same).sum()))
    outside = (plants[..., 3] > 20) & ~ndi.binary_dilation(m02, iterations=3)
    rec('plants-only-foliage', outside.sum() < 40, non_foliage_alpha_px=int(outside.sum()))

    # ---- 3 body alpha hole + mask edge defects
    def holes(L):
        o = L[..., 3] > 200; return int((ndi.binary_fill_holes(o) & ~o).sum())
    rec('body-no-interior-alpha-hole', holes(body) == 0, hole_px=holes(body))
    rec('pocket-no-interior-alpha-hole', holes(pocket) == 0, hole_px=holes(pocket))
    # The source pocket texture must cover the centerline at every mouth depth needed by ref05/06/07;
    # the time-varying lip is clipped in the engine rather than baked into this reusable texture.
    source_rows = [890, 936, 1158]
    source_alpha = [int(pocket[y - 850, 391, 3]) for y in source_rows]
    rec('front-pocket-source-covers-dynamic-mouth',
        all(a >= 250 for a in source_alpha),
        scene_y=source_rows, centerline_alpha=source_alpha)
    for n, L in (('envelope-body-open', body), ('front-pocket', pocket), ('flap-front', rgba('flap-front')), ('flap-back', rgba('flap-back'))):
        o = (L[..., 3] >= 250).astype(np.uint8)            # silhouette = opaque part only (soft contact shadow is not silhouette)
        lab, k = ndi.label(o); sizes = ndi.sum(o, lab, range(1, k + 1)) if k else []
        islands = int(sum(1 for s_ in sizes if s_ < 2500))
        cnts, _ = cv2.findContours(o, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        big = max(cnts, key=cv2.contourArea); hm = np.zeros_like(o); cv2.fillPoly(hm, [cv2.convexHull(big)], 1)
        gap = ((hm > 0) & (o == 0)).astype(np.uint8); gap = cv2.morphologyEx(gap, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))   # drop 1-2px raster slivers
        notch = int(gap.sum())
        rec(f'mask-{n}-no-islands', islands == 0, islands=islands)
        if n in ('envelope-body-open', 'flap-front', 'flap-back'): rec(f'mask-{n}-convex-no-notch', notch < 30, notch_px=notch)
    # silhouette agreement: body opaque area vs fitted 04 quad
    q04 = np.array(gen['quad04_body']); Q = quad_mask(q04)[812:812 + body.shape[0], 75:75 + body.shape[1]] > .5; o = body[..., 3] >= 250
    xor = int((Q ^ o).sum()); rec('mask-body-matches-silhouette-quad', xor < 1500, xor_px=xor, quad_px=int(Q.sum()))

    # the moving body must be velvet right down to its silhouette bottom (04 ends higher than 02: its shadow/table must not remain)
    q = np.array(gen['quad04_body']); (x2, y2), (x3, y3) = q[2], q[3]
    cols = np.arange(300, 840); yb = y3 + (y2 - y3) * (cols - x3) / (x2 - x3)
    rows = np.round(yb[None] - np.arange(4, 12)[:, None]).astype(int)
    px = body[rows - 812, cols - 75][..., :3].astype(int)[~m04[rows, cols]]
    dark = float((px[:, 0] < 20).mean())
    rec('body-bottom-edge-is-velvet', dark < 0.01, near_black_frac=round(dark, 4), px=int(len(px)))

    # ---- 4 real engine renders + reference comparison
    fr, errs, poses, card_registration, scene_states, card_alpha, card_silhouette, card_silhouette08 = render_frames(); rec('engine-no-page-errors', not errs, errors=errs[:3])
    art_ref = card_registration['t6.38']; art_before = card_registration['t2.40']; art_after = card_registration['t7.15']; art_stable = card_registration['t7.20']
    peak_step = max(abs(card_registration['t6.38'][k] - card_registration['t6.379'][k]) for k in ('dx', 'dy'))
    return_step = max(abs(card_registration['t6.381'][k] - card_registration['t6.38'][k]) for k in ('dx', 'dy'))
    envelope_ok = (abs(art_ref['dx'] - 1.75) <= 1e-9 and abs(art_ref['dy'] + 8.08) <= 1e-9 and art_ref['weight'] == 1
                   and all(v['weight'] == 0 and v['dx'] == 0 and v['dy'] == 0 for v in (art_before, art_after, art_stable))
                   and 0 < card_registration['t4.40']['weight'] < 1 and 0 < card_registration['t6.80']['weight'] < 1
                   and peak_step < .001 and return_step < .001)
    rec('ref06-artwork-registration-envelope', envelope_ok,
        target_at_t6_38=art_ref, zero_offsets={'t2.40':art_before,'t7.15':art_after,'t7.20':art_stable},
        intermediate_weights={'t4.40':card_registration['t4.40']['weight'],'t6.80':card_registration['t6.80']['weight']},
        near_peak_max_axis_change_px={'6.379_to_6.380':round(peak_step,9),'6.380_to_6.381':round(return_step,9)})
    rec('ref06-artwork-alpha-mask-preserved', card_alpha['size'] == [684,598] and card_alpha['changed_alpha_pixels'] == 0,
        size=card_alpha['size'], changed_alpha_pixels=card_alpha['changed_alpha_pixels'])
    for k, a in fr.items(): save(a, f'engine_{k}.png')
    stable_delta = np.abs(fr['t7.15'].astype(np.int16) - fr['t7.20'].astype(np.int16))
    stable_max_delta = int(stable_delta.max())
    rec('card-stable-between-7.15-and-7.20', stable_max_delta == 0,
        max_channel_delta=stable_max_delta, changed_px=int(np.any(stable_delta > 0, axis=2).sum()))
    asset_x = np.flatnonzero(np.any(card_asset[..., 3] > 127, axis=0))
    asset_extent = [CARD_X0 + int(asset_x.min()), CARD_X0 + int(asset_x.max()) + 1] if len(asset_x) else None
    ref_strip = K07[CARD_Y0:CARD_Y0 + 24, CARD_X0:CARD_X1].astype(np.int16)
    strip_matches = []
    for dx in range(-16, 17):
        candidate = fr['t7.15'][CARD_Y0:CARD_Y0 + 24, CARD_X0 + dx:CARD_X1 + dx].astype(np.int16)
        if candidate.shape == ref_strip.shape:
            strip_matches.append((float(np.abs(candidate - ref_strip).mean()), dx))
    strip_error, strip_shift = min(strip_matches) if strip_matches else (float('inf'), None)
    extent_ok = asset_extent == [CARD_X0, CARD_X1] and strip_shift == 0 and strip_error <= 0.5
    rec('card-horizontal-extent-matches-ref07', extent_ok,
        reference_extent=[CARD_X0, CARD_X1], asset_extent=asset_extent,
        engine_strip_best_shift_px=strip_shift,
        engine_strip_mean_abs_rgb_error=round(strip_error, 4) if np.isfinite(strip_error) else None)
    for key in ('t1.90', 't2.10', 't2.40', 't2.72', 't2.82'):
        save(fr[key][1280:1600, 350:600], f'seal_roi_engine_{key[1:]}.png')
    # Match the exposed card strip at the centerline of ref05, not the old V-shaped reveal.
    def card_column_bounds(image, y0, y1, x=465):
        col = image[y0:y1, x].astype(np.int16)
        cream = (col[:, 0] > 150) & (col[:, 1] > 125) & (col[:, 2] > 90) & ((col[:, 1] - col[:, 2]) > 10)
        pixels = np.flatnonzero(cream)
        if not len(pixels): return None
        cuts = np.flatnonzero(np.diff(pixels) > 1)
        spans = []
        start = 0
        for end in np.r_[cuts, len(pixels) - 1]:
            spans.append((int(pixels[start]), int(pixels[end]), int(end - start + 1)))
            start = int(end + 1)
        # Join only short print gaps between substantial original cream runs. Endpoints
        # remain original threshold pixels, while isolated <6 px flecks stay separate.
        groups = []
        for span in spans:
            if (groups and span[0] - groups[-1][-1][1] - 1 <= 6
                    and span[2] >= 6 and groups[-1][-1][2] >= 6):
                groups[-1].append(span)
            else:
                groups.append([span])
        keep = [group for group in groups if sum(span[2] for span in group) >= 10]
        if not keep: return None
        first = min(span[0] for group in keep for span in group)
        last = max(span[1] for group in keep for span in group)
        count = sum(span[2] for group in keep for span in group)
        return [int(y0 + first), int(y0 + last), int(count)]
    def check_card_match(name, reference, render, y0, y1, tol=8):
        ref_card = card_column_bounds(reference, y0, y1)
        got_card = card_column_bounds(render, y0, y1)
        if ref_card and got_card:
            start_err = abs(got_card[0] - ref_card[0]); end_err = abs(got_card[1] - ref_card[1])
            count_ratio = got_card[2] / max(1, ref_card[2])
            rec(name, start_err <= tol and end_err <= tol,
                ref_bounds_y_count=ref_card, engine_bounds_y_count=got_card,
                start_error_px=start_err, end_error_px=end_err,
                pixel_count_ratio=round(count_ratio, 3),
                note='pixel-count ratio is diagnostic only; paper texture/contrast differs between keyframes')
        else: rec(name, False, ref_bounds=ref_card, engine_bounds=got_card)
    # C3 retarget: the engine at t=2.40 is the Ref04 hairline state (gated separately). Ref05 is compared with the engine at t=2.72,
    # the nearest rendered frame inside the documented Ref05 window 2.60-2.72. Tolerance (6 px) and metric are unchanged.
    # C7 retarget (owner Option A): Ref05 remains the card-TOP registration reference (tolerance 6 px, unchanged), but the lower end of the centerline is no longer
    # Ref05's flat strip (884): the owner-approved sequence holds the Ref07 V from t=2.04, so at t=2.72 the centerline bottom must equal the approved V apex
    # (Ref07 card/pocket bottom at x=465, 1156.75 px, the same constant used by the Ref06 centerline gate below). Search window extended to y=1200 for that reason.
    C7_V_APEX_BOTTOM = 1156.75
    ref05_center = card_column_bounds(K05, 760, 1001); got05_center = card_column_bounds(fr['t2.72'], 760, 1200)
    if ref05_center and got05_center:
        start_err05 = abs(got05_center[0] - ref05_center[0]); end_err05 = abs((got05_center[1] + 1) - C7_V_APEX_BOTTOM)
        rec('card-exposure-centerline-matches-05', start_err05 <= 6 and end_err05 <= 6, ref_bounds_y_count=ref05_center, engine_bounds_y_count=got05_center,
            start_error_px=start_err05, v_apex_end_error_px=round(end_err05, 2), expected_v_apex_bottom_px=C7_V_APEX_BOTTOM, tolerance_px=6,
            engine_time=2.72, retargeted_from_time=2.40, c7_retarget='top vs Ref05 (tol 6, unchanged); bottom vs approved Ref07 V apex instead of Ref05 flat-strip bottom',
            superseded_expectation='Ref05 flat strip bottom y=884 (V=0) conflicts with owner Option A (V established by t=2.72)')
    else: rec('card-exposure-centerline-matches-05', False, ref_bounds=ref05_center, engine_bounds=got05_center)
    # Ref06's original shallow lower edge is intentionally deepened by the owner-directed mid-extraction V.
    # Preserve its card-top anchor, but compare the centerline bottom against the 35% Ref07 progression.
    MID_EXTRACTION_V_FRACTION = 0.35
    ref06_center = card_column_bounds(K06, 500, 1100)
    got06_center = card_column_bounds(fr['t6.38'], 500, 1200)
    if ref06_center and got06_center:
        # C7 retarget: the owner-directed 35 % mid-extraction V is superseded by Option A (the full Ref07 V is held from t=2.04), so the expected centerline
        # bottom at t=6.38 is the approved V apex itself (same 8 px tolerance, same Ref06 card-top anchor).
        expected_center_bottom = 1156.75
        start_error = abs(got06_center[0] - ref06_center[0])
        end_error = abs(got06_center[1] - expected_center_bottom)
        rec('card-exposure-centerline-matches-owner-directed-mid-extraction',
            start_error <= 8 and end_error <= 8,
            ref06_bounds_y_count=ref06_center, engine_bounds_y_count=got06_center,
            expected_mid_v_bottom_px=round(expected_center_bottom, 2),
            start_error_px=start_error, mid_v_end_error_px=round(end_error, 2), tolerance_px=8,
            c7_retarget='expected bottom = full Ref07 V apex (1156.75) instead of the 35 % mid-extraction V; top anchor vs Ref06 unchanged',
            note='Ref06 remains the card-top/base pose; its lower edge is the held Ref07 V (owner Option A).')
    else:
        rec('card-exposure-centerline-matches-owner-directed-mid-extraction', False,
            ref06_bounds_y_count=ref06_center, engine_bounds_y_count=got06_center)
    check_card_match('card-exposure-centerline-matches-07', K07, fr['t7.15'], 400, 1300, tol=8)

    # Ref06 pose registration is measured independently from the pocket profile below.
    # Reference top-edge position uses its strongest vertical luminance edge; the engine
    # uses the transformed card alpha silhouette so a shifted interior print edge cannot
    # be mistaken for the physical card boundary. Side positions use sustained gradients.
    def card_top_fit(image):
        gray = luma(image)
        xs = np.arange(250, 700); ys = []; strengths = []
        for x in xs:
            delta = np.abs(np.diff(gray[660:690, x]))
            k = int(delta.argmax()); ys.append(660 + k); strengths.append(float(delta[k]))
        xs = xs[np.asarray(strengths) > 80]; ys = np.asarray(ys)[np.asarray(strengths) > 80]
        if len(xs) < 300: return None
        slope, intercept = np.linalg.lstsq(np.c_[xs, np.ones(len(xs))], ys, rcond=None)[0]
        return {'slope':float(slope), 'angle_deg':float(np.degrees(np.arctan(slope))),
                'y_at_x465':float(slope * 465 + intercept), 'support':int(len(xs))}
    def card_alpha_top_fit(alpha):
        xs=np.arange(250,700);ys=[]
        for x in xs:
            hit=np.flatnonzero(alpha[650:710,x] > 254)
            ys.append(650 + int(hit[0]) if len(hit) else np.nan)
        ys=np.asarray(ys,dtype=np.float32);valid=np.isfinite(ys);xs=xs[valid];ys=ys[valid]
        if len(xs) < 300: return None
        slope,intercept=np.linalg.lstsq(np.c_[xs,np.ones(len(xs))],ys,rcond=None)[0]
        return {'slope':float(slope),'angle_deg':float(np.degrees(np.arctan(slope))),
                'y_at_x465':float(slope*465+intercept),'support':int(len(xs)),'alpha_threshold':254}
    ref_top = card_top_fit(K06); got_top = card_alpha_top_fit(card_silhouette)
    top_center_error = abs(got_top['y_at_x465'] - ref_top['y_at_x465']) if ref_top and got_top else 999
    top_angle_error = abs(got_top['angle_deg'] - ref_top['angle_deg']) if ref_top and got_top else 999
    rec('ref06-card-top-boundary-registration',
        bool(ref_top and got_top) and top_center_error <= 1.0 and top_angle_error <= .08,
        reference=ref_top, engine=got_top, center_error_px=round(top_center_error, 3),
        angle_error_deg=round(top_angle_error, 4), tolerance_px=1.0, tolerance_deg=.08)

    def card_side_edges(image):
        gx = np.abs(np.diff(luma(image), axis=1))
        left = gx[710:860, 100:145].mean(0); right = gx[710:860, 780:820].mean(0)
        return {'left_x':int(100 + left.argmax()), 'right_edge_x':int(780 + right.argmax() + 1)}
    ref_sides = card_side_edges(K06); got_sides = card_side_edges(fr['t6.38'])
    left_side_error = abs(got_sides['left_x'] - ref_sides['left_x'])
    right_side_error = abs(got_sides['right_edge_x'] - ref_sides['right_edge_x'])
    rec('ref06-card-left-right-boundaries', left_side_error <= 1 and right_side_error <= 1,
        reference=ref_sides, engine=got_sides, left_error_px=left_side_error,
        right_error_px=right_side_error, tolerance_px=1)

    def paper_bottom_profile(image, y0=650, y1=1000, x0=100, x1=825):
        roi = image[y0:y1, x0:x1].astype(np.int16)
        r, g, b = roi[..., 0], roi[..., 1], roi[..., 2]
        paper = (r > 150) & (g > 125) & (b > 90) & ((g - b) > 10)
        closed = ndi.binary_closing(paper, structure=np.ones((3, 3), dtype=bool))
        labels, count = ndi.label(closed)
        if not count: return None
        sizes = ndi.sum(paper, labels, range(1, count + 1))
        component = labels == (1 + int(np.argmax(sizes)))
        edge = np.full(x1 - x0, np.nan, dtype=np.float32)
        for local_x in range(edge.size):
            ys = np.flatnonzero(paper[:, local_x] & component[:, local_x])
            if len(ys): edge[local_x] = float(y0 + ys[-1])
        valid = np.isfinite(edge)
        if int(valid.sum()) < edge.size * .8: return None
        edge = np.interp(np.arange(edge.size), np.flatnonzero(valid), edge[valid]).astype(np.float32)
        return ndi.median_filter(edge, size=31)
    def visible_card_ink_bbox(image, region, edge):
        x0, y0, x1, y1 = region
        if edge is None: return None
        roi = image[y0:y1, x0:x1].astype(np.int16)
        ink = (roi[..., 0] < 130) & (roi[..., 1] < 95) & (roi[..., 2] < 75) & ((roi[..., 0] - roi[..., 1]) > 8)
        xs = np.arange(x0, x1); ys = np.arange(y0, y1)
        in_card = ys[:, None] <= edge[(xs - 100)[None, :]]
        yy, xx = np.where(ink & in_card)
        return [int(x0 + xx.min()), int(y0 + yy.min()), int(x0 + xx.max() + 1), int(y0 + yy.max() + 1)] if len(xx) else None
    def component_ink_bbox(image, region):
        x0, y0, x1, y1 = region
        roi = image[y0:y1, x0:x1].astype(np.int16)
        ink = (roi[..., 0] < 130) & (roi[..., 1] < 95) & (roi[..., 2] < 75) & ((roi[..., 0] - roi[..., 1]) > 8)
        labels, count = ndi.label(ink, structure=np.ones((3, 3), dtype=bool))
        if not count: return None
        sizes = ndi.sum(ink, labels, range(1, count + 1))
        keep = np.isin(labels, [i + 1 for i, size in enumerate(sizes) if size >= 5])
        yy, xx = np.where(keep)
        return [int(x0 + xx.min()), int(y0 + yy.min()), int(x0 + xx.max() + 1), int(y0 + yy.max() + 1)] if len(xx) else None
    ref_card_edge = paper_bottom_profile(K06); got_card_edge = paper_bottom_profile(fr['t6.38'])
    ref_art = {
        'dz_monogram':component_ink_bbox(K06, (420, 700, 515, 815)),
        'headline':visible_card_ink_bbox(K06, (325, 805, 625, 855), ref_card_edge),
        'wordmark_visible':visible_card_ink_bbox(K06, (220, 845, 750, 930), ref_card_edge)}
    got_art = {
        'dz_monogram':component_ink_bbox(fr['t6.38'], (420, 700, 515, 815)),
        'headline':visible_card_ink_bbox(fr['t6.38'], (325, 805, 625, 855), got_card_edge),
        'wordmark_visible':visible_card_ink_bbox(fr['t6.38'], (220, 845, 750, 930), got_card_edge)}
    for key, tol in (('dz_monogram', 3), ('headline', 3), ('wordmark_visible', 3)):
        rb, gb = ref_art[key], got_art[key]
        if rb and gb:
            center_delta = [round((gb[i] + gb[i + 2] - rb[i] - rb[i + 2]) / 2, 2) for i in (0, 1)]
            bound_delta = [gb[i] - rb[i] for i in range(4)]
            anchor_error = max(abs(v) for v in center_delta)
            rec(f'ref06-{key.replace("_", "-")}-registration', anchor_error <= tol,
                reference_bbox=rb, engine_bbox=gb, center_delta_xy=center_delta,
                bounds_delta_xyxy=bound_delta, max_axis_center_error_px=anchor_error,
                tolerance_px=tol)
        else:
            rec(f'ref06-{key.replace("_", "-")}-registration', False,
                reference_bbox=rb, engine_bbox=gb, reason='could not isolate ink on visible card surface')

    # Compare Ref06's visible lower edge to the pocket-occlusion onset. The no-pocket probe
    # preserves the actual card artwork but removes only the pocket draw, so dark lettering
    # cannot masquerade as a higher lower edge. In the reference, 3x3 component closing
    # connects nearby paper around print strokes; edge samples come only from original cream
    # pixels in the main card component, then a 7-column median suppresses artwork noise.
    ref06_profile = {}
    ref06_y0, ref06_x0, ref06_x1 = 800, 100, 825
    ref06_roi = K06[ref06_y0:1000, ref06_x0:ref06_x1].astype(np.int16)
    rr, gg, bb = ref06_roi[..., 0], ref06_roi[..., 1], ref06_roi[..., 2]
    ref06_cream = (rr > 150) & (gg > 125) & (bb > 90) & ((gg - bb) > 10)
    ref06_closed = ndi.binary_closing(ref06_cream, structure=np.ones((3, 3), dtype=bool))
    ref06_labels, ref06_count = ndi.label(ref06_closed)
    if ref06_count:
        ref06_sizes = ndi.sum(ref06_cream, ref06_labels, range(1, ref06_count + 1))
        ref06_component = ref06_labels == (1 + int(np.argmax(ref06_sizes)))
        ref06_edge = np.full(ref06_x1 - ref06_x0, np.nan, dtype=np.float32)
        for local_x in range(ref06_edge.size):
            ys = np.flatnonzero(ref06_cream[:, local_x] & ref06_component[:, local_x])
            if len(ys): ref06_edge[local_x] = float(ref06_y0 + ys[-1])
        valid_ref06 = np.isfinite(ref06_edge)
        ref06_edge = np.interp(np.arange(ref06_edge.size), np.flatnonzero(valid_ref06), ref06_edge[valid_ref06]).astype(np.float32)
        ref06_edge = ndi.median_filter(ref06_edge, size=7)
        ref06_xs = np.arange(ref06_x0, ref06_x1)
        left_ref06 = ref06_xs <= 200
        ref06_edge[left_ref06] = np.maximum.accumulate(ref06_edge[left_ref06])
        right_ref06 = np.flatnonzero(ref06_xs >= 740)
        ref06_edge[right_ref06] = np.minimum.accumulate(ref06_edge[right_ref06])
    else:
        ref06_edge = np.full(ref06_x1 - ref06_x0, np.nan, dtype=np.float32)
    # Owner-directed mid-extraction V: Ref06 remains the geometric base, with a 35% progression
    # toward the approved Ref07 pocket silhouette by t=6.38. The endpoint is deliberate; it is no longer
    # expected to reproduce Ref06's shallower pocket profile pixel-for-pixel.
    ref06_profile_x = tuple(range(128, 793, 8))
    target_pocket = np.asarray([
        [80, 850], [120, 877], [140, 888], [160, 906], [180, 923], [200, 940],
        [220, 957], [240, 974], [260, 991], [280, 1008], [300, 1025], [320, 1042],
        [340, 1059], [360, 1076], [380, 1094], [400, 1111], [420, 1129], [440, 1146],
        [460, 1157], [480, 1156], [500, 1155], [540, 1123], [580, 1086], [620, 1049],
        [660, 1012], [700, 975], [740, 939], [780, 902], [852, 850]
    ], dtype=np.float32)
    pocket_delta = np.abs(fr['t6.38'].astype(np.int16) - fr['t6.38-no-pocket'].astype(np.int16)).max(axis=2) > 8
    for x in ref06_profile_x:
        ref_bottom = float(ref06_edge[x - ref06_x0])
        target_bottom = float(np.interp(x, target_pocket[:, 0], target_pocket[:, 1]))
        # C7 retarget: Option A holds the full Ref07 V, so the expected pocket-occlusion onset is the approved V contour itself.
        expected_onset = target_bottom
        occluded = np.flatnonzero(pocket_delta[800:1200, x])
        if np.isfinite(ref_bottom) and len(occluded):
            onset = 800 + int(occluded[0])
            expected_delta = expected_onset - (ref_bottom + 1)
            actual_delta = onset - (ref_bottom + 1)
            ref06_profile[str(x)] = {
                'ref06_bottom_px': round(ref_bottom, 2), 'target_v_bottom_px': round(target_bottom, 2),
                'expected_v_extension_px': round(expected_delta, 2), 'actual_v_extension_px': round(actual_delta, 2),
                'engine_occlusion_y': onset, 'profile_error_px': round(onset - expected_onset, 2)
            }
    ref06_profile_errors = [abs(v['profile_error_px']) for v in ref06_profile.values()]
    ref06_profile_max_error = max(ref06_profile_errors) if ref06_profile_errors else 999
    MID_V_PROFILE_TOL = 2   # C7: tightened from 5 px (measured max error 1.5 px against the Ref07 contour)
    rec('card-pocket-edge-matches-owner-directed-mid-extraction-profile',
        len(ref06_profile) == len(ref06_profile_x) and ref06_profile_max_error <= MID_V_PROFILE_TOL,
        points=len(ref06_profile), expected_points=len(ref06_profile_x),
        owner_directed_v_fraction=MID_EXTRACTION_V_FRACTION,
        max_abs_profile_error_px=ref06_profile_max_error, tolerance_px=MID_V_PROFILE_TOL,
        c7_retarget='expected occlusion onset = approved Ref07 V contour (full V held from t=2.04); the 35 % mid-extraction profile is superseded; tolerance tightened 5 -> 2 px',
        note='At t=6.38 the pocket edge is the held Ref07 V (owner Option A).')

    # The card stays rectangular; verify the front-pocket occlusion creates a visibly growing V during extraction.
    v_progress = {}
    progress_samples = {}
    for key in ('t3.05', 't4.40', 't6.38'):
        bounds = {x: card_column_bounds(fr[key], 760, 1200, x=x) for x in (300, 465, 640)}
        if all(bounds.values()):
            depth = bounds[465][1] - (bounds[300][1] + bounds[640][1]) / 2
            v_progress[key] = {'bounds': {str(x): bounds[x] for x in bounds}, 'center_v_depth_px': round(depth, 2)}
        progress_samples[key] = scene_states[key].get('pocketProfileProgress')
    depths = [v_progress[k]['center_v_depth_px'] for k in ('t3.05', 't4.40', 't6.38') if k in v_progress]
    profile_progress = [progress_samples[k] for k in ('t3.05', 't4.40', 't6.38')]
    visible_depths_ok = (len(depths) == 3 and depths[0] >= 25 and depths[1] >= 25 and depths[2] >= 40)
    profile_progress_ok = (len(profile_progress) == 3 and all(v is not None for v in profile_progress)
                           and profile_progress[0] < profile_progress[1]
                           and profile_progress[1] <= profile_progress[2] + 1e-9
                           and abs(profile_progress[1] - 1.0) <= 1e-9
                           and abs(profile_progress[2] - 1.0) <= 1e-9)
    progressive_v_ok = visible_depths_ok and profile_progress_ok
    rec('mid-extraction-pocket-v-opens-progressively', progressive_v_ok,
        samples=v_progress, pocket_profile_progress=progress_samples,
        required_min_depth_px={'t3.05': 25, 't4.40': 25, 't6.38': 40},
        note='Visible V depth is checked at each pose; monotonicity is checked on the actual profile blend parameter because card travel changes screen-space depth.')

    # Gate the entire card/pocket lower contour against the approved ref07 silhouette.
    side_profile = {}
    profile_x = (140, 160, 180, 200, 220, 240, 260, 280, 300, 320, 340, 360, 380, 400, 420,
                 500, 540, 580, 620, 660, 700, 740, 780, 790, 800)
    for x in profile_x:
        ref_col = card_column_bounds(K07, 760, 1250, x=x)
        got_col = card_column_bounds(fr['t7.15'], 760, 1250, x=x)
        if ref_col and got_col:
            side_profile[str(x)] = {
                'ref': ref_col, 'engine': got_col,
                'bottom_delta_px': got_col[1] - ref_col[1],
                'pixel_count_ratio': round(got_col[2] / max(1, ref_col[2]), 3)
            }
    profile_errors = [abs(v['bottom_delta_px']) for v in side_profile.values()]
    profile_max_error = max(profile_errors) if profile_errors else 999
    rec('card-pocket-edge-matches-ref07-profile',
        len(side_profile) == len(profile_x) and profile_max_error <= 3,
        points=len(side_profile), max_abs_bottom_delta_px=profile_max_error,
        tolerance_px=3)

    # Ref08 final-push gates. Fit the visible flap/seal anchors independently from
    # the card, and use the isolated transformed alpha for the physical card edge.
    ref08_state = scene_states['t10.80']
    early_states = [scene_states[k] for k in ('t7.15', 't7.20', 't8.05')]
    late_states = [scene_states[k] for k in ('t8.50', 't9.00', 't9.50', 't10.00', 't10.40', 't10.80')]
    def ref08_state_matches(s):
        p = s['push']
        return (abs(s['camScale'] - (1 + .514 * p)) < 1e-9
                and abs(s['camX']) < 1e-9 and abs(s['camY'] + 123 * p) < 1e-9
                and abs(s['cardFraming']['scaleX'] - (1 + .089 * p)) < 1e-9
                and abs(s['cardFraming']['scaleY'] - (1 + .12 * p)) < 1e-9
                and abs(s['cardFraming']['dx'] - 2 * p) < 1e-9
                and abs(s['cardFraming']['dy'] - 53.32 * p) < 1e-9
                and abs(s['sealFraming']['scale'] - (1 + .19 * p)) < 1e-9
                and abs(s['sealFraming']['dy'] - 11.32 * p) < 1e-9
                and abs(s['sceneBlur'] - 5 * p) < 1e-9
                and abs(s['bodyHeight'] - (646 + 58 * p)) < 1e-9)
    late_push = [s['push'] for s in late_states]
    ref08_camera_ok = (all(ref08_state_matches(s) for s in scene_states.values())
                       and all(s['push'] == 0 and s['camScale'] == 1 and s['camX'] == 0 and s['camY'] == 0
                               and s['sceneBlur'] == 0 and s['bodyHeight'] == 646
                               and s['cardFraming'] == {'scaleX': 1, 'scaleY': 1, 'dx': 0, 'dy': 0}
                               and s['sealFraming'] == {'scale': 1, 'dx': 0, 'dy': 0} for s in early_states)
                       and late_push == sorted(late_push) and late_push[-1] == 1)
    rec('ref08-camera-card-seal-and-body-transform-envelope', ref08_camera_ok,
        final_state=ref08_state, zero_states={k: scene_states[k] for k in ('t7.15', 't7.20', 't8.05')},
        monotonic_late_push=late_push == sorted(late_push))

    def ref08_top_fit(image):
        gray = luma(image); xs = np.arange(200, 741); ys = []; strengths = []
        for x in xs:
            delta = np.abs(np.diff(gray[300:345, x])); k = int(delta.argmax())
            ys.append(300 + k); strengths.append(float(delta[k]))
        keep = np.asarray(strengths) > 50; xs = xs[keep]; ys = np.asarray(ys)[keep]
        if len(xs) < 400: return None
        slope, intercept = np.linalg.lstsq(np.c_[xs, np.ones(len(xs))], ys, rcond=None)[0]
        return {'slope':float(slope), 'angle_deg':float(np.degrees(np.arctan(slope))),
                'y_at_x465':float(slope * 465 + intercept), 'support':int(len(xs))}
    def alpha_top_fit(alpha):
        xs = np.arange(200, 741); ys = []
        for x in xs:
            hit = np.flatnonzero(alpha[300:345, x] > 254)
            ys.append(300 + int(hit[0]) if len(hit) else np.nan)
        ys = np.asarray(ys, dtype=np.float32); valid = np.isfinite(ys); xs = xs[valid]; ys = ys[valid]
        if len(xs) < 400: return None
        slope, intercept = np.linalg.lstsq(np.c_[xs, np.ones(len(xs))], ys, rcond=None)[0]
        return {'slope':float(slope), 'angle_deg':float(np.degrees(np.arctan(slope))),
                'y_at_x465':float(slope * 465 + intercept), 'support':int(len(xs)), 'alpha_threshold':254}
    ref08_top = ref08_top_fit(K08); eng08_top = alpha_top_fit(card_silhouette08)
    top08_error = abs(eng08_top['y_at_x465'] - ref08_top['y_at_x465']) if ref08_top and eng08_top else 999
    angle08_error = abs(eng08_top['angle_deg'] - ref08_top['angle_deg']) if ref08_top and eng08_top else 999
    left_alpha_support = float(np.mean(card_silhouette08[350:1250, 0] > 0))
    right_alpha_support = float(np.mean(card_silhouette08[350:1250, -1] > 0))
    ref08_paper = (K08[..., 0] > 150) & (K08[..., 1] > 125) & (K08[..., 2] > 90) & ((K08[..., 1] - K08[..., 2]) > 10)
    left_ref_support = float(np.mean(ref08_paper[350:1250, 0])); right_ref_support = float(np.mean(ref08_paper[350:1250, -1]))
    side_clip_ok = (left_alpha_support > .65 and right_alpha_support > .65
                    and abs(left_alpha_support - left_ref_support) < .15
                    and abs(right_alpha_support - right_ref_support) < .15)
    rec('ref08-card-physical-boundary-registration',
        bool(ref08_top and eng08_top) and top08_error <= 2 and angle08_error <= .08 and side_clip_ok,
        reference_top=ref08_top, engine_alpha_top=eng08_top,
        center_error_px=round(top08_error, 3), angle_error_deg=round(angle08_error, 4),
        tolerance_px=2, viewport_edge_alpha_support=[round(left_alpha_support, 3), round(right_alpha_support, 3)],
        reference_paper_support=[round(left_ref_support, 3), round(right_ref_support, 3)],
        sides_intentionally_cropped=True)

    ref08_art_edge = paper_bottom_profile(K08, y0=600, y1=1100, x0=100, x1=850)
    got08_art_edge = paper_bottom_profile(fr['t10.80'], y0=600, y1=1100, x0=100, x1=850)
    ref08_art = {
        'dz_monogram':component_ink_bbox(K08, (420, 430, 530, 530)),
        'headline':component_ink_bbox(K08, (270, 565, 680, 620)),
        'wordmark':visible_card_ink_bbox(K08, (120, 640, 850, 815), ref08_art_edge)}
    got08_art = {
        'dz_monogram':component_ink_bbox(fr['t10.80'], (420, 430, 530, 530)),
        'headline':component_ink_bbox(fr['t10.80'], (270, 565, 680, 620)),
        'wordmark':visible_card_ink_bbox(fr['t10.80'], (120, 640, 850, 815), got08_art_edge)}
    ref08_art_deltas = {}
    for key, rb in ref08_art.items():
        gb = got08_art[key]
        if rb and gb:
            delta = [round((gb[i] + gb[i + 2] - rb[i] - rb[i + 2]) / 2, 2) for i in (0, 1)]
            ref08_art_deltas[key] = {'delta_xy':delta,'reference_bbox':rb,'engine_bbox':gb,
                                     'width_delta_px':(gb[2]-gb[0])-(rb[2]-rb[0]),
                                     'height_delta_px':(gb[3]-gb[1])-(rb[3]-rb[1])}
        else: ref08_art_deltas[key] = None
    ref08_art_errors = [abs(v) for item in ref08_art_deltas.values() if item for v in item['delta_xy']]
    rec('ref08-card-artwork-anchor-registration',
        len(ref08_art_deltas) == 3 and all(ref08_art_deltas[k] is not None for k in ref08_art_deltas)
        and max(ref08_art_errors, default=999) <= 4
        and max(abs(ref08_art_deltas[k][metric]) for k in ref08_art_deltas
                for metric in ('width_delta_px', 'height_delta_px')) <= 8,
        anchors=ref08_art_deltas, max_axis_center_error_px=round(max(ref08_art_errors, default=999), 2),
        center_tolerance_px=4, dimension_tolerance_px=8)

    def coin_rim_bbox(image):
        roi = image[1450:1672, 330:620].astype(np.int16); r, g, b = roi[..., 0], roi[..., 1], roi[..., 2]
        mask = (r > 115) & (g > 50) & (r > g * 1.2) & (g > b * 1.15) & (b < 190)
        labels, count = ndi.label(mask)
        if not count: return None
        sizes = ndi.sum(mask, labels, range(1, count + 1)); idx = 1 + int(np.argmax(sizes))
        yy, xx = np.where(labels == idx)
        return [int(xx.min()+330), int(yy.min()+1450), int(xx.max()+331), int(yy.max()+1451)] if len(xx) else None
    ref08_coin = coin_rim_bbox(K08); eng08_coin = coin_rim_bbox(fr['t10.80'])
    coin_delta = ([eng08_coin[i] - ref08_coin[i] for i in range(4)]
                  if ref08_coin and eng08_coin else [999] * 4)
    ref_flap_x = 465
    def flap_crest_y(image):
        # Ignore the darker background above the flap and locate the burgundy
        # fabric crest within its measured Ref08 vertical band.
        col = image[165:240, ref_flap_x].astype(np.int16); r, g, b = col.T
        hits = np.flatnonzero((r < 130) & (g < 80) & (b < 95) & (r > g * 1.15) & (r > b * .6))
        return int(165 + hits[0]) if len(hits) else None
    ref08_flap_y = flap_crest_y(K08); eng08_flap_y = flap_crest_y(fr['t10.80'])
    anchor_scene_ok = (ref08_flap_y is not None and eng08_flap_y is not None
                       and abs(eng08_flap_y - ref08_flap_y) <= 3
                       and ref08_coin is not None and eng08_coin is not None
                       and max(abs(v) for v in coin_delta[:3]) <= 3)
    rec('ref08-flap-and-seal-scene-anchor-registration', anchor_scene_ok,
        flap_crest_x=ref_flap_x, reference_flap_y=ref08_flap_y, engine_flap_y=eng08_flap_y,
        reference_seal_rim_bbox=ref08_coin, engine_seal_rim_bbox=eng08_coin,
        seal_bbox_delta_xyxy=coin_delta, tolerance_px=3,
        note='Seal lower edge is frame-cropped in both images; compare left, top, and right rim bounds.')

    # Sample the shoulder separately from the crest anchor at x=465. Extending
    # leftward captures the broad rounded profile rather than only its apex.
    flap_profile_x = tuple(range(260, 451, 10))
    def flap_profile(image):
        result = {}
        for x in flap_profile_x:
            col = image[160:360, x].astype(np.int16); r, g, b = col.T
            hit = np.flatnonzero((r < 130) & (g < 80) & (b < 95) & (r > g * 1.15) & (r > b * .6))
            if len(hit): result[x] = int(160 + hit[0])
        return result
    ref08_flap_profile = flap_profile(K08); eng08_flap_profile = flap_profile(fr['t10.80'])
    flap_profile_delta = {x:eng08_flap_profile[x]-ref08_flap_profile[x]
                          for x in flap_profile_x if x in ref08_flap_profile and x in eng08_flap_profile}
    flap_profile_max = max((abs(v) for v in flap_profile_delta.values()), default=999)
    rec('ref08-flap-shoulder-contour-registration',
        len(flap_profile_delta) == len(flap_profile_x) and flap_profile_max <= 5,
        reference=ref08_flap_profile, engine=eng08_flap_profile,
        delta_px=flap_profile_delta, max_abs_contour_error_px=flap_profile_max,
        tolerance_px=5)

    def ref08_pocket_profile(image):
        gray = luma(image); profile = {}
        for x in range(0, 921, 40):
            col = gray[:, max(0, x-3):min(941, x+4)].mean(1); onset = None
            y0 = 980 if 220 <= x <= 720 else 840
            for y in range(y0, 1450):
                if y + 7 < 1450 and np.all(col[y:y+7] < 115): onset = y; break
            if onset is not None: profile[x] = onset
        return profile
    ref08_lip = ref08_pocket_profile(K08); eng08_lip = ref08_pocket_profile(fr['t10.80'])
    ref08_lip_deltas = {x:eng08_lip[x]-ref08_lip[x] for x in ref08_lip if x in eng08_lip}
    ref08_lip_max = max((abs(v) for v in ref08_lip_deltas.values()), default=999)
    rec('ref08-pocket-lower-boundary-profile',
        len(ref08_lip_deltas) == len(range(0, 921, 40)) and ref08_lip_max <= 4,
        reference=ref08_lip, engine=eng08_lip, delta_px=ref08_lip_deltas,
        max_abs_profile_error_px=ref08_lip_max, tolerance_px=4)

    # C3 reference-based acceptance gates (qa/b1_c3.py). They REPLACE the former whole-frame
    # 'ref05-ref06-ref07-pixel-identical-to-approved-baseline' gate, which the intentional C2 open-flap correction made obsolete:
    # Ref04 hairline, Ref04/05/06/07 flap contours, monotonic card reveal, and 'unrelated regions unchanged' versus the same approved baseline.
    b1_c3.run(dict(rec=rec, fr=fr, K={'04': K04, '05': K05, '06': K06, '07': K07}, card_column_bounds=card_column_bounds,
                   serve=serve, launch=launch, sync_playwright=sync_playwright, PAGE_JS=PAGE_JS,
                   baseline_dir=ROOT / 'qa' / 'evidence' / 'b1-runs' / '48828300009-1'))
    ref08_transition_ok = (all(scene_states[k]['push'] == 0 for k in ('t2.40', 't6.38', 't7.15', 't7.20', 't8.05'))
                           and late_push == sorted(late_push)
                           and all(scene_states[k]['sceneBlur'] == 0 and scene_states[k]['bodyHeight'] == 646
                                   for k in ('t7.15', 't7.20', 't8.05'))
                           and np.array_equal(fr['t7.15'], fr['t7.20']))
    rec('ref08-transition-zero-endpoints-and-monotonic-push', ref08_transition_ok,
        push_samples={k:scene_states[k]['push'] for k in ('t7.15','t7.20','t8.05','t8.50','t9.00','t9.50','t10.00','t10.40','t10.80')},
        unchanged_endpoint_pose_samples=['t2.40','t6.38','t7.15','t7.20'],
        t7_15_t7_20_pixel_delta_max=int(np.abs(fr['t7.15'].astype(np.int16)-fr['t7.20'].astype(np.int16)).max()))

    body_bottom_scene = 812 + (622 / 646) * ref08_state['bodyHeight']
    body_bottom_screen = 835 + ref08_state['camY'] + ref08_state['camScale'] * (body_bottom_scene - 835)
    ref08_body_ok = body_bottom_screen >= 1672 and ref08_state['bodyHeight'] == 704
    rec('ref08-lower-envelope-covers-frame-edge', ref08_body_ok,
        source_alpha_bottom_scene_px=round(body_bottom_scene, 2), projected_alpha_bottom_screen_px=round(body_bottom_screen, 2),
        frame_bottom_px=1672, body_height=ref08_state['bodyHeight'])

    diagnostics = {'ref06_card_side_profile': ref06_profile, 'ref07_card_side_profile': side_profile,
                   'ref08_transform_samples': scene_states, 'ref08_card_artwork_anchors': ref08_art_deltas,
                   'ref08_pocket_profile_delta': ref08_lip_deltas,
                   'ref08_anchor_measurements': {'flap_y':{'reference':ref08_flap_y,'engine':eng08_flap_y},
                                                  'flap_contour':{'reference':ref08_flap_profile,'engine':eng08_flap_profile,
                                                                  'delta_px':flap_profile_delta},
                                                  'seal_bbox':{'reference':ref08_coin,'engine':eng08_coin},
                                                  'card_top':{'reference':ref08_top,'engine':eng08_top}},
                   'ref08_body_alpha_bottom_screen_px':body_bottom_screen}
    save(np.hstack([K03, fr['t1.90']]), 'compare_t1.90_ref03.png')

    # Initial closed pose must register to ref01, not merely look plausible by eye.
    q_ref01 = np.asarray(gen['quad01'], dtype=np.float32)
    q_t0 = np.asarray(G.silhouette_quad(fr['t0.00'])['quad'], dtype=np.float32)
    corner_delta = q_t0 - q_ref01
    max_corner_px = float(np.abs(corner_delta).max())
    rec('initial-envelope-pose-matches-01', max_corner_px <= 3.5,
        max_abs_corner_coordinate_px=round(max_corner_px, 2),
        corner_deltas=[[round(float(v), 2) for v in row] for row in corner_delta])

    def gold_seal_stats(image):
        roi = image[1070:1240, 380:570]
        hsv = cv2.cvtColor(roi, cv2.COLOR_RGB2HSV)
        gold = (hsv[..., 0] >= 5) & (hsv[..., 0] <= 30) & (hsv[..., 1] > 70) & (hsv[..., 2] > 60)
        labels, count = ndi.label(gold)
        if count == 0: return None
        sizes = ndi.sum(gold, labels, range(1, count + 1))
        component = labels == (1 + int(np.argmax(sizes)))
        yy, xx = np.where(component)
        return dict(area=int(component.sum()), center=[float(xx.mean() + 380), float(yy.mean() + 1070)])

    ref_seal = gold_seal_stats(K01); got_seal = gold_seal_stats(fr['t0.00'])
    if ref_seal and got_seal:
        seal_delta = [got_seal['center'][i] - ref_seal['center'][i] for i in (0, 1)]
        seal_area_ratio = got_seal['area'] / max(1, ref_seal['area'])
        seal_center_error = float(np.linalg.norm(seal_delta))
        rec('initial-seal-matches-01', seal_center_error <= 3.5 and 0.88 <= seal_area_ratio <= 1.12,
            center_delta_px=[round(x, 2) for x in seal_delta],
            center_error_px=round(seal_center_error, 2),
            gold_area_ratio=round(float(seal_area_ratio), 3))
    else:
        rec('initial-seal-matches-01', False, ref_stats=ref_seal, render_stats=got_seal)

    # Read-only motion diagnostics: identical HSV gold segmentation on approved keyframes and engine renders.
    # The selected component is the one nearest the engine's calculated seal center, avoiding table highlights.
    def seal_motion_stats(image, expected=None, landing=False):
        x0, x1 = 350, 600
        y0, y1 = (1220, 1580) if landing else (900, 1300)
        roi = image[y0:y1, x0:x1]
        hsv = cv2.cvtColor(roi, cv2.COLOR_RGB2HSV)
        gold = ((hsv[..., 0] >= 8) & (hsv[..., 0] <= 38) &
                (hsv[..., 1] > 65) & (hsv[..., 2] > 65)).astype(np.uint8)
        labels, count = ndi.label(gold)
        if count == 0: return None
        sizes = ndi.sum(gold, labels, range(1, count + 1))
        candidates = []
        for idx, area in enumerate(sizes, start=1):
            if area < 120: continue
            yy, xx = np.where(labels == idx)
            gx, gy = float(xx.mean() + x0), float(yy.mean() + y0)
            distance = float(np.hypot(gx - expected[0], gy - expected[1])) if expected else 0.0
            candidates.append((distance if expected else -float(area), int(area), idx, gx, gy, xx, yy))
        if not candidates: return None
        chosen = min(candidates, key=lambda item: item[0])
        _, area, idx, gx, gy, xx, yy = chosen
        x_min, x_max = int(xx.min() + x0), int(xx.max() + x0)
        y_min, y_max = int(yy.min() + y0), int(yy.max() + y0)
        return {
            'bbox': [x_min, y_min, x_max - x_min + 1, y_max - y_min + 1],
            'center': [round((x_min + x_max) / 2, 2), round((y_min + y_max) / 2, 2)],
            'pixel_centroid': [round(gx, 2), round(gy, 2)],
            'area': area,
            'aspect': round((x_max - x_min + 1) / max(1, y_max - y_min + 1), 3)
        }

    reference_motion = {}
    for label, image, landing in (
        ('ref01', K01, False), ('ref02', K02, False), ('ref03', K03, False),
        ('ref04', K04, True), ('ref05', K05, True), ('ref06', K06, True), ('ref07', K07, True)
    ):
        reference_motion[label] = seal_motion_stats(image, landing=landing)

    engine_motion = {}
    for key in ('t0.78', 't0.90', 't1.48', 't1.70', 't1.90', 't2.10',
                't2.40', 't2.72', 't2.82', 't3.05', 't6.38', 't7.15'):
        pose = poses.get(key)
        if pose:
            engine_motion[key] = {
                'pose': {name: round(float(pose[name]), 4) if isinstance(pose.get(name), (int, float)) else pose.get(name)
                         for name in ('x', 'y', 'rot', 'sx', 'sy', 'shadow', 'attached')},
                'pixels': seal_motion_stats(fr[key], expected=(pose['x'], pose['y']), landing=pose['y'] > 1250)
            }
    def bbox_delta(reference, engine):
        if not reference or not engine: return None
        rb, eb = reference['bbox'], engine['bbox']
        return {
            'center_delta': [round(engine['center'][i] - reference['center'][i], 2) for i in (0, 1)],
            'size_delta': [eb[i + 2] - rb[i + 2] for i in (0, 1)],
            'reference_bbox': rb, 'engine_bbox': eb
        }
    diagnostics['seal_motion_reference_metrics'] = {
        'reference_keyframes': reference_motion,
        'engine_frames': engine_motion,
        'comparisons': {
            'ref03_vs_t1.90': bbox_delta(reference_motion['ref03'], engine_motion.get('t1.90', {}).get('pixels')),
            'ref05_vs_t2.40': bbox_delta(reference_motion['ref05'], engine_motion.get('t2.40', {}).get('pixels')),
            'ref06_vs_t6.38': bbox_delta(reference_motion['ref06'], engine_motion.get('t6.38', {}).get('pixels')),
            'ref07_vs_t7.15': bbox_delta(reference_motion['ref07'], engine_motion.get('t7.15', {}).get('pixels'))
        },
        'note': 'Diagnostic only; no motion thresholds are gating. Gold HSV segmentation is applied identically to references and engine renders.'
    }

    ref03_stats = reference_motion['ref03']
    engine19_stats = engine_motion['t1.90']['pixels']
    seal19_delta = [engine19_stats['center'][i] - ref03_stats['center'][i] for i in (0, 1)]
    seal19_size_delta = [engine19_stats['bbox'][i + 2] - ref03_stats['bbox'][i + 2] for i in (0, 1)]
    seal19_center_error = float(np.hypot(*seal19_delta))
    seal19_size_error = max(abs(v) for v in seal19_size_delta)
    rec('seal-attached-pose-matches-ref03',
        bool(poses['t1.90']['attached']) and seal19_center_error <= 3.0 and seal19_size_error <= 5,
        center_delta_px=[round(v, 2) for v in seal19_delta],
        size_delta_px=seal19_size_delta,
        center_error_px=round(seal19_center_error, 2),
        max_size_error_px=seal19_size_error,
        reference_bbox=ref03_stats['bbox'], engine_bbox=engine19_stats['bbox'])

    # ---- Phase 1B: Ref02 gate. Same HSV gold segmentation on the approved keyframe and on the live render at t=0.78.
    # Engine numbers are measured at run time from the render; nothing below is hardcoded from earlier measurements.
    ref02_stats = reference_motion['ref02']; engine78_stats = engine_motion['t0.78']['pixels']
    save(K02[1060:1240, 380:570], 'seal_roi_reference02.png'); save(fr['t0.78'][1060:1240, 380:570], 'seal_roi_engine_0.78.png')
    if ref02_stats and engine78_stats:
        s78_delta = [engine78_stats['center'][i] - ref02_stats['center'][i] for i in (0, 1)]
        s78_size_delta = [engine78_stats['bbox'][i + 2] - ref02_stats['bbox'][i + 2] for i in (0, 1)]
        s78_cent_delta = [engine78_stats['pixel_centroid'][i] - ref02_stats['pixel_centroid'][i] for i in (0, 1)]
        s78_center_err = float(np.hypot(*s78_delta)); s78_size_err = max(abs(v) for v in s78_size_delta); s78_cent_err = float(np.hypot(*s78_cent_delta))
        rec('seal-attached-pose-matches-ref02',
            s78_center_err <= 2.0 and s78_size_err <= 2 and s78_cent_err <= 2.0,
            center_delta_px=[round(v, 2) for v in s78_delta], center_error_px=round(s78_center_err, 2),
            size_delta_px=s78_size_delta, max_size_error_px=s78_size_err,
            centroid_delta_px=[round(v, 2) for v in s78_cent_delta], centroid_error_px=round(s78_cent_err, 2),
            area_ratio_diagnostic=round(engine78_stats['area'] / max(1, ref02_stats['area']), 3),
            tolerances={'center_px': 2.0, 'max_size_px': 2, 'centroid_px': 2.0},
            reference_bbox=ref02_stats['bbox'], engine_bbox=engine78_stats['bbox'],
            reference_centroid=ref02_stats['pixel_centroid'], engine_centroid=engine78_stats['pixel_centroid'])
    else:
        rec('seal-attached-pose-matches-ref02', False, ref_stats=ref02_stats, render_stats=engine78_stats)

    # ---- Phase 1B: boundary diagnostic (diagnostic only; no new gate).
    # (a) the SEAL is isolated by gold segmentation and compared by centroid / bbox size / area;
    # (b) the full frame is compared separately, split into seal gold pixels / 10 px ring / everything else, so the pre-existing envelope-mesh
    #     vs. direct-envelope step is not attributed to the seal. Same-path control pairs give the natural per-step change.
    bfr, binfo, tstar = render_boundary_frames()
    bstat = {k: seal_motion_stats(bfr[k], expected=(binfo[k]['x'], binfo[k]['y'])) for k in bfr}
    pathname = lambda k: 'settling-plane' if binfo[k]['settling_path'] else 'attached'
    def seal_step(ka, kb):
        a, b_ = bstat[ka], bstat[kb]
        if not a or not b_: return None
        return {'from': ka, 'to': kb, 'from_t': binfo[ka]['t'], 'to_t': binfo[kb]['t'], 'path_from': pathname(ka), 'path_to': pathname(kb),
                'centroid_delta_px': [round(b_['pixel_centroid'][i] - a['pixel_centroid'][i], 3) for i in (0, 1)],
                'centroid_step_px': round(float(np.hypot(b_['pixel_centroid'][0] - a['pixel_centroid'][0], b_['pixel_centroid'][1] - a['pixel_centroid'][1])), 3),
                'bbox_center_delta_px': [round(b_['center'][i] - a['center'][i], 2) for i in (0, 1)],
                'bbox_size_delta_px': [b_['bbox'][i + 2] - a['bbox'][i + 2] for i in (0, 1)],
                'area_delta_px': b_['area'] - a['area'], 'area_ratio': round(b_['area'] / max(1, a['area']), 5)}
    def seal_gold_mask(image, expected):
        # Same ROI and HSV gold rule as seal_motion_stats, but returns the selected component as a full-frame mask.
        x0, x1, y0, y1 = 350, 600, 900, 1300
        hsv = cv2.cvtColor(image[y0:y1, x0:x1], cv2.COLOR_RGB2HSV)
        gold = ((hsv[..., 0] >= 8) & (hsv[..., 0] <= 38) & (hsv[..., 1] > 65) & (hsv[..., 2] > 65)).astype(np.uint8)
        labels, count = ndi.label(gold); best = None
        for idx in range(1, count + 1):
            m_ = labels == idx
            if int(m_.sum()) < 120: continue
            yy_, xx_ = np.where(m_); dist = float(np.hypot(xx_.mean() + x0 - expected[0], yy_.mean() + y0 - expected[1]))
            if best is None or dist < best[0]: best = (dist, m_)
        full = np.zeros((H, W), bool)
        if best is not None: full[y0:y1, x0:x1] = best[1]
        return full
    bmask = {k: seal_gold_mask(bfr[k], (binfo[k]['x'], binfo[k]['y'])) for k in bfr}
    mask_consistent = all(bstat[k] and int(bmask[k].sum()) == bstat[k]['area'] for k in bfr)
    def frame_step(ka, kb):
        fa, fb = bfr[ka], bfr[kb]; la, lb = luma(fa), luma(fb); d = np.abs(lb - la); dc = np.abs(fb.astype(int) - fa.astype(int)).max(-1)
        gold_u = bmask[ka] | bmask[kb]; ring = ndi.binary_dilation(gold_u, iterations=10) & ~gold_u; zone = ndi.binary_dilation(gold_u, iterations=12)
        rest = ~(gold_u | ring)
        env_in = ndi.binary_erosion(S02, iterations=10) & ~ndi.binary_dilation(m02, iterations=10) & ~zone
        part = lambda m_: {'px': int(m_.sum()), 'max_abs_channel_level': int(dc[m_].max()), 'px_changed_gt6': int((dc[m_] > 6).sum()), 'mean_abs_luma': round(float(d[m_].mean()), 4)}
        return {'from': ka, 'to': kb, 'path_from': pathname(ka), 'path_to': pathname(kb),
                'full_frame': {'max_abs_channel_level': int(dc.max()), 'mean_abs_luma': round(float(d.mean()), 4), 'px_changed_gt6': int((dc > 6).sum())},
                'seal_gold_pixels': dict(part(gold_u), mask_xor_px=int((bmask[ka] ^ bmask[kb]).sum())),
                'seal_ring_10px': part(ring),
                'everything_else_envelope_lip_edges_background': part(rest),
                'envelope_interior_excluding_seal': {'px': int(env_in.sum()), 'mean_abs_luma': round(float(d[env_in].mean()), 3),
                                                      'median_signed_luma': round(float(np.median((lb - la)[env_in])), 3), 'p99_abs_luma': round(float(np.percentile(d[env_in], 99)), 2),
                                                      'max_abs_luma': round(float(d[env_in].max()), 2)}}
    pairs = {'requested_0.7799_to_0.7801': ('req_0.7799', 'req_0.7801'), 'requested_0.7799_to_0.7800': ('req_0.7799', 'req_0.7800'), 'requested_0.7800_to_0.7801': ('req_0.7800', 'req_0.7801'),
             'switch_crossing_settling_to_attached': ('sw_below', 'sw_above'),
             'control_same_path_settling': ('sw_ctrl_below', 'sw_below'), 'control_same_path_attached': ('sw_above', 'sw_ctrl_above')}
    switch_straddles = pathname('sw_below') == 'settling-plane' and pathname('sw_above') == 'attached'
    boundary = {'note': 'Diagnostic only; no threshold gates this. Seal metrics use the identical gold HSV segmentation as the keyframe comparisons. '
                        'The full-frame step is reported separately: Phase 1A recorded a pre-existing envelope-mesh vs direct-envelope level step that is not caused by the seal.',
                'render_path_switch_t': round(tstar, 6), 'switch_pair_straddles_paths': switch_straddles, 'gold_mask_matches_seal_stats_area': mask_consistent,
                'requested_times_paths': sorted({pathname(k) for k in REQUESTED_BOUNDARY_TIMES}),
                'frames': {k: {'t': binfo[k]['t'], 'path': pathname(k), 'one_minus_settle': float(1 - binfo[k]['settle']),
                               'pose': {n: round(float(binfo[k][n]), 4) for n in ('x', 'y', 'sx', 'sy')}, 'seal': bstat[k]} for k in bfr},
                'seal_steps': {k: seal_step(*v) for k, v in pairs.items()},
                'frame_steps': {k: frame_step(*v) for k, v in pairs.items()}}
    diagnostics['seal_boundary_t0.78'] = boundary
    diagnostics['seal_ref02_vs_t0.78'] = {'reference': ref02_stats, 'engine': engine78_stats}
    save(np.hstack([bfr[k][1060:1240, 380:570] for k in ('sw_below', 'sw_above', 'req_0.7799', 'req_0.7800', 'req_0.7801')]), 'boundary_seal_roi_switch_below_above_then_0.7799_0.78_0.7801.png')
    for nm, (ka, kb) in (('switch_crossing', ('sw_below', 'sw_above')), ('requested', ('req_0.7799', 'req_0.7801')), ('control_settling', ('sw_ctrl_below', 'sw_below')), ('control_attached', ('sw_above', 'sw_ctrl_above'))):
        save(np.dstack([np.clip(np.abs(luma(bfr[kb]) - luma(bfr[ka])) * 16, 0, 255)] * 3), f'boundary_diff_{nm}_x16.png')
    print('BOUNDARY switch t* =', round(tstar, 6), 'straddles:', switch_straddles)
    for k in pairs: print('BOUNDARY seal ', k, boundary['seal_steps'][k]); print('BOUNDARY frame', k, boundary['frame_steps'][k])

    def hough_seal_center(image):
        crop = image[1280:1600, 350:600]
        gray = cv2.cvtColor(crop, cv2.COLOR_RGB2GRAY)
        circles = cv2.HoughCircles(cv2.medianBlur(gray, 5), cv2.HOUGH_GRADIENT,
                                   dp=1.2, minDist=60, param1=100, param2=30,
                                   minRadius=45, maxRadius=85)
        if circles is None: return None
        choices = circles[0]
        # The approved seal is near (474,1401); prefer the detected circle nearest that fixed reference zone.
        selected = min(choices, key=lambda c: (c[0] + 350 - 474.2) ** 2 + (c[1] + 1280 - 1400.6) ** 2)
        return {'center':[round(float(selected[0] + 350),2),round(float(selected[1] + 1280),2)],
                'radius':round(float(selected[2]),2)}
    ref05_circle = hough_seal_center(K05)
    landing_pose = poses['t2.40']
    if ref05_circle:
        landing_center_error = float(np.hypot(landing_pose['x']-ref05_circle['center'][0],
                                              landing_pose['y']-ref05_circle['center'][1]))
        alpha_radius = (coin_bbox[2] - 1) / 2
        rendered_radius = alpha_radius * (146 / 156) * float(landing_pose['sx'])
        landing_radius_error = abs(rendered_radius - ref05_circle['radius'])
    else:
        landing_center_error = 999.0; rendered_radius = 0.0; landing_radius_error = 999.0
    rec('detached-seal-round-at-ref05',
        bool(ref05_circle) and not bool(landing_pose['attached']) and
        landing_center_error <= 3.0 and landing_radius_error <= 3.0 and
        abs(landing_pose['sx']-landing_pose['sy']) <= .001 and
        1.0 <= landing_pose['sx'] <= 1.06,
        reference_circle=ref05_circle,
        render_geometry={'center':[round(landing_pose['x'],2),round(landing_pose['y'],2)],
                         'radius_from_alpha':round(rendered_radius,2)},
        center_error_px=round(landing_center_error,2), radius_error_px=round(landing_radius_error,2),
        pose={'x':round(landing_pose['x'],2),'y':round(landing_pose['y'],2),
              'sx':round(landing_pose['sx'],3),'sy':round(landing_pose['sy'],3),'attached':landing_pose['attached']})

    # exposure-match engine render to 02 (per-channel gain over the region outside envelope+foliage), then compare
    def matched(a, ref, valid):
        gains = [float(ref[..., i][valid].mean() / max(1, a[..., i][valid].mean())) for i in range(3)]
        return np.clip(a.astype(np.float32) * np.array(gains, np.float32), 0, 255), [round(x, 3) for x in gains]
    out_env = ~ndi.binary_dilation(S02, iterations=14) & ~ndi.binary_dilation(m02, iterations=6)
    po, gains = matched(fr['plate_only'], K02, out_env)
    d_out = np.abs(luma(po) - luma(K02))[out_env]
    rec('plate-only-vs-02-outside-envelope', d_out.mean() < 3.0 and np.percentile(d_out, 99) < 25, mean_abs_luma=round(float(d_out.mean()), 2), p99=round(float(np.percentile(d_out, 99)), 1), gains=gains)
    top = slice(0, 700); ec = float(np.corrcoef(edges(luma(po))[top].ravel(), edges(luma(K02))[top].ravel())[0, 1])
    rec('plate-only-edge-corr-vs-02', ec > 0.9, edge_corr=round(ec, 3))
    fin, gains2 = matched(fr['t0.78'], K02, out_env)
    inside = ndi.binary_erosion(S02, iterations=10) & ~ndi.binary_dilation(m02, iterations=10)
    d_in = np.abs(luma(fin) - luma(K02))[inside]; d_out2 = np.abs(luma(fin) - luma(K02))[out_env]
    rec('settled-frame-vs-02-outside', d_out2.mean() < 3.0, mean_abs_luma=round(float(d_out2.mean()), 2))
    rec('settled-frame-vs-02-envelope-interior', d_in.mean() < 14.0, mean_abs_luma=round(float(d_in.mean()), 2), note='keyframe-to-keyframe baseline is 5.7..13.2')
    diff = np.abs(luma(fin) - luma(K02)); dm = (np.clip(diff * 4, 0, 255)).astype(np.uint8); save(np.dstack([dm] * 3), 'diff_t0.78_vs_02_x4.png')
    save(np.hstack([K02, fr['t0.78'], fr['t0.00']]), 'compare_02_t0.78_t0.00.png')
    # closed envelope top edge (settled frame) must sit where 02 has it
    def top_edge(a):
        v = velvet_mask(a)[785:830, 110:830]
        return np.where(v.any(0), v.argmax(0), 45) + 785
    de = np.abs(top_edge(fr['t0.78']) - top_edge(K02))
    rec('settled-top-edge-matches-02', np.median(de) <= 2 and np.percentile(de, 95) <= 4, median_px=float(np.median(de)), p95_px=float(np.percentile(de, 95)))
    # right edge: per-band half-max crossing of the red channel (velvet plateau -> background), sub-pixel, so it is independent of exposure
    # and of any fixed colour rule (the render is darker than 02 near the lower right, which broke the old velvet-rule measurement).
    # Bands with weak velvet/background contrast (<20 levels in 02, rows < ~950 where the wall shadow lies behind the edge) are skipped.
    def right_edge_x(a, y0, y1, x_lo=800, x_hi=905):
        p_ = np.convolve(a[y0:y1, :, 0].astype(np.float64).mean(0), np.ones(3) / 3, 'same'); seg = p_[x_lo:x_hi]
        hi, lo = np.median(p_[x_lo:x_lo + 20]), np.median(p_[x_hi - 15:x_hi])
        if hi - lo < 20: return None
        below = np.where(seg < (hi + lo) / 2)[0]
        if not len(below) or below[0] == 0: return None
        i = below[0]; return float(x_lo + i - 1 + (seg[i - 1] - (hi + lo) / 2) / (seg[i - 1] - seg[i]))
    def edge_deltas(a):
        d = []
        for y0 in range(950, 1390, 40):
            ref_x, got_x = right_edge_x(K02, y0, y0 + 40), right_edge_x(a, y0, y0 + 40)
            if ref_x is not None and got_x is not None: d.append(got_x - ref_x)
        return np.array(d)
    re_d = edge_deltas(fr['t0.78'])
    ctrl = fr['t0.78'].copy(); ctrl[:, 800:934] = fr['t0.78'][:, 807:941]      # positive control: same render with the right edge pulled 7 px left
    ctrl_d = edge_deltas(ctrl)
    RE_TOL = 3.0   # measured current max |delta| 0.89 px over 10 bands; ~3x that, 4 px short of the 7 px regression; measurement noise is ~0.1 px
    rec('settled-right-edge-matches-02', len(re_d) >= 8 and float(np.abs(re_d).max()) <= RE_TOL and len(ctrl_d) >= 8 and float(np.abs(ctrl_d).max()) > RE_TOL,
        bands=len(re_d), max_abs_px=round(float(np.abs(re_d).max()), 2) if len(re_d) else None, median_px=round(float(np.median(re_d)), 2) if len(re_d) else None,
        tol_px=RE_TOL, control_shift7_max_abs_px=round(float(np.abs(ctrl_d).max()), 2) if len(ctrl_d) else None, deltas=[round(float(x), 2) for x in re_d])

    # foliage must not move during the settle; background must not drift
    st = ndi.binary_erosion(m02, iterations=3) & (plants[..., 3] > 250)
    dg = np.abs(luma(fr['t0.00']) - luma(fr['t0.78']))[st]; rec('foliage-static-during-settle', dg.mean() < 0.5, mean_abs_luma=round(float(dg.mean()), 3), px=int(st.sum()))
    far = ~ndi.binary_dilation(S02, iterations=60) & ~ndi.binary_dilation(m02, iterations=6)
    dd = np.abs(luma(fr['t0.00']) - luma(fr['t0.78']))[far]; rec('background-static-during-settle', dd.mean() < 0.3, mean_abs_luma=round(float(dd.mean()), 3))

    # card tail: the card box ends ~22px below the true envelope bottom (y=1417); it must never show below the envelope while it is inside
    srv2, base2 = serve(); tails = {}
    with sync_playwright() as pw:
        b = launch(pw); p = b.new_page(viewport={'width': 941, 'height': 1672}, device_scale_factor=1); p.goto(base2 + '/index.html'); p.wait_for_function("!!window.DZEnvelopeEngine", timeout=20000)
        for tt in (2.0, 2.2, 2.4, 2.6):
            u = p.evaluate(PAGE_JS, tt); a_ = np.asarray(Image.open(__import__('io').BytesIO(base64.b64decode(u.split(',')[1]))).convert('RGB'))
            roi_pale = a_[1422:1445, 140:780].astype(int).mean(-1) > 170
            yy_tail, xx_tail = np.mgrid[1422:1445, 140:780]
            seal_footprint = (xx_tail - 474) ** 2 + (yy_tail - 1401) ** 2 < 70 ** 2
            # The landed gold seal legitimately overlaps this band; exclude only its measured circular footprint.
            tails[str(tt)] = int((roi_pale & ~seal_footprint).sum())
        b.close()
    srv2.shutdown(); rec('card-tail-hidden-below-envelope', max(tails.values()) < 150, pale_px_by_t=tails, baseline_old_assets=31)

    # inner mouth must not stick out past the envelope silhouette (dark triangles at both top corners). Hiding it may only change
    # pixels inside the silhouette columns, closed (0.78), flap lifting (1.9) and open (2.4).
    srv3, base3 = serve(); stray = {}
    with sync_playwright() as pw:
        b = launch(pw); p = b.new_page(viewport={'width': 941, 'height': 1672}, device_scale_factor=1); p.goto(base3 + '/index.html'); p.wait_for_function("!!window.DZEnvelopeEngine", timeout=20000)
        p.evaluate(PAGE_JS, 0)
        shot = lambda t, hide: np.asarray(Image.open(__import__('io').BytesIO(base64.b64decode(p.evaluate('''([t, h]) => { const e = window.__e, keep = {...e.assets};
            if (h) { const c = document.createElement('canvas'); c.width = c.height = 2; e.assets.innerMouth = c; }
            e.render(t); const u = e.canvas.toDataURL('image/png'); e.assets = keep; return u; }''', [t, hide]).split(',')[1]))).convert('RGB')).astype(int)
        for tt in (0.78, 1.9, 2.4):
            diff = np.abs(shot(tt, False) - shot(tt, True)).max(-1) > 6
            stray[str(tt)] = int(diff[806:826, 60:83].sum() + diff[806:826, 856:880].sum())   # 02 outline: x~84..854 here
        b.close()
    srv3.shutdown(); rec('inner-mouth-inside-silhouette', max(stray.values()) == 0, stray_px_by_t=stray)

    # provenance: lets qa/ci_publish.py tell this run's report from one committed by an earlier run
    sha = os.environ.get('SOURCE_SHA') or subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    out = dict(milestone='B1', source_sha=sha, run_url=os.environ.get('RUN_URL', 'local'), generated_at=stamp, all_pass=all(r['result'] == 'PASS' for r in results), tests=results, diagnostics=diagnostics)
    (ROOT / 'qa' / 'b1-results.json').write_text(json.dumps(out, indent=1)); print('ALL PASS' if out['all_pass'] else 'SOME FAIL')
    sys.exit(0 if out['all_pass'] else 1)

if __name__ == '__main__':
    main()
