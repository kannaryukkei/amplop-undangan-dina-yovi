"""Task 1K / C3 acceptance gates (reference-based). Called from qa/b1_checks.py::main() through run(ctx).

Replaces two obsolete gates:
  * card-exposure-centerline-matches-05 now compares Ref05 with the engine at t=2.72 (the engine at t=2.40 is the Ref04 state: a
    hairline only, see the Ref04 gates below). Tolerance (6 px) is unchanged. t=2.72 is the nearest already-rendered frame inside the
    documented Ref05 window 2.60-2.72 (TASK1K_HANDOVER section 11 item 5); the mapping itself still needs the owner's confirmation.
  * ref05-ref06-ref07-pixel-identical-to-approved-baseline (superseded by the intentional C2 open-flap correction) is replaced by
    reference-based flap-contour gates for Ref04/05/06/07 plus 'unrelated regions unchanged' gates against the same approved baseline.
Added: Ref04 hairline gates and a monotonic-reveal gate.

The flap detector below is a copy of probes/task1k_contour.py (commit 1ec6a2c), visually validated in TASK1K_HANDOVER sections 14 and 16.
For Ref06/Ref07 and the engine at t=6.38/7.15 the seed lies outside the mask, so the detector uses its axis-column fallback component;
the selection mode is recorded in every result. Only reference-supported row spans are gated (Ref07: card hides the lower flap).

v2 (run 48907867648 review): hairline band = longest contiguous bright run per column (an isolated 1-px grey-rim row above the hairline split the
first-run measurement at x=240); unrelated-region zones are now rectangles measured from the C2/C1 change bboxes.
v3 (TASK1K_HANDOVER section 19): per-row flap edges are refined by a mask-independent luma step (the reference colour mask leaked into dark
foliage); t2.40 unrelated-region zone replaced by a measured main zone + two named, capped, sub-visible residuals; positive controls added."""
import base64, io
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

W, H = 941, 1672
X0, X1, Y_MIN, Y_MAX = 40, 900, 400, 796
SEED = (465, 700)
MIN_W = 6
LUMA_MAX = 75
ROW_STEP = 6

# Initial acceptance tolerances for the NEW contour gates (no earlier gate existed). They are recorded with every measurement;
# tighten when measured values justify it, never loosen without new reference evidence.
CREST_TOL = 6          # px, first row with width >= 6 / >= 40
EDGE_MAX_TOL = 8       # px, max |engine - reference| of left/right edge over the gated rows
EDGE_MEAN_TOL = 4.0    # px, mean |.|
HAIR_TOL = 3           # px, Ref04 hairline top/bottom per column
REVEAL_TOP_TOL = 1     # px of non-monotonic jitter allowed in exposed-card top
REVEAL_COUNT_TOL = 2   # px of non-monotonic jitter allowed in exposed-card pixel count
V_SPREAD_TOL = 12      # px, spread of exposed top across x=300/465/640 (the old V reveal was ~40 px)


def flap_mask(img):
    r, g, b = (img[..., i].astype(np.int16) for i in range(3))
    return (r > 28) & (r < 150) & (g < 95) & (r > g * 1.35) & (r > b * 1.15) & ((r * 3 + g * 6 + b) // 10 < LUMA_MAX)


def component(img):
    sub = img[Y_MIN:Y_MAX + 9, X0:X1]
    m = flap_mask(sub)
    m = ndi.binary_closing(m, np.ones((5, 5), bool))
    mo = ndi.binary_opening(m, np.ones((7, 7), bool))
    lab, n = ndi.label(mo)
    sy, sx = SEED[1] - Y_MIN, SEED[0] - X0
    l = int(lab[sy, sx])
    mode = 'seed'
    if l == 0:
        ids = lab[:, sx][lab[:, sx] > 0]
        if not len(ids):
            return None, {'selection_mode': 'none', 'components': int(n)}
        l = int(np.bincount(ids).argmax()); mode = 'axis-column-fallback'
    comp = ndi.binary_fill_holes(ndi.binary_dilation(lab == l, np.ones((3, 3), bool), iterations=4) & m)
    return comp, {'selection_mode': mode, 'components': int(n), 'area': int(comp.sum())}


def extents(comp, y):
    row = comp[y - Y_MIN].astype(np.int8)
    d = np.diff(np.r_[0, row, 0]); s = np.flatnonzero(d == 1); e = np.flatnonzero(d == -1)
    if not len(s): return None
    cx = SEED[0] - X0
    dist = [max(s[i] - cx, cx - (e[i] - 1), 0) for i in range(len(s))]
    k = int(np.argmin(dist))
    return (int(s[k] + X0), int(e[k] - 1 + X0)) if dist[k] <= 25 and e[k] - s[k] >= MIN_W else None


EDGE_WIN = 34          # px, search window for the luma step around the mask edge
EDGE_MIN_W = 70        # px, rows narrower than this keep the mask edge (the two windows would overlap)


def _luma(img):
    return img[..., :3].astype(np.float32) @ np.array([.299, .587, .114], np.float32)


def refine_edge(lum_row, l, r):
    """Mask-independent edge position. The colour mask in `component` accepts dark, reddish blurred background pixels
    (dark foliage right of the flap in Ref06/Ref07) and the rim-lit pixels, so its per-row extents can leak outward by
    5-15 px in the REFERENCES while the engine flap (sharp, no rim light) does not. The true boundary is the steepest
    dark(flap)->light(rim/background) luma step next to the mask edge; it is applied identically to reference and engine."""
    row = np.convolve(lum_row, np.ones(3, np.float32) / 3, 'same')
    xs = np.arange(max(1, r - EDGE_WIN), min(len(row) - 2, r + 2))
    r2 = int(xs[np.argmax(row[xs + 1] - row[xs])])
    xs = np.arange(max(1, l - 2), min(len(row) - 2, l + EDGE_WIN))
    l2 = int(xs[np.argmax(row[xs] - row[xs + 1])]) + 1
    return l2, r2


def flap_contour(img):
    comp, info = component(img)
    out = {'info': info, 'crest': None, 'apex40': None, 'rows': {}, 'rows_mask': {}}
    if comp is None: return out
    lum = _luma(img)
    for y in range(Y_MIN, Y_MAX + 1):
        e = extents(comp, y)
        if e: out['crest'] = [y, e[1] - e[0] + 1]; break
    for y in range(Y_MIN, Y_MAX + 1):
        e = extents(comp, y)
        if e and e[1] - e[0] + 1 >= 40: out['apex40'] = [y, e[1] - e[0] + 1]; break
    for y in range(430, Y_MAX + 1, ROW_STEP):
        e = extents(comp, y)
        if e:
            out['rows_mask'][y] = e
            out['rows'][y] = refine_edge(lum[y], e[0], e[1]) if e[1] - e[0] >= EDGE_MIN_W else e
    return out


def contour_stats(ref, eng, y_lo, y_hi):
    ys = [y for y in sorted(ref['rows']) if y_lo <= y <= y_hi and y in eng['rows']]
    dl = [eng['rows'][y][0] - ref['rows'][y][0] for y in ys]
    dr = [eng['rows'][y][1] - ref['rows'][y][1] for y in ys]
    allabs = [abs(v) for v in dl + dr]
    ml = [eng['rows_mask'][y][0] - ref['rows_mask'][y][0] for y in ys]
    mr = [eng['rows_mask'][y][1] - ref['rows_mask'][y][1] for y in ys]
    return dict(ys=ys, dl=dl, dr=dr, allabs=allabs, mask_dl=ml, mask_dr=mr)


def contour_ok(st, crest_err, apex_err, min_rows):
    a = st['allabs']
    return bool(a) and (len(st['ys']) >= min_rows and abs(crest_err) <= CREST_TOL and abs(apex_err) <= CREST_TOL
                        and max(a) <= EDGE_MAX_TOL and float(np.mean(a)) <= EDGE_MEAN_TOL)


def contour_gate(rec, name, ref_img, eng_img, y_lo, y_hi, min_rows, ref_label, eng_label):
    ref = flap_contour(ref_img); eng = flap_contour(eng_img)
    if not (ref['crest'] and eng['crest'] and ref['apex40'] and eng['apex40']):
        rec(name, False, reason='contour not found', ref_info=ref['info'], engine_info=eng['info'],
            ref_crest=ref['crest'], engine_crest=eng['crest']); return
    st = contour_stats(ref, eng, y_lo, y_hi); dl, dr, allabs = st['dl'], st['dr'], st['allabs']
    crest_err = eng['crest'][0] - ref['crest'][0]; apex_err = eng['apex40'][0] - ref['apex40'][0]
    ok = contour_ok(st, crest_err, apex_err, min_rows)
    mask_abs = [abs(v) for v in st['mask_dl'] + st['mask_dr']]
    rec(name, bool(ok), reference=ref_label, engine=eng_label, rows_compared=len(st['ys']), min_rows=min_rows, row_span=[y_lo, y_hi],
        crest_row={'ref': ref['crest'], 'engine': eng['crest'], 'error_px': crest_err},
        apex40_row={'ref': ref['apex40'], 'engine': eng['apex40'], 'error_px': apex_err},
        left_edge_error_px=dl, right_edge_error_px=dr,
        max_abs_edge_error_px=max(allabs, default=None), mean_abs_edge_error_px=round(float(np.mean(allabs)), 2) if allabs else None,
        mean_signed_left_px=round(float(np.mean(dl)), 2) if dl else None, mean_signed_right_px=round(float(np.mean(dr)), 2) if dr else None,
        edge_method='luma-step refinement of the mask edge (refine_edge); identical for reference and engine',
        unrefined_mask_edge_error_px={'left': st['mask_dl'], 'right': st['mask_dr'], 'max_abs': max(mask_abs, default=None)},
        tolerances={'crest_px': CREST_TOL, 'edge_max_px': EDGE_MAX_TOL, 'edge_mean_px': EDGE_MEAN_TOL},
        selection_mode={'ref': ref['info']['selection_mode'], 'engine': eng['info']['selection_mode']})


def contour_positive_control(rec, name, ref_img, eng_img, y_lo, y_hi, min_rows, shift_px=14):
    """The refined gate must still reject a REAL edge error: shift the right half of the engine flap by `shift_px` to the right."""
    ref = flap_contour(ref_img)
    ctrl = eng_img.copy(); x0 = SEED[0]
    ctrl[Y_MIN - 20:Y_MAX + 9, x0 + shift_px:] = eng_img[Y_MIN - 20:Y_MAX + 9, x0:-shift_px]
    eng = flap_contour(ctrl)
    st = contour_stats(ref, eng, y_lo, y_hi)
    crest_err = eng['crest'][0] - ref['crest'][0] if eng['crest'] and ref['crest'] else 0
    apex_err = eng['apex40'][0] - ref['apex40'][0] if eng['apex40'] and ref['apex40'] else 0
    would_pass = contour_ok(st, crest_err, apex_err, min_rows)
    rec(name, not would_pass, shift_px=shift_px, control_gate_result='PASS' if would_pass else 'FAIL (expected)',
        max_abs_edge_error_px=max(st['allabs'], default=None), mean_abs_edge_error_px=round(float(np.mean(st['allabs'])), 2) if st['allabs'] else None,
        right_edge_error_px=st['dr'], note='positive control: the contour gate must FAIL when the engine right edge is displaced')


def luma(a):
    return a[..., :3].astype(np.float32) @ np.array([.299, .587, .114], np.float32)


def hairline(img, xs, y0=840, y1=872, thr=120):
    """Per column: the LONGEST contiguous run of luma>=thr in rows y0..y1-1 (ties: topmost). Returns (top, bottom)."""
    L = luma(img); out = {}
    for x in xs:
        ys = np.flatnonzero(L[y0:y1, x] >= thr)
        if not len(ys): continue
        runs = []; s = 0
        for i in range(1, len(ys) + 1):
            if i == len(ys) or ys[i] - ys[i - 1] != 1:
                runs.append((int(ys[s]), int(ys[i - 1]))); s = i
        top, bot = max(runs, key=lambda r: (r[1] - r[0], -r[0]))
        out[x] = (y0 + top, y0 + bot)
    return out


def hairline_gates(rec, ccb, ref04, eng):
    xs = tuple(range(160, 781, 20)); cols7 = (140, 200, 300, 465, 600, 700, 790)
    rh = hairline(ref04, xs); eh = hairline(eng, xs)
    common = [x for x in xs if x in rh and x in eh]
    dt = {x: eh[x][0] - rh[x][0] for x in common}; db = {x: eh[x][1] - rh[x][1] for x in common}
    thick_excess = {x: (eh[x][1] - eh[x][0]) - (rh[x][1] - rh[x][0]) for x in common}
    cover_ref = len(rh) / len(xs); cover_eng = len(eh) / len(xs)
    ok = bool(common) and (len(common) >= int(0.9 * len(xs)) and cover_ref >= .9 and cover_eng >= .9
                           and max(abs(v) for v in dt.values()) <= HAIR_TOL and max(abs(v) for v in db.values()) <= HAIR_TOL
                           and max(thick_excess.values()) <= HAIR_TOL)
    rec('ref04-hairline-matches-engine-t2.40', bool(ok), columns=len(xs), common_columns=len(common),
        reference_coverage=round(cover_ref, 3), engine_coverage=round(cover_eng, 3),
        top_delta_px=dt, bottom_delta_px=db, thickness_excess_px=thick_excess,
        reference_rows={str(x): rh[x] for x in common}, engine_rows={str(x): eh[x] for x in common},
        tolerance_px=HAIR_TOL, luma_threshold=120,
        note='longest contiguous run with luma>=120 in rows 840-871; Ref04 x=465 rows 851-855 luma 129/199/168/171/82. '
             'Known residual: grey rim in the card asset adds up to 3 rows above the hairline at some columns (TASK1K_HANDOVER 13).')
    # The measurement that made Ref04 unmeasurable by the old gate: no exposed card band longer than the 10 px rule in any of 7 columns.
    ref_cols = {x: ccb(ref04, 760, 1001, x=x) for x in cols7}; eng_cols = {x: ccb(eng, 760, 1001, x=x) for x in cols7}
    rec('ref04-no-card-body-exposed-at-t2.40', all(v is None for v in ref_cols.values()) and all(v is None for v in eng_cols.values()),
        reference=ref_cols, engine=eng_cols, rule='card_column_bounds (rows 760-1001) returns None, as in Ref04, at 7 columns')


def monotonic_reveal_gate(ctx):
    rec = ctx['rec']; ccb = ctx['card_column_bounds']; PAGE_JS = ctx['PAGE_JS']
    times = [round(2.40 + 0.05 * i, 2) for i in range(13)]; cols = (300, 465, 640)
    series = {x: [] for x in cols}; spread = []
    srv, base = ctx['serve']()
    with ctx['sync_playwright']() as pw:
        b = ctx['launch'](pw); p = b.new_page(viewport={'width': W, 'height': H}, device_scale_factor=1)
        p.goto(base + '/index.html'); p.wait_for_function("!!window.DZEnvelopeEngine", timeout=20000)
        for t in times:
            url = p.evaluate(PAGE_JS, t)
            img = np.asarray(Image.open(io.BytesIO(base64.b64decode(url.split(',')[1]))).convert('RGB'))
            tops = []
            for x in cols:
                r = ccb(img, 760, 1001, x=x); series[x].append(r)
                if r: tops.append(r[0])
            spread.append(max(tops) - min(tops) if len(tops) == len(cols) else None)
        b.close()
    srv.shutdown()
    problems = []
    for x in cols:
        s = series[x]; prev_top = None; prev_cnt = 0
        for t, r in zip(times, s):
            cnt = r[2] if r else 0
            if prev_top is not None and not r: problems.append(f'x={x} t={t}: card exposure disappeared')
            if r:
                if prev_top is not None and r[0] > prev_top + REVEAL_TOP_TOL: problems.append(f'x={x} t={t}: top y {r[0]} below previous {prev_top}')
                prev_top = r[0] if prev_top is None else min(prev_top, r[0])
            if cnt < prev_cnt - REVEAL_COUNT_TOL: problems.append(f'x={x} t={t}: exposed count {cnt} < previous {prev_cnt}')
            prev_cnt = max(prev_cnt, cnt)
        if s[0] is not None: problems.append(f'x={x}: card band exposed at t=2.40 (expected hairline only)')
        if s[-1] is None: problems.append(f'x={x}: no card exposed at t=3.00')
    v_bad = [(t, s_) for t, s_ in zip(times, spread) if s_ is not None and s_ > V_SPREAD_TOL]
    if v_bad: problems.append(f'V-shaped reveal: top spread over x=300/465/640 exceeds {V_SPREAD_TOL}: {v_bad}')
    rec('card-reveal-monotonic-2.40-3.00', not problems, times=times, columns=list(cols),
        bounds_by_column={str(x): series[x] for x in cols}, top_spread_px=spread, problems=problems,
        tolerances={'top_px': REVEAL_TOP_TOL, 'count_px': REVEAL_COUNT_TOL, 'v_spread_px': V_SPREAD_TOL})


# Zones are measured, not guessed (local bisect + layer-stub attribution, TASK1K_HANDOVER section 19).
# main = rectangle holding the INTENTIONAL change (flap C2 and/or card+pocket C1). Anything outside it must be pixel-identical to the approved
# baseline, except the named residual rectangles, which are capped in per-pixel level and in pixel count.
ZONE_MAIN = {'t6.38': (440, 820, 60, 880), 't7.15': (440, 820, 60, 880), 't7.20': (440, 820, 60, 880),
             't2.40': (440, 895, 60, 880)}   # measured change bbox at t2.40 inside this zone: x67-873, y442-889
RESIDUALS = {
    't6.38': [
        # Ref06 artwork registration correction: the RGB artwork shifts inside an unchanged alpha silhouette.
        # Measured against the approved baseline: 93,805 changed pixels in x=120..799, y=820..1019; cap at 96,000.
        {'name': 'owner-directed-ref06-card-artwork-registration', 'rect': (820, 1020, 120, 800), 'max_level': 255, 'max_px': 96000},
        # Owner-directed progressive V-neck: remaining edge changes outside the artwork rectangle are separately capped.
        {'name': 'owner-directed-mid-extraction-pocket-v', 'rect': (850, 1020, 80, 861), 'max_level': 255, 'max_px': 26000}],
    't2.40': [
        # C1 pocket-line change alters anti-aliasing of the pocket's right silhouette; 75 px measured, max 6/255; layer = _drawPocket
        {'name': 'pocket-right-edge-antialias', 'rect': (905, 985, 850, 866), 'max_level': 6, 'max_px': 100},
        # C1 lowered the card (offset 237->284); card+shadow now reach ENV_BOTTOM-1 (=1416), the last clipped row, and show through the
        # ~99.6 % opaque pocket edge; 20 px measured, max 1/255; layer = _drawCard
        {'name': 'card-under-envelope-clip-last-row', 'rect': (1414, 1418, 525, 575), 'max_level': 1, 'max_px': 30}]
}


def zone_eval(cur, base, key):
    y0, y1, x0, x1 = ZONE_MAIN[key]
    diff = np.abs(cur.astype(np.int16) - base.astype(np.int16)).max(axis=2)
    changed = diff > 0
    zone = np.zeros_like(changed); zone[y0:y1, x0:x1] = True
    leftover = changed & ~zone
    res_info = []
    for r in RESIDUALS.get(key, []):
        ry0, ry1, rx0, rx1 = r['rect']
        box = np.zeros_like(changed); box[ry0:ry1, rx0:rx1] = True
        inbox = leftover & box
        too_big = inbox & (diff > r['max_level'])
        n = int(inbox.sum())
        res_info.append({'name': r['name'], 'rect_xyxy': [rx0, ry0, rx1, ry1], 'changed_px': n, 'max_px': r['max_px'],
                         'max_level_seen': int(diff[inbox].max()) if n else 0, 'max_level_allowed': r['max_level'],
                         'px_over_level': int(too_big.sum()), 'ok': bool(n <= r['max_px'] and not too_big.any())})
        leftover = leftover & ~box
    ys, xs = np.where(changed)
    oys, oxs = np.where(leftover)
    ok = int(leftover.sum()) == 0 and all(i['ok'] for i in res_info)
    return dict(ok=bool(ok), allowed_zone_xyxy=[x0, y0, x1, y1], changed_px_total=int(changed.sum()),
                changed_px_in_zone=int((changed & zone).sum()), changed_px_unexplained_outside=int(leftover.sum()),
                changed_bbox_xyxy=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1] if len(xs) else None,
                unexplained_bbox_xyxy=[int(oxs.min()), int(oys.min()), int(oxs.max()) + 1, int(oys.max()) + 1] if len(oxs) else None,
                residuals=res_info)


def unrelated_region_gates(rec, fr, baseline_dir):
    """Approved baseline (run 48828300009-1) vs the current engine. Outside the measured intentional zone everything must stay
    pixel-identical, apart from the two named sub-visible residuals at t=2.40 (see ZONE_MAIN / RESIDUALS)."""
    frames = {}; ok = True; base2_40 = None
    for key in ZONE_MAIN:
        path = Path(baseline_dir) / f'engine_{key}.png'
        if not path.exists():
            frames[key] = {'ok': False, 'reason': 'approved baseline frame missing'}; ok = False; continue
        base = np.asarray(Image.open(path).convert('RGB'))
        if key == 't2.40': base2_40 = base
        info = zone_eval(fr[key], base, key)
        if key != 't2.40':   # the intentional C2 flap change must actually be present
            info['ok'] = bool(info['ok'] and info['changed_px_in_zone'] >= 1000)
        frames[key] = info; ok = ok and info['ok']
    rec('unrelated-regions-unchanged-vs-approved-baseline', ok, baseline_run='48828300009-1', frames=frames,
        note='outside the measured intentional zone every pixel must equal the approved baseline; only two named, capped, sub-visible residuals are tolerated at t2.40')
    if base2_40 is not None:   # positive controls: the tightened gate must catch stray changes the old broad zone (y380-1418, all x) hid
        stray = fr['t2.40'].copy(); stray[1100, 300] = np.clip(stray[1100, 300].astype(np.int16) + 4, 0, 255).astype(np.uint8)
        loud = fr['t2.40'].copy(); loud[1416, 540] = np.clip(loud[1416, 540].astype(np.int16) + 20, 0, 255).astype(np.uint8)
        c1 = zone_eval(stray, base2_40, 't2.40'); c2 = zone_eval(loud, base2_40, 't2.40')
        rec('unrelated-regions-gate-positive-control', (not c1['ok']) and (not c2['ok']),
            stray_pixel_y1100_x300_plus4_detected=not c1['ok'], stray_unexplained_px=c1['changed_px_unexplained_outside'],
            residual_rect_pixel_plus20_detected=not c2['ok'],
            note='both perturbed frames must FAIL the gate; the old zone y380-1418 x0-941 would have accepted both')


def run(ctx):
    rec = ctx['rec']; fr = ctx['fr']; K = ctx['K']; ccb = ctx['card_column_bounds']
    hairline_gates(rec, ccb, K['04'], fr['t2.40'])
    # Flap contours: reliable rows 478-650; Ref07 only 478-556 (invitation card hides the lower flap).
    contour_gate(rec, 'flap-contour-matches-ref04', K['04'], fr['t2.40'], 478, 650, 28, 'ref04', 'engine t=2.40')
    contour_gate(rec, 'flap-contour-matches-ref05', K['05'], fr['t2.72'], 478, 650, 28, 'ref05', 'engine t=2.72')
    contour_gate(rec, 'flap-contour-matches-ref06', K['06'], fr['t6.38'], 478, 650, 28, 'ref06', 'engine t=6.38')
    contour_gate(rec, 'flap-contour-matches-ref07-visible-rows', K['07'], fr['t7.15'], 478, 556, 12, 'ref07', 'engine t=7.15')
    contour_positive_control(rec, 'flap-contour-gate-positive-control-ref07', K['07'], fr['t7.15'], 478, 556, 12)
    monotonic_reveal_gate(ctx)
    unrelated_region_gates(rec, fr, ctx['baseline_dir'])
