#!/usr/bin/env python3
"""B2-CP1B2A: reproducible envelope pixel measurements. MEASUREMENT ONLY.

Reads six envelope assets and reference frames 04-07; writes JSON and diagnostic PNGs under --output-dir.
It never writes anywhere else. Dependencies: Pillow, NumPy, SciPy.

    python measure_envelope_pixels.py --repo-root . --output-dir forensics/b2/envelope/pixel_measurements/output

The runtime V-pocket clip polygon (src/engine.js) is NOT measured here (CP1B2B).
"""
import argparse
import hashlib
import json
import platform
import re
import sys
from pathlib import Path

import numpy as np
import PIL
import scipy
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

ASSETS = ['envelope-body-open', 'front-pocket', 'inner-mouth', 'flap-front', 'flap-back', 'top-lip']
REFS = ['04', '05', '06', '07']
SCENE = (941, 1672)

# Asset-local -> scene mapping, taken from the draw calls in src/engine.js (identity camera, settled plane).
OFFSET = {'envelope-body-open': (75, 812), 'front-pocket': (75, 850), 'inner-mouth': (75, 812), 'top-lip': (80, 796)}

# Search priors in scene px, read by eye from ref04. They only bound where a detector looks (+- the stated band);
# every reported coordinate is a pixel measurement inside that band.
NOTCH_SEED = [(400, 1163), (408, 1159), (417, 1157), (428, 1159), (438, 1165), (450, 1174), (460, 1177),
              (471, 1178), (482, 1177), (492, 1174), (502, 1167), (510, 1160), (521, 1157), (532, 1159), (542, 1165)]
# Ref07 draws the rounded notch differently from ref04-06 (higher shoulders and bottom), and patch matching
# cannot align it, so it has its own eye-read prior.
NOTCH_SEED_07 = [(393, 1161), (407, 1152), (423, 1148), (437, 1150), (453, 1159), (463, 1164), (475, 1165),
                 (488, 1163), (500, 1157), (510, 1151), (521, 1149), (533, 1151), (543, 1158)]
NOTCH_BAND = 6
CREASE_SEEDS = {   # name: ((x0, y0), (x1, y1))
    'lower_flap_left': ((250, 1290), (385, 1175)),
    'lower_flap_right': ((555, 1176), (790, 1355)),
    'side_flap_left': ((150, 897), (400, 1137)),
    'side_flap_right': ((535, 1137), (780, 904)),
}
CREASE_BAND = 14

# Registration patches in scene px: (x0, y0, x1, y1)
PATCHES = {
    'notch': (400, 1146, 540, 1200),
    'lower_crease_left': (290, 1180, 380, 1260),
    'lower_crease_right': (600, 1200, 700, 1290),
    'lower_centre': (420, 1215, 520, 1300),
    'side_edge_left': (64, 900, 112, 1060),
    'side_edge_right': (838, 920, 890, 1180),
    'bottom_edge': (560, 1385, 760, 1435),
}
SEARCH = 24

TH = dict(alpha_solid=128, paper_r_min=120, paper_g_over_r_min=0.55, paper_b_over_r_min=0.38,
          ridge_bg_sigma_y=4.0, ridge_min_response_dn=3.0, ridge_step_penalty=0.6,
          ridge_response_cap_dn=12.0, notch_seed_distance_penalty=0.7, ncc_lowpass_sigma=1.5, ncc_highpass_sigma=20.0, ridge_snap_px=2,
          ncc_low_confidence=0.80, edge_min_gradient_dn=14.0, edge_window_px=14)


def r2(v):
    return None if v is None or not np.isfinite(v) else round(float(v), 2)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(obj, path):
    text = json.dumps(obj, indent=1, allow_nan=False)
    # keep numeric rows on one line so the file stays readable
    text = re.sub(r'\[\s+((?:(?:-?[\d.eE+-]+|null|true|false),?\s+)+)\]',
                  lambda m: '[' + ' '.join(m.group(1).split()) + ']', text)
    json.loads(text)
    path.write_text(text + '\n')


def runs(values):
    """[start, end] inclusive runs of consecutive integers."""
    out = []
    for v in values:
        v = int(v)
        if out and v == out[-1][1] + 1:
            out[-1][1] = v
        else:
            out.append([v, v])
    return out


def bbox(mask):
    ys, xs = np.nonzero(mask)
    if not len(xs):
        return None
    return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]


def to_scene(box, off):
    return None if box is None or off is None else [box[0] + off[0], box[1] + off[1], box[2] + off[0], box[3] + off[1]]


# ---------------------------------------------------------------- assets
def colour_stats(rgb, mask):
    px = rgb[mask]
    if not len(px):
        return None
    lum = px @ np.array([0.2126, 0.7152, 0.0722])
    packed = (px[:, 0].astype(np.uint32) << 16) | (px[:, 1].astype(np.uint32) << 8) | px[:, 2]
    return dict(pixels=int(len(px)), mean_rgb=[r2(v) for v in px.mean(0)], std_rgb=[r2(v) for v in px.std(0)],
                min_rgb=[int(v) for v in px.min(0)], max_rgb=[int(v) for v in px.max(0)],
                unique_colours=int(len(np.unique(packed))),
                luma_percentiles_1_50_99=[r2(v) for v in np.percentile(lum, [1, 50, 99])])


def silhouette(mask):
    rows = [[int(y), int(np.argmax(mask[y])), int(mask.shape[1] - 1 - np.argmax(mask[y, ::-1]))]
            for y in range(mask.shape[0]) if mask[y].any()]
    cols = [[int(x), int(np.argmax(mask[:, x])), int(mask.shape[0] - 1 - np.argmax(mask[::-1, x]))]
            for x in range(mask.shape[1]) if mask[:, x].any()]
    return rows, cols


def line_fit(pts, keep_px=1.5, rounds=4):
    """Robust y = m*x + c."""
    pts = np.asarray(pts, float)
    if len(pts) < 8:
        return None
    use = np.ones(len(pts), bool)
    for _ in range(rounds):
        m, c = np.polyfit(pts[use, 0], pts[use, 1], 1)
        res = pts[:, 1] - (m * pts[:, 0] + c)
        new = np.abs(res - np.median(res[use])) <= max(keep_px, 2.5 * np.median(np.abs(res[use])))
        if new.sum() < 8:
            break
        use = new
    res = pts[use, 1] - (m * pts[use, 0] + c)
    return dict(slope=round(float(m), 5), intercept=r2(c), angle_deg=r2(np.degrees(np.arctan(m))),
                rms_px=r2(np.sqrt((res ** 2).mean())), points_used=int(use.sum()), points_total=int(len(pts)),
                x_range=[r2(pts[use, 0].min()), r2(pts[use, 0].max())])


def measure_asset(name, rgba, fmt, mode, path, repo):
    a, rgb = rgba[..., 3], rgba[..., :3]
    h, w = a.shape
    solid = a >= TH['alpha_solid']
    s8 = np.ones((3, 3), bool)
    lab, n = ndi.label(solid, structure=s8)
    comps = []
    for i in range(n):
        m = lab == i + 1
        comps.append(dict(pixels=int(m.sum()), bbox=bbox(m)))
    comps.sort(key=lambda c: -c['pixels'])
    holes_mask = ndi.binary_fill_holes(solid) & ~solid
    hlab, hn = ndi.label(holes_mask)
    holes = sorted((dict(pixels=int((hlab == i + 1).sum()), bbox=bbox(hlab == i + 1)) for i in range(hn)),
                   key=lambda c: -c['pixels'])
    rows, cols = silhouette(solid)
    off = OFFSET.get(name)
    out = dict(
        source=str(path.relative_to(repo)), sha256=sha256(path), format=fmt, mode=mode, width=w, height=h,
        coordinate_system='asset-local pixels, origin top-left, boxes are [x0, y0, x1, y1) half-open',
        asset_to_scene_offset=list(off) if off else None,
        alpha=dict(histogram_256=[int(v) for v in np.bincount(a.ravel(), minlength=256)],
                   transparent_pct=r2(100 * (a == 0).mean()), partial_pct=r2(100 * ((a > 0) & (a < 255)).mean()),
                   opaque_pct=r2(100 * (a == 255).mean()),
                   bbox_alpha_gt0=bbox(a > 0), bbox_alpha_ge128=bbox(solid), bbox_alpha_eq255=bbox(a == 255),
                   bbox_alpha_eq0=bbox(a == 0)),
        bbox_alpha_ge128_scene=to_scene(bbox(solid), off),
        components_alpha_ge128=dict(count=n, largest=comps[:8]),
        holes_alpha_lt128_enclosed=dict(count=hn, largest=holes[:8]),
        colour_opaque=colour_stats(rgb, a == 255),
        colour_under_alpha0=colour_stats(rgb, a == 0),
        silhouette=dict(note='alpha>=128 extents, asset-local', rows_y_left_right=rows, columns_x_top_bottom=cols),
    )
    if rows:
        ys = np.array([r[0] for r in rows])
        inner = (ys >= np.percentile(ys, 10)) & (ys <= np.percentile(ys, 90))
        fits = {}
        for side, idx in (('left', 1), ('right', 2)):   # fitted as x = m*y + c
            fits[side + '_x_of_y'] = line_fit([[r[0], r[idx]] for r, k in zip(rows, inner) if k])
        out['silhouette']['side_fits'] = fits
    if name == 'flap-back':
        r, g = rgb[..., 0].astype(float), rgb[..., 1].astype(float)
        top = bbox(solid)[1]
        warm = solid & (g > 0.45 * np.maximum(r, 1)) & (r > 60)
        warm[top + 24:] = False
        out['apex_warm_pixels'] = dict(rule='alpha>=128, R>60, G>0.45R, first 24 rows of the silhouette (colour flag only)',
                                       count=int(warm.sum()), bbox=bbox(warm),
                                       mean_rgb=[r2(v) for v in rgb[warm].mean(0)] if warm.any() else None)
    return out


def compare_body_pocket(body, pocket):
    dy = OFFSET['front-pocket'][1] - OFFSET['envelope-body-open'][1]
    b = body[dy:dy + pocket.shape[0], :pocket.shape[1]]
    d_rgb = np.abs(b[..., :3].astype(int) - pocket[..., :3].astype(int)).max(-1)
    d_a = np.abs(b[..., 3].astype(int) - pocket[..., 3].astype(int))

    def block(mask):
        diff = mask & (d_rgb > 0)
        return dict(pixels=int(mask.sum()), differing=int(diff.sum()), max_channel_delta=int(d_rgb[mask].max()) if mask.any() else 0,
                    differing_bbox_pocket_local=bbox(diff))
    return dict(
        dimensions=dict(body=[body.shape[1], body.shape[0]], pocket=[pocket.shape[1], pocket.shape[0]],
                        compared_region_in_body=[0, dy, pocket.shape[1], dy + pocket.shape[0]]),
        rgb_exactly_equal_all_pixels=bool((d_rgb == 0).all()),
        alpha_exactly_equal=bool((d_a == 0).all()),
        rgb_difference=dict(all_pixels=block(np.ones_like(d_a, bool)), both_alpha_255=block((b[..., 3] == 255) & (pocket[..., 3] == 255)),
                            pocket_alpha_gt0=block(pocket[..., 3] > 0)),
        alpha_difference=dict(differing=int((d_a > 0).sum()), max_delta=int(d_a.max()), bbox_pocket_local=bbox(d_a > 0)),
    ), d_rgb, d_a


# ---------------------------------------------------------------- tracing
def paper_mask(rgb):
    r, g, b = (rgb[..., i].astype(float) for i in range(3))
    return (r >= TH['paper_r_min']) & (g >= TH['paper_g_over_r_min'] * r) & (b >= TH['paper_b_over_r_min'] * r)


def ridge_response(rgb, exclude):
    """Thin bright rim = red channel minus its vertical local mean. Excluded pixels do not enter the mean."""
    red = rgb[..., 0].astype(float)
    valid = (~exclude).astype(float)
    red = ndi.gaussian_filter1d(red * valid, 0.9, axis=1) / np.maximum(ndi.gaussian_filter1d(valid, 0.9, axis=1), 1e-6)
    num = ndi.gaussian_filter1d(red * valid, TH['ridge_bg_sigma_y'], axis=0)
    den = ndi.gaussian_filter1d(valid, TH['ridge_bg_sigma_y'], axis=0)
    resp = red - num / np.maximum(den, 1e-6)
    resp[exclude] = 0
    return np.clip(resp, 0, None)


def dp_path(resp, xs, centres, band, seed_penalty=0.0):
    """Maximum-response path through a band around the seed, at most 2 px vertical step per column."""
    offs = np.arange(-band, band + 1)
    ys = np.round(centres).astype(int)[None, :] + offs[:, None]
    # The cap stops a brighter neighbouring crease from outbidding the faint flap rim where the two meet.
    val = np.minimum(resp[np.clip(ys, 0, resp.shape[0] - 1), xs[None, :]], TH['ridge_response_cap_dn'])
    val = val - seed_penalty * np.abs(offs)[:, None]
    score, back = val[:, 0].copy(), np.zeros(val.shape, int)
    for i in range(1, len(xs)):
        yprev, ynow = ys[:, i - 1], ys[:, i]
        step = np.abs(ynow[:, None] - yprev[None, :])
        total = score[None, :] - TH['ridge_step_penalty'] * step
        total[step > 2] = -1e18
        back[:, i] = np.argmax(total, axis=1)
        score = total[np.arange(len(offs)), back[:, i]] + val[:, i]
    k = int(np.argmax(score))
    path = []
    for i in range(len(xs) - 1, -1, -1):
        y0, x = int(ys[k, i]), int(xs[i])
        # snap to the nearest true peak of the uncapped response, so the seed penalty cannot bias the coordinate
        y = next((c for d in range(TH['ridge_snap_px'] + 1) for c in sorted((y0 - d, y0 + d), key=lambda c: -resp[c, x])
                  if resp[c, x] >= resp[c - 1, x] and resp[c, x] >= resp[c + 1, x] and resp[c, x] > 0), None)
        v = float(resp[y if y is not None else y0, x])
        ok = y is not None and v >= TH['ridge_min_response_dn'] and abs(offs[k]) < band
        sub = 0.0
        if ok:
            a, c = resp[y - 1, x], resp[y + 1, x]
            den = a - 2 * v + c
            if den < -1e-9:
                sub = float(np.clip(0.5 * (a - c) / den, -0.5, 0.5))
        path.append((x, y + sub if ok else None, v))
        k = back[k, i]
    return path[::-1]


def circle_fit(pts):
    p = np.asarray(pts, float)
    A = np.c_[2 * p, np.ones(len(p))]
    sol = np.linalg.lstsq(A, (p ** 2).sum(1), rcond=None)[0]
    cx, cy = sol[0], sol[1]
    r = np.sqrt(sol[2] + cx ** 2 + cy ** 2)
    res = np.hypot(p[:, 0] - cx, p[:, 1] - cy) - r
    return dict(centre=[r2(cx), r2(cy)], radius_px=r2(r), rms_px=r2(np.sqrt((res ** 2).mean())), points=len(p))


def turns_down(pts, shoulder_x, shoulder_y, direction):
    """A shoulder is real only if the rim falls again on its outer side."""
    d = (pts[:, 0] - shoulder_x) * direction
    sel = pts[(d >= 8) & (d <= 20), 1]
    return bool(len(sel) >= 4 and np.median(sel) >= shoulder_y + 1.0)


def notch_metrics(path):
    pts = np.array([(x, y) for x, y, _ in path if y is not None], float)
    detected = len(pts) / len(path)
    out = dict(columns_searched=len(path), columns_detected=int(len(pts)), detected_fraction=r2(detected),
               median_response_dn=r2(np.median([v for _, _, v in path])),
               trace_x_y=[[int(x), r2(y)] for x, y, _ in path])
    if len(pts) < 20:
        out.update(confidence='unusable', reason='fewer than 20 detected columns')
        return out
    mid = pts[(pts[:, 0] >= 445) & (pts[:, 0] <= 500)]
    left = pts[(pts[:, 0] >= 405) & (pts[:, 0] <= 438)]
    right = pts[(pts[:, 0] >= 505) & (pts[:, 0] <= 540)]
    if len(mid) < 10 or len(left) < 8 or len(right) < 8:
        out.update(confidence='unusable', reason='shoulder or bottom section not detected')
        return out

    def extremum(sec, sign):
        sm = ndi.median_filter(sec[:, 1], 5, mode='nearest')
        best = sm.max() if sign > 0 else sm.min()
        xs = sec[:, 0][np.abs(sm - best) <= 0.5]
        return [r2(np.median(xs)), r2(best)], [r2(xs.min()), r2(xs.max())]
    bottom, bottom_span = extremum(mid, 1)
    ls, ls_span = extremum(left, -1)
    rs, rs_span = extremum(right, -1)
    arc = mid[mid[:, 1] >= bottom[1] - 6]
    out.update(left_shoulder_xy=ls, right_shoulder_xy=rs, bottom_xy=bottom,
               bottom_x_span_within_half_px=bottom_span, shoulder_x_spans=[ls_span, rs_span],
               depth_below_mean_shoulder_px=r2(bottom[1] - (ls[1] + rs[1]) / 2),
               shoulder_separation_px=r2(rs[0] - ls[0]),
               bottom_arc_circle_fit=circle_fit(arc) if len(arc) >= 8 else None,
               shoulders_turn_down_left_right=[turns_down(pts, ls[0], ls[1], -1), turns_down(pts, rs[0], rs[1], 1)],
               confidence='high' if detected >= 0.9 else 'medium' if detected >= 0.7 else 'low')
    if not all(out['shoulders_turn_down_left_right']):
        out.update(confidence='low', reason='a shoulder does not turn down outward; the trace may follow another crease')
    return out


def trace_crease(resp, p0, p1, shift):
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = shift
    xs = np.arange(int(round(x0 + dx)), int(round(x1 + dx)) + 1)
    centres = y0 + dy + (y1 - y0) * (xs - (x0 + dx)) / (x1 - x0)
    path = dp_path(resp, xs, centres, CREASE_BAND)
    pts = [(x, y) for x, y, _ in path if y is not None]
    frac = len(pts) / len(path)
    fit = line_fit(pts)
    conf = 'unusable'
    if fit and frac >= 0.5 and fit['rms_px'] <= 1.5:
        conf = 'high' if frac >= 0.85 and fit['rms_px'] <= 0.8 else 'medium'
    elif fit and frac >= 0.3:
        conf = 'low'
    return dict(detected_fraction=r2(frac), line_fit_y_of_x=fit, confidence=conf,
                trace_x_y_every_4px=[[int(x), r2(y)] for x, y, _ in path[::4]]), pts


# ---------------------------------------------------------------- registration
def ncc_shift(template, image, box, exclude):
    """Offset (dx, dy) such that template content at p appears in image at p + offset. Excluded image pixels are ignored."""
    x0, y0, x1, y1 = box
    t = template[y0:y1, x0:x1]
    scores = np.full((2 * SEARCH + 1, 2 * SEARCH + 1), -2.0)
    for j, dy in enumerate(range(-SEARCH, SEARCH + 1)):
        for i, dx in enumerate(range(-SEARCH, SEARCH + 1)):
            ya, yb, xa, xb = y0 + dy, y1 + dy, x0 + dx, x1 + dx
            if ya < 0 or xa < 0 or yb > image.shape[0] or xb > image.shape[1]:
                continue
            m = ~exclude[ya:yb, xa:xb]
            if m.mean() < 0.35:
                continue
            u = t[m] - t[m].mean()
            v = image[ya:yb, xa:xb][m]
            v = v - v.mean()
            d = np.sqrt((u * u).sum() * (v * v).sum())
            if d > 0:
                scores[j, i] = (u * v).sum() / d
    j, i = np.unravel_index(int(np.argmax(scores)), scores.shape)
    best = scores[j, i]
    if best < -1.5:
        return dict(dx=None, dy=None, ncc=None, confidence='unusable')

    def sub(a, b, c):
        den = a - 2 * b + c
        return float(np.clip(0.5 * (a - c) / den, -0.5, 0.5)) if den < -1e-12 and a > -1.5 and c > -1.5 else 0.0
    at_edge = i in (0, 2 * SEARCH) or j in (0, 2 * SEARCH)
    fx = 0.0 if at_edge else sub(scores[j, i - 1], best, scores[j, i + 1])
    fy = 0.0 if at_edge else sub(scores[j - 1, i], best, scores[j + 1, i])
    return dict(dx=r2(i - SEARCH + fx), dy=r2(j - SEARCH + fy), ncc=round(float(best), 4),
                confidence='low' if at_edge or best < TH['ncc_low_confidence'] else 'ok')


def luma(rgb):
    return rgb @ np.array([0.2126, 0.7152, 0.0722])


def bandpass(img, exclude):
    valid = (~exclude).astype(float)

    def smooth(s):   # normalised convolution: excluded pixels do not contribute
        return ndi.gaussian_filter(img * valid, s) / np.maximum(ndi.gaussian_filter(valid, s), 1e-6)
    return np.where(exclude, 0.0, smooth(TH['ncc_lowpass_sigma']) - smooth(TH['ncc_highpass_sigma']))


def annotate_patches(shifts):
    """State what each patch can constrain: a single straight edge only fixes the offset across itself."""
    for name, v in shifts.items():
        if name.startswith('lower_crease'):
            seed = CREASE_SEEDS['lower_flap_left' if name.endswith('left') else 'lower_flap_right']
            (x0, y0), (x1, y1) = seed
            n = np.array([-(y1 - y0), x1 - x0], float)
            n /= np.linalg.norm(n) * (1 if x1 > x0 else -1)
            v['constrains'] = 'offset across the crease only'
            v['across_crease_px_positive_is_downward'] = r2(v['dx'] * n[0] + v['dy'] * n[1]) if v['dx'] is not None else None
        else:
            v['constrains'] = {'bottom_edge': 'dy only', 'side_edge_left': 'dx only', 'side_edge_right': 'dx only'}.get(name, 'dx and dy')


def offset_summary(shifts):
    """Medians over confident patches, using each patch only for what it constrains."""
    good = {k: v for k, v in shifts.items() if v['confidence'] == 'ok'}
    out = dict(patches_ok=sorted(good), patches_total=len(shifts))
    for axis, only in (('dx', 'dx only'), ('dy', 'dy only')):
        used = [v[axis] for v in good.values() if v['constrains'] in ('dx and dy', only)]
        out['median_' + axis] = r2(np.median(used)) if used else None
        out[axis + '_range'] = [min(used), max(used)] if used else None
        out[axis + '_patches'] = len(used)
    across = [v['across_crease_px_positive_is_downward'] for v in good.values() if 'across_crease_px_positive_is_downward' in v]
    out['across_lower_creases_px'] = across or None
    return out


# ---------------------------------------------------------------- card boundary and silhouette
def card_component(mask, top):
    roi = np.zeros_like(mask)
    roi[top:1186, 118:812] = True
    m = ndi.binary_opening(mask & roi, np.ones((2, 2), bool))
    lab, n = ndi.label(m, structure=np.ones((3, 3), bool))
    if not n:
        return np.zeros_like(mask)
    central = ndi.sum(np.ones_like(mask[:, 350:581]), lab[:, 350:581], range(1, n + 1))
    return lab == 1 + int(np.argmax(central))


def card_boundary(card):
    cols = [x for x in range(card.shape[1]) if card[:, x].any()]
    if len(cols) < 100 or card.sum() < 500:
        return dict(confidence='unusable', reason='card region too small', pixels=int(card.sum())), []
    bottom = [(x, int(card.shape[0] - 1 - np.argmax(card[::-1, x]))) for x in cols]
    pts = np.array(bottom, float)
    ymax = pts[:, 1].max()
    apex_x = pts[:, 0][pts[:, 1] >= ymax - 1]
    out = dict(mask_pixels=int(card.sum()), scope='lower boundary only; wall of similar colour can join the mask at the top corners',
               lower_boundary_x_y_every_4px=[[int(x), int(y)] for x, y in bottom[::4]],
               lowest_y=int(ymax), lowest_y_x_runs_within_1px=runs(apex_x))
    left = line_fit([(x, y) for x, y in bottom if 200 <= x <= 400])
    right = line_fit([(x, y) for x, y in bottom if 540 <= x <= 740])
    out['left_diagonal_fit'], out['right_diagonal_fit'] = left, right
    is_v = bool(left and right and left['slope'] > 0.4 and right['slope'] < -0.4 and left['rms_px'] < 2.5 and right['rms_px'] < 2.5)
    out['lower_edge_is_v'] = is_v
    if is_v:
        x = (right['intercept'] - left['intercept']) / (left['slope'] - right['slope'])
        y = left['slope'] * x + left['intercept']
        out['virtual_v_apex_xy'] = [r2(x), r2(y)]
        out['rounding_gap_virtual_minus_lowest_px'] = r2(y - ymax)
        arc = pts[(pts[:, 0] >= 440) & (pts[:, 0] <= 520) & (pts[:, 1] >= ymax - 6)]
        out['rounded_tip'] = dict(lowest_xy=[r2(np.median(apex_x)), int(ymax)], arc_circle_fit=circle_fit(arc) if len(arc) >= 8 else None)
    out['confidence'] = 'medium'
    out['note'] = 'colour-threshold boundary (integer rows); antialias pixels make it uncertain by about +-1 px'
    return out, bottom


def strongest_edge(profile_rgb, centre):
    """Position of the largest colour step within +-window of centre along a 1-D RGB profile."""
    w = TH['edge_window_px']
    lo, hi = max(1, centre - w), min(len(profile_rgb) - 2, centre + w)
    sm = ndi.gaussian_filter1d(profile_rgb.astype(float), 0.8, axis=0)
    g = np.linalg.norm((sm[2:] - sm[:-2]), axis=1)     # g[i] is the step centred on pixel i+1
    seg = g[lo - 1:hi]
    k = int(np.argmax(seg)) + lo
    v = g[k - 1]
    if v < TH['edge_min_gradient_dn'] or k in (lo, hi):
        return None, float(v)
    a, c = g[k - 2], g[k]
    den = a - 2 * v + c
    return k + (float(np.clip(0.5 * (a - c) / den, -0.5, 0.5)) if den < -1e-9 else 0.0), float(v)


def outer_silhouette(rgb, body_solid):
    ox, oy = OFFSET['envelope-body-open']
    out, points = {}, {}
    for side, x_fallback in (('left', 84), ('right', 858)):
        samples, pts = [], []
        for y in range(740, 1401, 4):
            row = y - oy
            if 0 <= row < body_solid.shape[0] and body_solid[row].any():
                idx = np.nonzero(body_solid[row])[0]
                expected = ox + int(idx[0] if side == 'left' else idx[-1])
            else:
                expected = None
            x, g = strongest_edge(rgb[y], expected if expected is not None else x_fallback)
            samples.append([y, r2(x), expected, r2(g)])
            if x is not None:
                pts.append((x, y))
        bands = {}
        for label, a, b in (('flap_shoulder_y740_830', 740, 830), ('side_upper_y840_1080', 840, 1080),
                            ('side_lower_y1084_1400', 1084, 1400)):
            sel = [s for s in samples if a <= s[0] <= b]
            diffs = np.array([s[1] - s[2] for s in sel if s[1] is not None and s[2] is not None], float)
            occluded = side == 'left' and label == 'side_lower_y1084_1400'
            bands[label] = dict(rows=len(sel), detected=sum(s[1] is not None for s in sel),
                                median_ref_minus_asset_edge_px=r2(np.median(diffs)) if len(diffs) else None,
                                mad_px=r2(np.median(np.abs(diffs - np.median(diffs)))) if len(diffs) else None,
                                confidence='unusable: foreground foliage occludes this edge' if occluded else
                                'medium' if len(sel) and len(diffs) >= 0.7 * len(sel) else 'low')
        out[side] = dict(bands=bands, samples_y_x_assetEdgeX_gradient=samples)
        points[side] = pts
    samples, pts = [], []
    for x in range(200, 821, 4):
        if 400 <= x <= 556:      # seal occludes the bottom edge here
            continue
        col = x - ox
        idx = np.nonzero(body_solid[:, col])[0]
        expected = oy + int(idx[-1])
        y, g = strongest_edge(rgb[:, x], expected)
        samples.append([x, r2(y), expected, r2(g)])
        if y is not None:
            pts.append((x, y))
    diffs = np.array([s[1] - s[2] for s in samples if s[1] is not None], float)
    out['bottom'] = dict(columns=len(samples), detected=len(pts),
                         median_ref_minus_asset_edge_px=r2(np.median(diffs)) if len(diffs) else None,
                         mad_px=r2(np.median(np.abs(diffs - np.median(diffs)))) if len(diffs) else None,
                         confidence='low: contact shadow and table texture compete with the paper edge',
                         samples_x_y_assetEdgeY_gradient=samples)
    points['bottom'] = pts
    return out, points


# ---------------------------------------------------------------- drawing
def draw_points(img, pts, colour, off=(0, 0), scale=1):
    d = ImageDraw.Draw(img)
    for x, y in pts:
        if y is None:
            continue
        px, py = (x - off[0] + 0.5) * scale, (y - off[1] + 0.5) * scale
        r = max(1, scale // 3)
        d.ellipse([px - r, py - r, px + r, py + r], fill=colour)


def crop_zoom(rgb, box, scale):
    c = Image.fromarray(rgb[box[1]:box[3], box[0]:box[2]])
    return c.resize((c.width * scale, c.height * scale), Image.NEAREST)


def stack(images):
    out = Image.new('RGB', (max(i.width for i in images), sum(i.height for i in images) + 8 * (len(images) - 1)), (0, 255, 255))
    y = 0
    for i in images:
        out.paste(i, (0, y))
        y += i.height + 8
    return out


# ---------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--repo-root', required=True, type=Path)
    ap.add_argument('--output-dir', required=True, type=Path)
    args = ap.parse_args(argv)
    repo = args.repo_root.resolve()
    out_dir = args.output_dir.resolve()
    inputs = [repo / 'assets' / f'{n}.webp' for n in ASSETS] + [repo / 'reference' / f'{n}.webp' for n in REFS]
    missing = [str(p) for p in inputs if not p.is_file()]
    if missing:
        ap.error('missing input files: ' + ', '.join(missing))
    diag = out_dir / 'diagnostics'
    diag.mkdir(parents=True, exist_ok=True)

    versions = dict(python=platform.python_version(), pillow=PIL.__version__, numpy=np.__version__, scipy=scipy.__version__)
    arrays, assets = {}, {}
    for name in ASSETS:
        path = repo / 'assets' / f'{name}.webp'
        with Image.open(path) as im:
            fmt, mode = im.format, im.mode
            arrays[name] = np.asarray(im.convert('RGBA')).copy()
        assets[name] = measure_asset(name, arrays[name], fmt, mode, path, repo)
        rgba = arrays[name]
        bg = Image.new('RGBA', (rgba.shape[1], rgba.shape[0]), (0, 200, 200, 255))
        bg.alpha_composite(Image.fromarray(rgba))
        stack([bg.convert('RGB'), Image.fromarray(rgba[..., 3]).convert('RGB')]).save(diag / f'asset_{name}_rgb_and_alpha.png', optimize=True)
    # flap-front: affine used at flap angle 0; flap-back depends on the flap angle, so it has no single mapping
    assets['flap-front']['asset_to_scene_note'] = 'closed pose only: triangle (0,0),(772,0),(386,346) -> (80,812),(852,812),(465,1158)'
    assets['flap-back']['asset_to_scene_note'] = 'no static mapping: depends on the flap angle'
    assets['top-lip']['asset_to_scene_note'] = 'offset valid at flap angle 0 only (height scales with cos(theta))'

    comparison, d_rgb, d_a = compare_body_pocket(arrays['envelope-body-open'], arrays['front-pocket'])
    diff_img = np.zeros(d_a.shape + (3,), np.uint8)
    diff_img[..., 0] = np.where(d_rgb > 0, 255, 0)
    diff_img[..., 1] = np.where(d_a > 0, 255, 0)
    Image.fromarray(diff_img).save(diag / 'body_pocket_difference_red_rgb_green_alpha.png', optimize=True)

    refs, ref_meta = {}, {}
    for n in REFS:
        path = repo / 'reference' / f'{n}.webp'
        with Image.open(path) as im:
            ref_meta[n] = dict(source=str(path.relative_to(repo)), sha256=sha256(path), format=im.format, mode=im.mode, size=list(im.size))
            refs[n] = np.asarray(im.convert('RGB')).copy()
        if tuple(ref_meta[n]['size']) != SCENE:
            sys.exit(f'reference {n} is {ref_meta[n]["size"]}, expected {SCENE}')
    cards = {n: card_component(paper_mask(refs[n]), 835 if n == '04' else 780 if n == '05' else 540) for n in REFS}
    excluded = {n: ndi.binary_dilation(paper_mask(refs[n]) & (np.arange(SCENE[1])[:, None] < 1200), iterations=1) for n in REFS}

    # asset textures placed in scene space (only opaque pixels are meaningful)
    textures, tex_excl = {}, {}
    for name in ('envelope-body-open', 'front-pocket'):
        ox, oy = OFFSET[name]
        a = arrays[name]
        canvas = np.zeros((SCENE[1], SCENE[0], 3), np.uint8)
        excl = np.ones((SCENE[1], SCENE[0]), bool)
        canvas[oy:oy + a.shape[0], ox:ox + a.shape[1]] = a[..., :3][:SCENE[1] - oy]
        excl[oy:oy + a.shape[0], ox:ox + a.shape[1]] = a[..., 3][:SCENE[1] - oy] < 255
        textures[name], tex_excl[name] = canvas, excl

    # The body alpha also holds a baked contact shadow. The pocket alpha is the same paper silhouette without it,
    # so use the pocket wherever it exists and the body only above the pocket's first row.
    split = OFFSET['front-pocket'][1] - OFFSET['envelope-body-open'][1]
    paper_silhouette = arrays['envelope-body-open'][..., 3] >= TH['alpha_solid']
    paper_silhouette[split:] = False
    paper_silhouette[split:split + arrays['front-pocket'].shape[0]] = arrays['front-pocket'][..., 3] >= TH['alpha_solid']
    shadow = (arrays['envelope-body-open'][..., 3] >= TH['alpha_solid']) & ~paper_silhouette
    assets['envelope-body-open']['contact_shadow_alpha_ge128'] = dict(
        pixels=int(shadow.sum()), bbox=bbox(shadow), bbox_scene=to_scene(bbox(shadow), OFFSET['envelope-body-open']),
        note='inside the body silhouette and silhouette fits above; it is shadow, not envelope paper')
    assets['envelope-body-open']['paper_only_bbox_scene'] = to_scene(bbox(paper_silhouette), OFFSET['envelope-body-open'])

    # ---- registration
    lum = {n: luma(refs[n]) for n in REFS}
    hp = {n: bandpass(lum[n], excluded[n]) for n in REFS}
    registration = {'ref%s_relative_to_ref04' % n: {k: ncc_shift(hp['04'], hp[n], box, excluded[n]) for k, box in PATCHES.items()}
                    for n in REFS if n != '04'}
    pocket_hp = bandpass(luma(textures['front-pocket']), tex_excl['front-pocket'])
    inside = ['notch', 'lower_crease_left', 'lower_crease_right', 'lower_centre']
    for n in REFS:
        registration[f'ref{n}_relative_to_pocket_texture'] = {k: ncc_shift(pocket_hp, hp[n], PATCHES[k], excluded[n]) for k in inside}
    for v in registration.values():
        annotate_patches(v)
    summaries = {k: offset_summary(v) for k, v in registration.items()}

    def shift_for(n, patch):
        if n == '04':
            return (0.0, 0.0), 'ref04 is the seed frame'
        s = registration[f'ref{n}_relative_to_ref04'][patch]
        if s['confidence'] == 'ok':
            return (s['dx'], s['dy']), f'NCC patch {patch}'
        return (0.0, 0.0), f'no confident NCC for {patch}; unshifted seed'

    # ---- notch traces: textures and references use one algorithm
    seed = np.array(NOTCH_SEED, float)

    def notch_trace(rgb, excl, shift, prior=None):
        seed = np.array(prior or NOTCH_SEED, float)
        xs = np.arange(int(round(seed[0, 0] + shift[0])), int(round(seed[-1, 0] + shift[0])) + 1)
        centres = np.interp(xs, seed[:, 0] + shift[0], seed[:, 1] + shift[1])
        return dp_path(ridge_response(rgb, excl), xs, centres, NOTCH_BAND, TH['notch_seed_distance_penalty'])

    texture_notch, texture_paths = {}, {}
    for name in ('envelope-body-open', 'front-pocket'):
        path = notch_trace(textures[name], tex_excl[name], (0, 0))
        texture_paths[name] = path
        m = notch_metrics(path)
        ox, oy = OFFSET[name]
        m['coordinates'] = 'scene px'
        m['asset_local'] = {k: [r2(m[k][0] - ox), r2(m[k][1] - oy)] for k in ('left_shoulder_xy', 'right_shoulder_xy', 'bottom_xy') if k in m}
        a = arrays[name]
        win = a[1140 - oy:1200 - oy, 400 - ox:545 - ox, 3]
        m['alpha_in_notch_window_min_max'] = [int(win.min()), int(win.max())]
        texture_notch[name] = m
    pa = [y for _, y, _ in texture_paths['envelope-body-open']]
    pb = [y for _, y, _ in texture_paths['front-pocket']]
    deltas = [abs(u - v) for u, v in zip(pa, pb) if u is not None and v is not None]
    comparison['baked_notch_shared'] = dict(columns_compared=len(deltas), max_abs_trace_delta_px=r2(max(deltas)) if deltas else None,
                                            notch_window_rgb_identical=bool((d_rgb[1140 - 850:1200 - 850, 400 - 75:545 - 75] == 0).all()))

    creases_assets = {}
    for name in ('envelope-body-open', 'front-pocket'):
        resp = ridge_response(textures[name], tex_excl[name])
        creases_assets[name] = {}
        for cname, (p0, p1) in CREASE_SEEDS.items():
            res, pts = trace_crease(resp, p0, p1, (0, 0))
            creases_assets[name][cname] = res
    comparison['baked_crease_fits_scene'] = creases_assets

    # ---- references
    ref_out = {}
    for n in REFS:
        rgb = refs[n]
        if n == '07':
            shift, why = (0.0, 0.0), 'own eye-read prior NOTCH_SEED_07 (no shift)'
        else:
            shift, why = shift_for(n, 'notch')
        path = notch_trace(rgb, excluded[n], shift, NOTCH_SEED_07 if n == '07' else None)
        notch = notch_metrics(path)
        notch['seed_shift_xy'] = [r2(shift[0]), r2(shift[1])]
        notch['seed_shift_source'] = why
        resp = ridge_response(rgb, excluded[n])
        creases, crease_pts = {}, []
        for cname, (p0, p1) in CREASE_SEEDS.items():
            cshift, cwhy = shift_for(n, 'lower_crease_right' if cname.endswith('right') else 'lower_crease_left')
            res, pts = trace_crease(resp, p0, p1, cshift)
            res['seed_shift_source'] = cwhy
            if cname.startswith('side_flap') and n != '04':
                res['warning'] = 'the card may cover this crease; a fitted line here can be the card/pocket edge, not the crease'
            creases[cname] = res
            crease_pts += pts
        boundary, bottom_pts = card_boundary(cards[n])
        if n == '04':
            boundary['confidence'] = 'low'
            boundary['note'] = 'ref04 shows only a thin card hairline above the pocket lip'
        sil, sil_pts = outer_silhouette(rgb, paper_silhouette)
        ref_out[n] = dict(**ref_meta[n], notch=notch, creases=creases, card_envelope_boundary=boundary, outer_silhouette=sil)

        Image.fromarray((cards[n] * 255).astype(np.uint8)).crop((60, 540, 890, 1200)).save(diag / f'ref{n}_card_mask.png', optimize=True)
        over = Image.fromarray(rgb)
        draw_points(over, [(x, y) for x, y, _ in path], (0, 255, 255))
        draw_points(over, crease_pts[::3], (0, 255, 0))
        draw_points(over, bottom_pts[::3], (255, 0, 255))
        for pts in sil_pts.values():
            draw_points(over, pts, (255, 255, 0))
        over.crop((50, 720, 900, 1450)).save(diag / f'ref{n}_overlay.png', optimize=True)
        box = (380, 1125, 565, 1205)
        zoom = crop_zoom(rgb, box, 6)
        marked = zoom.copy()
        draw_points(marked, [(x, y) for x, y, _ in path], (0, 255, 255), box[:2], 6)
        draw_points(marked, [p for p in bottom_pts if box[0] <= p[0] < box[2]], (255, 0, 255), box[:2], 6)
        stack([zoom, marked]).save(diag / f'ref{n}_notch_crop_x6.png', optimize=True)
        for side, sbox in (('left', (60, 790, 180, 990)), ('right', (780, 790, 900, 990))):
            z = crop_zoom(rgb, sbox, 4)
            m = z.copy()
            draw_points(m, sil_pts[side], (255, 255, 0), sbox[:2], 4)
            draw_points(m, [p for p in bottom_pts if sbox[0] <= p[0] < sbox[2]], (255, 0, 255), sbox[:2], 4)
            pair = Image.new('RGB', (z.width * 2 + 8, z.height), (0, 255, 255))
            pair.paste(z, (0, 0))
            pair.paste(m, (z.width + 8, 0))
            pair.save(diag / f'ref{n}_wing_{side}_x4.png', optimize=True)

    box = (380, 1125, 565, 1205)
    zoom = crop_zoom(textures['front-pocket'], box, 6)
    marked = zoom.copy()
    draw_points(marked, [(x, y) for x, y, _ in texture_paths['front-pocket']], (0, 255, 255), box[:2], 6)
    stack([zoom, marked]).save(diag / 'pocket_texture_notch_crop_x6.png', optimize=True)
    for n in ('05', '06', '07'):
        ana = np.dstack([lum['04'], lum[n], lum[n]])
        crop_zoom(np.clip(ana * 1.6, 0, 255).astype(np.uint8), (330, 1100, 610, 1300), 3).save(
            diag / f'registration_red_ref04_cyan_ref{n}.png', optimize=True)

    common = dict(
        milestone='B2-CP1B2A', versions=versions,
        coordinate_system=dict(scene='941x1672 reference pixel grid, origin top-left, x right, y down; integer = pixel index',
                               asset='asset-local pixel index; scene = local + asset_to_scene_offset'),
        thresholds=dict(TH, ncc_search_px=SEARCH, notch_band_px=NOTCH_BAND, crease_band_px=CREASE_BAND),
        inputs={**{f'assets/{n}.webp': assets[n]['sha256'] for n in ASSETS},
                **{f'reference/{n}.webp': ref_meta[n]['sha256'] for n in REFS}},
    )
    envelope = dict(
        **common,
        method=dict(alpha='direct array statistics; silhouette and components use alpha>=128 (8-connectivity)',
                    body_vs_pocket='per-pixel absolute difference over the engine-overlapping rows',
                    texture_notch='dynamic-programming path on the bright-rim response of the red channel, seeded band',
                    creases='same response; robust line fit'),
        assets=assets, body_vs_pocket=comparison, texture_notch=texture_notch,
        boundaries_kept_separate=dict(texture_notch='texture_notch above (RGB feature)',
                                      alpha_silhouette='assets.*.silhouette (alpha); see alpha_in_notch_window_min_max',
                                      runtime_v_clip='NOT MEASURED: not an asset property; CP1B2B'),
        limitations=['Seeds are eye-read search priors; a trace touching its band edge is reported as not detected.',
                     'The bright rim is a lighting feature. Its centre may differ from the physical paper edge by 1-2 px.',
                     'The body silhouette and its side fits include the baked contact shadow; see paper_only_bbox_scene.',
                     'Colour statistics under alpha=0 reflect encoder output and are not visible.'])
    notch_json = dict(
        **common,
        method=dict(registration=f'masked normalised cross-correlation of band-passed luma, +-{SEARCH} px, parabolic subpixel',
                    notch='same ridge tracer as the asset textures, seed shifted by the NCC offset of the notch patch',
                    card_boundary='largest central cream-paper colour component; lowest pixel per column',
                    outer_silhouette='strongest RGB step within +-window of the paper silhouette (pocket alpha; body alpha above the pocket)',
                    overlay_colours=dict(cyan='notch trace', green='crease traces', magenta='card lower boundary',
                                         yellow='outer silhouette')),
        registration=registration, registration_summary=summaries, references=ref_out,
        limitations=['Card and dark pocket are never classed as background; no envelope/background segmentation is attempted.',
                     'Below the card, envelope geometry hidden by the card cannot be measured and is not extrapolated.',
                     'Card boundary and notch rim are two different features; compare them, do not merge them.',
                     'A low NCC score or an offset at the search limit is flagged low and is excluded from summaries.',
                     'A patch holding one straight crease can slide along it; do not read a single patch as a 2-D offset.',
                     'Outer silhouette picks the strongest step, which can be a shadow or background edge: check the overlays.'])
    dump(envelope, out_dir / 'envelope_pixel_measurements.json')
    dump(notch_json, out_dir / 'notch_reference_measurements.json')
    print('wrote', out_dir)
    for name, m in texture_notch.items():
        print(name, {k: m.get(k) for k in ('left_shoulder_xy', 'bottom_xy', 'right_shoulder_xy', 'confidence')})
    for n, r in ref_out.items():
        print('ref' + n, {k: r['notch'].get(k) for k in ('left_shoulder_xy', 'bottom_xy', 'right_shoulder_xy', 'confidence')})
    for k, v in summaries.items():
        print(k, v)


if __name__ == '__main__':
    main()
