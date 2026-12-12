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
foliage); t2.40 unrelated-region zone replaced by a measured main zone + two named, capped, sub-visible residuals; positive controls added.

v4 (B1-C7, owner Option A, engine _drawPocket patch): the paper silhouette recedes from the flap edge to the Ref07 V contour over t=1.92..2.04 and the V is held
until Ref07 at t=7.15. Four gates below are RETARGETED (names kept so CI history stays continuous; each record carries `c7_retarget`): ref04-hairline-matches-engine-t2.40,
ref04-no-card-body-exposed-at-t2.40, card-reveal-monotonic-2.40-3.00, unrelated-regions-unchanged-vs-approved-baseline. Added: c7_gates() (reveal onset, V held 2.04..7.15,
owner silhouette t=2.166/2.40, seal guard) with positive controls. No tolerance was loosened; the superseded expectations are replaced, not relaxed."""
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


def hairline_top_ok(rh, eh, xs, cover_ref, cover_eng, dt, body_row=870):
    """Paper top edge equals the Ref04 hairline top (HAIR_TOL) and the engine band continues to the bottom of the probe window (paper body exposed)."""
    common = [x for x in xs if x in rh and x in eh]
    return bool(common) and (len(common) >= int(0.9 * len(xs)) and cover_ref >= .9 and cover_eng >= .9
                             and max(abs(v) for v in dt.values()) <= HAIR_TOL
                             and all(eh[x][1] >= body_row for x in common))


def hairline_gates(rec, ccb, ref04, eng, ctx_frames=None):
    xs = tuple(range(160, 781, 20)); cols7 = (140, 200, 300, 465, 600, 700, 790)
    rh = hairline(ref04, xs); eh = hairline(eng, xs)
    common = [x for x in xs if x in rh and x in eh]
    dt = {x: eh[x][0] - rh[x][0] for x in common}; db = {x: eh[x][1] - rh[x][1] for x in common}
    thick_excess = {x: (eh[x][1] - eh[x][0]) - (rh[x][1] - rh[x][0]) for x in common}
    cover_ref = len(rh) / len(xs); cover_eng = len(eh) / len(xs)
    # C7 retarget (owner Option A): Ref04 is still the card-top registration reference (paper top edge within HAIR_TOL of the Ref04 hairline top in >=90 % of
    # columns), but the engine at t=2.40 now shows the paper BODY (V silhouette), so the old bottom/thickness-equals-hairline conditions are superseded by
    # 'paper body present below the hairline band' here and by the V-contour gates in c7_gates(). The tolerance (HAIR_TOL=3) is unchanged.
    ok = hairline_top_ok(rh, eh, xs, cover_ref, cover_eng, dt)
    rec('ref04-hairline-matches-engine-t2.40', bool(ok), columns=len(xs), common_columns=len(common),
        c7_retarget='top edge vs Ref04 hairline top (tol 3) + paper body present to row 871; hairline bottom/thickness equality superseded by Option A',
        reference_coverage=round(cover_ref, 3), engine_coverage=round(cover_eng, 3),
        top_delta_px=dt, bottom_delta_px=db, thickness_excess_px=thick_excess,
        reference_rows={str(x): rh[x] for x in common}, engine_rows={str(x): eh[x] for x in common},
        tolerance_px=HAIR_TOL, luma_threshold=120,
        note='longest contiguous run with luma>=120 in rows 840-871; Ref04 x=465 rows 851-855 luma 129/199/168/171/82. '
             'Known residual: grey rim in the card asset adds up to 3 rows above the hairline at some columns (TASK1K_HANDOVER 13).')
    # The measurement that made Ref04 unmeasurable by the old gate: no exposed card band longer than the 10 px rule in any of 7 columns.
    ref_cols = {x: ccb(ref04, 760, 1001, x=x) for x in cols7}; eng_cols = {x: ccb(eng, 760, 1001, x=x) for x in cols7}
    # C7 retarget: Ref04 itself is still a hairline (precondition kept: card_column_bounds is None in all 7 reference columns), but the engine at t=2.40 must now
    # show the paper body at every one of the 7 columns (exposed run >= 30 px; measured 36..~160 px). The old requirement that the ENGINE also be None is superseded.
    ENG_MIN_EXPOSED = 30
    eng_ok = all(v is not None and v[2] >= ENG_MIN_EXPOSED for v in eng_cols.values())
    rec('ref04-no-card-body-exposed-at-t2.40', all(v is None for v in ref_cols.values()) and eng_ok,
        reference=ref_cols, engine=eng_cols, rule='reference: card_column_bounds (rows 760-1001) None at 7 columns (Ref04 hairline fact kept); engine: paper body exposed (>= 30 px) at all 7 columns',
        c7_retarget='engine expectation flipped from None (hairline only) to exposed V paper per owner Option A', engine_min_exposed_px=ENG_MIN_EXPOSED)
    # Positive controls: the retargeted gates must still FAIL on a frame without paper (t=1.90) and on a paper top displaced by 10 px.
    closed = ctx_frames['t1.90'] if ctx_frames is not None else None
    if closed is not None:
        ch = hairline(closed, xs); cc = {x: ccb(closed, 760, 1001, x=x) for x in cols7}
        c_dt = {x: ch[x][0] - rh[x][0] for x in xs if x in ch and x in rh}
        closed_hair_ok = hairline_top_ok(rh, ch, xs, len(rh) / len(xs), len(ch) / len(xs), c_dt) if c_dt else False
        closed_body_ok = all(v is not None and v[2] >= ENG_MIN_EXPOSED for v in cc.values())
        shifted = np.roll(eng, 10, axis=0); sh = hairline(shifted, xs)
        s_dt = {x: sh[x][0] - rh[x][0] for x in xs if x in sh and x in rh}
        shifted_ok = hairline_top_ok(rh, sh, xs, len(rh) / len(xs), len(sh) / len(xs), s_dt) if s_dt else False
        rec('ref04-retargeted-gates-positive-control', (not closed_hair_ok) and (not closed_body_ok) and (not shifted_ok),
            closed_frame_t1_90_hairline_gate_passes=closed_hair_ok, closed_frame_t1_90_body_gate_passes=closed_body_ok,
            engine_shifted_10px_hairline_gate_passes=shifted_ok, note='all three evaluations must FAIL (gate still discriminates)')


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
        if s[0] is None: problems.append(f'x={x}: no paper exposed at t=2.40 (C7 Option A: the V paper is already revealed at 2.40)')
        if s[-1] is None: problems.append(f'x={x}: no card exposed at t=3.00')
    v_bad = [(t, s_) for t, s_ in zip(times, spread) if s_ is not None and s_ > V_SPREAD_TOL]
    if v_bad: problems.append(f'V-shaped reveal: top spread over x=300/465/640 exceeds {V_SPREAD_TOL}: {v_bad}')
    rec('card-reveal-monotonic-2.40-3.00', not problems, times=times, columns=list(cols),
        c7_retarget='monotonic paper rise kept; obsolete delayed-reveal expectation (no card at 2.40) replaced by exposed-at-2.40; contour stability 2.04..7.15 is gated by c7-v-contour-held',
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


# B1-C7 (owner Option A) approved changed region: the V paper. It is the area between the card-top line (y=840, above the 844..853 paper top) and the Ref07 V contour
# (engine `target`, 29 points) pushed down by V_POLY_MARGIN px for anti-aliasing, spanning x=80..852. Only t2.40 and t6.38 may change inside it (t7.15/t7.20 stay
# byte-identical to the approved baseline because the V equals Ref07 there). Everything outside ZONE_MAIN + this polygon + the capped residuals must stay identical.
C7_V = [(80, 850), (120, 877), (140, 888), (160, 906), (180, 923), (200, 940), (220, 957), (240, 974), (260, 991), (280, 1008), (300, 1025), (320, 1042),
        (340, 1059), (360, 1076), (380, 1094), (400, 1111), (420, 1129), (440, 1146), (460, 1157), (480, 1156), (500, 1155), (540, 1123), (580, 1086),
        (620, 1049), (660, 1012), (700, 975), (740, 939), (780, 902), (852, 850)]
V_POLY_MARGIN = 4
V_POLY_TOP = 840
ZONE_POLY_KEYS = ('t2.40', 't6.38')
C7_MIN_POLY_CHANGED = {'t2.40': 60000, 't6.38': 50000}   # floors on the approved V-paper change (measured 128245 / 124324; ~45 %), so a no-op engine cannot pass


def v_paper_polygon():
    return [(80, V_POLY_TOP), (852, V_POLY_TOP)] + [(x, y + V_POLY_MARGIN) for x, y in reversed(C7_V)]


def v_paper_mask(shape):
    from PIL import ImageDraw
    m = Image.new('L', (shape[1], shape[0]), 0); ImageDraw.Draw(m).polygon(v_paper_polygon(), fill=255)
    return np.asarray(m) > 0


def zone_eval(cur, base, key):
    y0, y1, x0, x1 = ZONE_MAIN[key]
    diff = np.abs(cur.astype(np.int16) - base.astype(np.int16)).max(axis=2)
    changed = diff > 0
    zone = np.zeros_like(changed); zone[y0:y1, x0:x1] = True
    poly = v_paper_mask(changed.shape) if key in ZONE_POLY_KEYS else np.zeros_like(changed)
    leftover = changed & ~zone & ~poly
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
                changed_px_in_zone=int((changed & zone).sum()), changed_px_in_v_paper_polygon=int((changed & poly).sum()),
                v_paper_polygon_applies=bool(key in ZONE_POLY_KEYS), changed_px_unexplained_outside=int(leftover.sum()),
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
        if key in ZONE_POLY_KEYS:   # C7: the approved V-paper change must actually be present (a no-op engine must not pass)
            info['ok'] = bool(info['ok'] and info['changed_px_in_v_paper_polygon'] >= C7_MIN_POLY_CHANGED[key])
        frames[key] = info; ok = ok and info['ok']
    rec('unrelated-regions-unchanged-vs-approved-baseline', ok, baseline_run='48828300009-1', frames=frames,
        c7_retarget='approved V-paper polygon added as the only newly allowed changed region at t2.40 and t6.38; strict identity everywhere else is unchanged',
        approved_v_paper_polygon=v_paper_polygon(), v_polygon_margin_px=V_POLY_MARGIN,
        note='outside the measured intentional zone + the approved V-paper polygon every pixel must equal the approved baseline; only two named, capped, sub-visible residuals are tolerated at t2.40')
    if base2_40 is not None:   # positive controls: the tightened gate must catch stray changes the old broad zone (y380-1418, all x) hid
        stray = fr['t2.40'].copy(); stray[1100, 300] = np.clip(stray[1100, 300].astype(np.int16) + 4, 0, 255).astype(np.uint8)
        loud = fr['t2.40'].copy(); loud[1416, 540] = np.clip(loud[1416, 540].astype(np.int16) + 20, 0, 255).astype(np.uint8)
        c1 = zone_eval(stray, base2_40, 't2.40'); c2 = zone_eval(loud, base2_40, 't2.40')
        # C7 controls: the polygon must not become a blind spot. A change just BELOW the V contour (envelope body) and one just RIGHT of the polygon must be caught,
        # while the same +4 level change INSIDE the polygon is tolerated (that is the approved region), and an unchanged-vs-baseline frame must show no polygon change.
        below = fr['t2.40'].copy(); xb = 300; yb = int(np.interp(xb, [q[0] for q in C7_V], [q[1] for q in C7_V])) + V_POLY_MARGIN + 6
        below[yb, xb] = np.clip(below[yb, xb].astype(np.int16) + 4, 0, 255).astype(np.uint8)
        right = fr['t2.40'].copy(); right[1000, 862] = np.clip(right[1000, 862].astype(np.int16) + 4, 0, 255).astype(np.uint8)
        c3 = zone_eval(below, base2_40, 't2.40'); c4 = zone_eval(right, base2_40, 't2.40')
        inside = base2_40.copy(); inside[1100, 465] = np.clip(inside[1100, 465].astype(np.int16) + 40, 0, 255).astype(np.uint8)
        c5 = zone_eval(inside, base2_40, 't2.40')
        rec('unrelated-regions-gate-positive-control', (not c1['ok']) and (not c2['ok']),
            stray_pixel_y1100_x300_plus4_detected=not c1['ok'], stray_unexplained_px=c1['changed_px_unexplained_outside'],
            residual_rect_pixel_plus20_detected=not c2['ok'],
            note='both perturbed frames must FAIL the gate; the old zone y380-1418 x0-941 would have accepted both')
        rec('c7-unrelated-regions-polygon-positive-control', (not c3['ok']) and (not c4['ok']) and c5['changed_px_unexplained_outside'] == 0,
            pixel_just_below_v_contour_x300_detected=not c3['ok'], pixel_just_right_of_polygon_detected=not c4['ok'],
            baseline_frame_with_pixel_inside_polygon_unexplained_px=c5['changed_px_unexplained_outside'],
            note='changes outside the approved V-paper polygon must FAIL; a change inside it is by definition the approved region (0 unexplained px)')


# ----------------------------------------------------------------------------------------------------------------------------------------
# B1-C7 gates (owner Option A: paper reveal begins ~t=2.00, V silhouette from t=2.04, held until Ref07 at t=7.15). Seal behaviour is protected, not changed.
# ----------------------------------------------------------------------------------------------------------------------------------------
C7_JS = """async ([t, stub]) => {
  if (!window.__e) {const c=document.createElement('canvas'); c.style.cssText='position:fixed;left:0;top:0;width:941px;height:1672px';document.body.appendChild(c);
    window.__e=new window.DZEnvelopeEngine(c,{assetBase:'assets/'}); await window.__e.preload();}
  const e=window.__e, d=e._drawPocket; if (stub) e._drawPocket=()=>{}; e.render(t); const u=e.canvas.toDataURL('image/png'); e._drawPocket=d; e.render(t);
  return [u, JSON.stringify(e._sealPose(t))];}"""
C7_XS = (140, 160, 200, 250, 300, 350, 400, 465, 540, 600, 650, 700, 770)
C7_TIMES_V = [2.04, 2.10, 2.166] + [round(2.40 + 0.05 * i, 2) for i in range(13)] + [2.72, 3.55, 4.40, 5.50, 6.38, 6.80, 7.14, 7.15]
C7_TIMES_ONSET = [1.90, 2.00, 2.10, 2.166, 2.40, 2.72]
C7_V_TOL = 2.0           # px: pocket-occlusion edge vs the approved Ref07 V contour (measured max 1.5 px over 13 columns x 29 times)
C7_V_HOLD_TOL = 2.0      # px: max-min of the occlusion edge per column over t=2.04..7.15 (measured <= 1 px)
C7_OWNER_TOL = 26        # px: owner annotation is hand-drawn; CP1b recorded a 26 px max deviation of the drawn edges from the Ref07 contour. Used ONLY for the silhouette gate.
# Owner annotation (Screenshot_2026-12-12_154451.png) per column, engine coordinates, recorded in forensics/c7/v2_run/V2_VERIFICATION.md (the raster is not in the repo).
OWNER_COLS = {150: (856, 901), 250: (839, 970), 350: (858, 1074), 465: (858, 1132), 580: (858, 1065), 680: (847, 976)}   # x: (top, bottom)
OWNER_BBOX = (130.9, 839.5, 779.2, 1131.6)
# Seal guard: values captured from the ORIGINAL (pre-C7) engine bec7ae5 and pinned; _sealPose is pure math, so poses are compared to 1e-5.
SEAL_PINNED = {  # t: (x, y, rot, sx, attached, gold_centroid_x, gold_centroid_y)
    1.90: (471.0, 1137.88971, 0.0, 1.15, True, 467.8485, 1138.1043),
    1.95: (472.603009, 1135.485196, 0.0, 1.15, False, 470.4933, 1135.9616),
    2.00: (472.990741, 1134.903599, 0.0, 1.15, False, 470.3785, 1135.3624),
    2.04: (473.012238, 1134.986027, 9e-06, 1.149924, False, 470.1913, 1135.2146),
    2.10: (473.74654, 1141.419844, 0.00056, 1.145148, False, 471.6119, 1141.2280),
    2.166: (476.456271, 1184.379304, 0.003403, 1.120508, False, 474.3071, 1185.0264),
    2.25: (476.484906, 1340.860739, 0.01131, 1.051984, False, None, None),
    2.30: (474.840168, 1385.558762, 0.013907, 1.029477, False, None, None),
    2.40: (474.0, 1401.0, 0.015, 1.02, False, None, None)}
SEAL_POSE_TOL = 1e-5
SEAL_CENTROID_TOL = 1.0  # px (measured original-vs-patched difference <= 0.26 px: soft seal edge blends with paper instead of the old pocket background)
V_TARGET_X = [q[0] for q in C7_V]; V_TARGET_Y = [q[1] for q in C7_V]


def c7_v_at(x):
    return float(np.interp(x, V_TARGET_X, V_TARGET_Y))


def _png(url):
    return np.asarray(Image.open(io.BytesIO(base64.b64decode(url.split(',')[1]))).convert('RGB'))


def c7_render(ctx, times):
    import json
    srv, base = ctx['serve'](); out = {}; errs = []
    with ctx['sync_playwright']() as pw:
        b = ctx['launch'](pw); p = b.new_page(viewport={'width': W, 'height': H}, device_scale_factor=1)
        p.on('pageerror', lambda e: errs.append(str(e))); p.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        p.goto(base + '/index.html'); p.wait_for_function("!!window.DZEnvelopeEngine", timeout=20000)
        for t in times:
            full, pose = p.evaluate(C7_JS, [t, False]); stub, _ = p.evaluate(C7_JS, [t, True])
            out[t] = dict(img=_png(full), nopocket=_png(stub), pose=json.loads(pose))
        b.close()
    srv.shutdown(); return out, errs


def c7_seal_covers(pose, x):
    """The falling seal (drawn after the pocket) hides the pocket edge near its own x while it is on screen."""
    return pose.get('y', 9999) < 1300 and abs(x - pose.get('x', -999)) <= 60


def c7_onsets(fr_t, xs=C7_XS, y0=800, y1=1250):
    diff = np.abs(fr_t['img'].astype(np.int16) - fr_t['nopocket'].astype(np.int16)).max(axis=2) > 8
    out = {}
    for x in xs:
        if c7_seal_covers(fr_t['pose'], x): out[x] = 'seal'; continue
        ys = np.flatnonzero(diff[y0:y1, x]); out[x] = int(y0 + ys[0]) if len(ys) else None
    return out


def v_contour_eval(onsets, tol=C7_V_TOL, hold_tol=C7_V_HOLD_TOL):
    """Pure evaluation (also used by the positive controls). onsets: {t: {x: int|None|'seal'}}."""
    problems = []; worst = (0.0, None); per_col = {}
    for t, cols in onsets.items():
        for x, v in cols.items():
            if v == 'seal': continue
            if v is None: problems.append(f't={t} x={x}: pocket does not occlude anything (no V edge)'); continue
            err = v - c7_v_at(x)
            if abs(err) > worst[0]: worst = (abs(err), (t, x, round(err, 2)))
            if abs(err) > tol: problems.append(f't={t} x={x}: V edge {v} vs approved {c7_v_at(x):.1f} (err {err:+.1f} > {tol})')
            per_col.setdefault(x, []).append(v)
    drift = {x: max(v) - min(v) for x, v in per_col.items() if v}
    for x, d in drift.items():
        if d > hold_tol: problems.append(f'x={x}: V edge drifts {d} px across t=2.04..7.15 (> {hold_tol})')
    return dict(ok=not problems, problems=problems[:12], worst_abs_err_px=round(worst[0], 2), worst_at=worst[1], max_drift_px=max(drift.values(), default=None))


def paper_top(img, x, y0=835, y1=1000):
    r, g, b = (img[y0:y1, x, i].astype(np.int16) for i in range(3))
    ys = np.flatnonzero((r > 150) & (g > 125) & (b > 90) & ((g - b) > 10)); return int(y0 + ys[0]) if len(ys) else None


def silhouette_eval(img, onsets, shift_y=0, tol=C7_OWNER_TOL):
    rows = {}; ok = True
    for x, (otop, obot) in OWNER_COLS.items():
        top = paper_top(img, x); bot = onsets.get(x)
        top = None if top is None else top + shift_y; bot = bot if isinstance(bot, int) else None
        if bot is not None: bot += shift_y
        et = None if top is None else top - otop; eb = None if bot is None else bot - obot
        rows[x] = dict(engine_top=top, owner_top=otop, top_err=et, engine_bottom=bot, owner_bottom=obot, bottom_err=eb)
        ok = ok and et is not None and abs(et) <= tol and (eb is None or abs(eb) <= tol)
    # left/right extent: paper must be present (V edge found near the approved contour) at the owner bbox x-range ends.
    for x in (140, 770):
        ok = ok and isinstance(onsets.get(x), int) and abs(onsets[x] + shift_y - c7_v_at(x)) <= C7_V_TOL
    return ok, rows


def reveal_onset_eval(cream, detail, tol=None):
    """cream: {t: cream px count (ROI y830-1175,x100-830)}; detail: dark-red artwork pixels inside the V polygon at t=2.10."""
    problems = []
    if not cream[1.90] <= 3000: problems.append(f't=1.90 paper hidden expected (<=3000 cream px), got {cream[1.90]}')
    if not 15000 <= cream[2.00] <= 50000: problems.append(f't=2.00 reveal begun but partial expected (15000..50000), got {cream[2.00]}')
    if not cream[2.10] >= 90000: problems.append(f't=2.10 paper clearly present expected (>=90000), got {cream[2.10]}')
    if not detail >= 3000: problems.append(f't=2.10 invitation artwork pixels inside the V = {detail} (< 3000; measured 10286): artwork not recognizable')
    seq = [cream[t] for t in C7_TIMES_ONSET]
    if seq != sorted(seq): problems.append(f'cream pixel count not monotonic over {C7_TIMES_ONSET}: {seq}')
    return dict(ok=not problems, problems=problems)


def c7_gates(ctx):
    rec = ctx['rec']; fr = ctx['fr']
    times = sorted(set(C7_TIMES_V) | set(C7_TIMES_ONSET) | set(SEAL_PINNED) | {1.92, 1.96})
    data, errs = c7_render(ctx, times)
    # ---- 1. reveal onset sequence ----
    def cream_px(im):
        a = im.astype(np.int16)[830:1175, 100:830]; r, g, bl = a[..., 0], a[..., 1], a[..., 2]
        return int(((r > 150) & (g > 125) & (bl > 90) & ((g - bl) > 10)).sum())
    cream = {t: cream_px(data[t]['img']) for t in C7_TIMES_ONSET}
    poly = v_paper_mask(data[2.10]['img'].shape[:2]); inner = poly.copy()
    inner[:860] = False; yy, xx = np.mgrid[0:H, 0:W]
    inner &= yy < np.interp(xx, V_TARGET_X, V_TARGET_Y) - 4
    a = data[2.10]['img'].astype(np.int16)
    detail = int((inner & (a[..., 0] < 170) & (a[..., 1] < 120) & (a[..., 2] < 120) & (a[..., 0] > a[..., 1] + 10)).sum())
    ev = reveal_onset_eval(cream, detail)
    ctrl_hidden = dict(cream); ctrl_hidden[2.10] = cream[1.90]          # control 1: reveal never happens
    ctrl_late = dict(cream); ctrl_late[2.00] = cream[1.90]; ctrl_late[2.10] = 20000   # control 2: reveal late (paper still faint at 2.10)
    c1 = reveal_onset_eval(ctrl_hidden, detail); c2 = reveal_onset_eval(ctrl_late, detail); c3 = reveal_onset_eval(cream, 0)
    rec('c7-paper-reveal-onset-sequence', ev['ok'], cream_px_by_t={str(t): v for t, v in cream.items()}, artwork_px_in_v_at_t2_10=detail, problems=ev['problems'],
        expected={'1.90': 'hidden (<=3000)', '2.00': '15000..50000 (begun, partial)', '2.10': '>=90000 and artwork >=3000 px', 'monotonic': C7_TIMES_ONSET},
        note='owner Option A sequence; cream detector as in forensics/c7/c7_proto.py; real cream artwork required, not a flat overlay (artwork-pixel count)')
    rec('c7-paper-reveal-onset-positive-control', (not c1['ok']) and (not c2['ok']) and (not c3['ok']),
        no_reveal_detected=not c1['ok'], late_reveal_detected=not c2['ok'], missing_artwork_detected=not c3['ok'])
    # ---- 2. V contour held 2.04..7.15 ----
    onsets = {t: c7_onsets(data[t]) for t in C7_TIMES_V}
    ev = v_contour_eval(onsets)
    shifted = {t: {x: (v + 10 if isinstance(v, int) else v) for x, v in cols.items()} for t, cols in onsets.items()}
    shallow3 = {t: {x: (v + 3 if isinstance(v, int) else v) for x, v in cols.items()} for t, cols in onsets.items()}
    closed = {1.90: c7_onsets(data[1.90])}
    drifting = {t: {x: (v + (int((t - 2.04) * 4) if isinstance(v, int) else 0) if isinstance(v, int) else v) for x, v in cols.items()} for t, cols in onsets.items()}
    k1 = v_contour_eval(shifted); k2 = v_contour_eval(shallow3); k3 = v_contour_eval(closed); k4 = v_contour_eval(drifting)
    rec('c7-v-contour-held-2.04-7.15', ev['ok'], times=C7_TIMES_V, columns=list(C7_XS), tolerance_px=C7_V_TOL, hold_tolerance_px=C7_V_HOLD_TOL,
        worst_abs_err_px=ev['worst_abs_err_px'], worst_at=ev['worst_at'], max_drift_px=ev['max_drift_px'], problems=ev['problems'],
        onset_y_by_t={str(t): {str(x): v for x, v in cols.items()} for t, cols in onsets.items()},
        note='pocket-occlusion edge (frame with vs without _drawPocket, |diff|>8) vs the approved Ref07 29-point contour; seal-covered columns excluded only while the seal is on screen')
    rec('c7-v-contour-positive-control', (not k1['ok']) and (not k2['ok']) and (not k3['ok']) and (not k4['ok']),
        shifted_10px_detected=not k1['ok'], shifted_3px_detected=not k2['ok'], no_pocket_edge_at_t1_90_detected=not k3['ok'], drift_detected=not k4['ok'],
        note='synthetic contour errors and the real t=1.90 frame (no V yet) must FAIL the same evaluation')
    # ---- 3. owner silhouette at t=2.166 and t=2.40 ----
    for t in (2.166, 2.40):
        on = c7_onsets(data[t]); on = {x: on.get(x) if x in on else c7_onsets(data[t], xs=(x,))[x] for x in list(OWNER_COLS) + [140, 770]}
        ok, rows = silhouette_eval(data[t]['img'], on)
        okc, _ = silhouette_eval(data[t]['img'], on, shift_y=40)
        rec(f'c7-owner-silhouette-t{t:.3f}'.rstrip('0') if t == 2.166 else 'c7-owner-silhouette-t2.40', ok, t=t, columns=rows, tolerance_px=C7_OWNER_TOL, owner_bbox_xyxy=OWNER_BBOX,
            positive_control_shift40_passes=okc,
            note='owner annotation is hand-drawn (tolerance 26 px = recorded max deviation); the exact contour is gated by c7-v-contour-held-2.04-7.15. At t=2.166 the falling seal hides x=465 bottom.')
        rec(f'c7-owner-silhouette-positive-control-t{t}', not okc, shifted_40px_detected=not okc)
    # ---- 4. seal guard ----
    probs = []; rows = {}
    for t, (px, py, prot, psx, patt, gx, gy) in SEAL_PINNED.items():
        pose = data[t]['pose']; d = {k: abs(pose[k] - v) for k, v in (('x', px), ('y', py), ('rot', prot), ('sx', psx))}
        if pose['attached'] != patt: probs.append(f't={t}: attached {pose["attached"]} != {patt}')
        for k, v in d.items():
            if v > SEAL_POSE_TOL: probs.append(f't={t}: seal {k} differs by {v:.2e}')
        row = dict(pose_abs_diff={k: round(v, 8) for k, v in d.items()})
        if gx is not None:
            a = data[t]['img'].astype(int); r_, g_, b_ = a[..., 0], a[..., 1], a[..., 2]
            gold = (r_ > 150) & (g_ > 95) & (b_ < 95) & (r_ - b_ > 80) & (r_ > g_)
            m = np.zeros_like(gold); m[max(0, int(py) - 90):int(py) + 90, max(0, int(px) - 90):int(px) + 90] = True; m &= gold
            ys, xs_ = np.nonzero(m); row['gold_px'] = int(len(xs_))
            if len(xs_) > 200:
                cx, cy = float(xs_.mean()), float(ys.mean()); row['gold_centroid'] = [round(cx, 2), round(cy, 2)]
                if abs(cx - gx) > SEAL_CENTROID_TOL or abs(cy - gy) > SEAL_CENTROID_TOL: probs.append(f't={t}: seal centroid ({cx:.2f},{cy:.2f}) vs pinned ({gx},{gy})')
            else: probs.append(f't={t}: seal not rendered (gold px {len(xs_)})')
        rows[str(t)] = row
    rec('c7-seal-identical-to-approved-baseline', not probs, times=list(SEAL_PINNED), pose_tolerance=SEAL_POSE_TOL, centroid_tolerance_px=SEAL_CENTROID_TOL,
        rows=rows, problems=probs[:10], pinned_from='original engine bec7ae5 (pre-C7), captured by rendering both engines in CP3',
        note='seal pose (x,y,rot,scale,attached) and the rendered gold centroid at t=1.90..2.40 must equal the pre-C7 engine; the seal timeline/release/landing are untouched')
    # positive control: re-evaluate against a pinned table whose t=2.10 pose is displaced by 3 px; the comparison logic must flag it.
    pose = data[2.10]['pose']; px, py = SEAL_PINNED[2.10][0], SEAL_PINNED[2.10][1]
    flagged = abs(pose['x'] - (px + 3)) > SEAL_POSE_TOL and abs(pose['y'] - (py + 3)) > SEAL_POSE_TOL
    a = data[2.10]['img']; shifted_img = np.roll(a, 3, axis=1).astype(int)
    r_, g_, b_ = shifted_img[..., 0], shifted_img[..., 1], shifted_img[..., 2]
    gold = (r_ > 150) & (g_ > 95) & (b_ < 95) & (r_ - b_ > 80) & (r_ > g_); m = np.zeros_like(gold); m[1051:1231, 384:564] = True; m &= gold
    ys, xs_ = np.nonzero(m); shifted_centroid_flagged = bool(len(xs_) > 200 and abs(xs_.mean() - SEAL_PINNED[2.10][5]) > SEAL_CENTROID_TOL)
    rec('c7-seal-guard-positive-control', flagged and shifted_centroid_flagged, pose_displaced_3px_flagged=flagged, rendered_seal_shifted_3px_flagged=shifted_centroid_flagged)
    rec('c7-no-browser-errors-in-c7-series', not errs, errors=errs[:5], frames=len(times))


# ----------------------------------------------------------------------------------------------------------------------------------------
# Mid-extraction V (replaces 'mid-extraction-pocket-v-opens-progressively', whose progression test read `pocketProfileProgress`, a variable that no
# longer drives the pocket). Owner Option A holds the V constant, so this measures the VISIBLE cream paper in the final composited frame: its lower
# contour, its V depth and their stability while the card travels. It complements c7-v-contour-held, which measures the pocket-occlusion edge
# (with/without _drawPocket) and therefore does not show that paper is visible above that edge.
# ----------------------------------------------------------------------------------------------------------------------------------------
MID_V_TIMES = (2.72, 2.82, 3.05, 3.55, 4.40, 5.50, 6.38, 6.80)   # includes the old gate's 3.05 / 4.40 / 6.38
MID_V_HALF_WIN = 10   # px: print on the card can only end the cream EARLY in a single column, so take the deepest contour-relative point in x-10..x+10
MID_V_SHOULDERS = (300, 640); MID_V_APEX = 465   # the old gate's three columns
MID_V_XS = tuple(sorted(set(C7_XS) | {*MID_V_SHOULDERS, MID_V_APEX}))
# Tolerances are the existing C7_V_TOL / C7_V_HOLD_TOL (2 px). Measured on the approved engine: |error| <= 1.5 px, drift <= 0.33 px.

# Fault injection into the real engine for the positive controls (instance overrides, removed after each render).
MID_V_FAULT_JS = """async ([t, fault]) => {
  if (!window.__e) {const c=document.createElement('canvas'); c.style.cssText='position:fixed;left:0;top:0;width:941px;height:1672px';document.body.appendChild(c);
    window.__e=new window.DZEnvelopeEngine(c,{assetBase:'assets/'}); await window.__e.preload();}
  const e=window.__e, draw=e._drawPocket;
  const warp=(dy,sy)=>{e._drawPocket=function(g,tt){g.save();g.translate(0,850+dy);g.scale(1,sy);g.translate(0,-850);draw.call(this,g,tt);g.restore();};};
  const u=Math.min(1,Math.max(0,(t-2.72)/(3.55-2.72)));
  if(fault==='progressive-opening') warp(0,0.5+0.5*u);
  if(fault==='drift-4px-late') warp(t>=4.4?4:0,1);
  if(fault==='shallow-5pct') warp(0,0.95);
  if(fault==='uniform-shift-5px') warp(5,1);
  if(fault==='no-paper') e._drawCard=()=>{};
  e.render(t); const url=e.canvas.toDataURL('image/png'); delete e._drawPocket; delete e._drawCard; return url;}"""


def paper_bottom(img, x, y0=760, y1=1200):
    """Last cream pixel in the column (card_column_bounds' threshold, without its run filter, which drops short paper slivers at the V edge)."""
    col = img[y0:y1, x].astype(np.int16)
    ys = np.flatnonzero((col[:, 0] > 150) & (col[:, 1] > 125) & (col[:, 2] > 90) & ((col[:, 1] - col[:, 2]) > 10))
    return int(y0 + ys[-1]) if len(ys) else None


def mid_v_measure(img):
    """Visible-paper lower edge per column, as {x: (edge_y, error vs approved contour)} or None where no paper is visible."""
    out = {}
    for x in MID_V_XS:
        errs = []
        for c in range(x - MID_V_HALF_WIN, x + MID_V_HALF_WIN + 1):
            y = paper_bottom(img, c)
            if y is not None: errs.append(y - c7_v_at(c))
        out[x] = (round(c7_v_at(x) + max(errs), 2), round(float(max(errs)), 2)) if errs else None
    return out


def mid_v_eval(measured):
    """measured: {t: mid_v_measure(...)}. Problems are tagged missing / contour / depth / drift so each control can require the intended failure."""
    approved = c7_v_at(MID_V_APEX) - sum(c7_v_at(x) for x in MID_V_SHOULDERS) / 2
    problems = []; depths = {}; per_col = {}; worst = 0.0
    for t, cols in measured.items():
        for x, v in cols.items():
            if v is None: problems.append(('missing', f't={t} x={x}: no visible paper')); continue
            worst = max(worst, abs(v[1])); per_col.setdefault(x, []).append(v[0])
            if abs(v[1]) > C7_V_TOL: problems.append(('contour', f't={t} x={x}: paper edge {v[0]} is {v[1]:+.2f} px from the approved V'))
        if all(cols.get(x) for x in (*MID_V_SHOULDERS, MID_V_APEX)):
            depths[t] = round(cols[MID_V_APEX][0] - sum(cols[x][0] for x in MID_V_SHOULDERS) / 2, 2)
            if abs(depths[t] - approved) > C7_V_TOL: problems.append(('depth', f't={t}: V depth {depths[t]} vs approved {approved:.2f}'))
        else: problems.append(('missing', f't={t}: V depth cannot be measured'))
    drift = {x: round(max(v) - min(v), 2) for x, v in per_col.items()}
    for x, d in drift.items():
        if d > C7_V_HOLD_TOL: problems.append(('drift', f'x={x}: paper edge moves {d} px during extraction'))
    return dict(ok=not problems, kinds=sorted({k for k, _ in problems}), problems=[m for _, m in problems][:12], approved_depth_px=round(approved, 2),
                depth_px_by_t={str(t): d for t, d in depths.items()}, worst_abs_err_px=round(worst, 2), max_drift_px=max(drift.values(), default=None))


def mid_extraction_v_gates(ctx):
    rec = ctx['rec']
    faults = {None: (), 'progressive-opening': ('depth', 'drift'), 'drift-4px-late': ('drift',), 'shallow-5pct': ('depth',),
              'uniform-shift-5px': ('contour',), 'no-paper': ('missing',)}   # fault -> failure kinds it must raise
    srv, base = ctx['serve'](); results = {}; errs = []
    with ctx['sync_playwright']() as pw:
        b = ctx['launch'](pw); p = b.new_page(viewport={'width': W, 'height': H}, device_scale_factor=1)
        p.on('pageerror', lambda e: errs.append(str(e))); p.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        p.goto(base + '/index.html'); p.wait_for_function("!!window.DZEnvelopeEngine", timeout=20000)
        for fault in faults:
            results[fault] = mid_v_eval({t: mid_v_measure(_png(p.evaluate(MID_V_FAULT_JS, [t, fault]))) for t in MID_V_TIMES})
        b.close()
    srv.shutdown()
    ev = results.pop(None); kinds = ev.pop('kinds'); ok = ev.pop('ok')
    rec('mid-extraction-pocket-v-held-at-approved-depth', ok and not errs, times=list(MID_V_TIMES), columns=list(MID_V_XS), window_half_px=MID_V_HALF_WIN,
        tolerance_px=C7_V_TOL, hold_tolerance_px=C7_V_HOLD_TOL, **ev, failure_kinds=kinds, browser_errors=errs[:5],
        replaces='mid-extraction-pocket-v-opens-progressively',
        note='visible cream-paper lower contour and V depth in rendered frames vs the approved Ref07 contour; the V is held constant (owner Option A). The former floors (25/25/40 px) are implied by the depth check.')
    controls = {f: dict(rejected=not r['ok'], failure_kinds=r['kinds'], required_kinds=list(faults[f]), worst_abs_err_px=r['worst_abs_err_px'],
                        max_drift_px=r['max_drift_px']) for f, r in results.items()}
    rec('mid-extraction-pocket-v-held-positive-control', all(c['rejected'] and set(c['required_kinds']) <= set(c['failure_kinds']) for c in controls.values()),
        controls=controls, note='faults injected into the real engine and measured by the same code; each must be rejected for the intended reason')


def run(ctx):
    rec = ctx['rec']; fr = ctx['fr']; K = ctx['K']; ccb = ctx['card_column_bounds']
    hairline_gates(rec, ccb, K['04'], fr['t2.40'], fr)
    # Flap contours: reliable rows 478-650; Ref07 only 478-556 (invitation card hides the lower flap).
    contour_gate(rec, 'flap-contour-matches-ref04', K['04'], fr['t2.40'], 478, 650, 28, 'ref04', 'engine t=2.40')
    contour_gate(rec, 'flap-contour-matches-ref05', K['05'], fr['t2.72'], 478, 650, 28, 'ref05', 'engine t=2.72')
    contour_gate(rec, 'flap-contour-matches-ref06', K['06'], fr['t6.38'], 478, 650, 28, 'ref06', 'engine t=6.38')
    contour_gate(rec, 'flap-contour-matches-ref07-visible-rows', K['07'], fr['t7.15'], 478, 556, 12, 'ref07', 'engine t=7.15')
    contour_positive_control(rec, 'flap-contour-gate-positive-control-ref07', K['07'], fr['t7.15'], 478, 556, 12)
    monotonic_reveal_gate(ctx)
    unrelated_region_gates(rec, fr, ctx['baseline_dir'])
    c7_gates(ctx)
    mid_extraction_v_gates(ctx)
