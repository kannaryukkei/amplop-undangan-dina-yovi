#!/usr/bin/env python3
"""B2-CP2 (D1 rounded card apex) QA runner.

Phases (each writes its own JSON under OUT; `aggregate` merges them):
  b1-baseline  unmodified B1 suite on the pre-change tree (environment control; must be 89 PASS / 0 FAIL)
  b1           B1 suite on a SCRATCH copy of the working tree with an explicit list of retargets (each must match exactly once)
  cp2          new D1 gates: apex accuracy, shoulder (informational), positive control, visual integrity, asset invariants
  evidence     frames, enlarged apex crops, Ref07 comparison, error profile (written under OUT/evidence)
  aggregate    merge the JSON files above into CP2_QA_RESULTS.json

Nothing under qa/b1_*.py, qa/evidence/ or any B1 result file is modified: the retargets are applied to a scratch copy only.
A skipped or inconclusive check is reported as INCONCLUSIVE, never PASS. Exit code 0 only when nothing FAILs/INCONCLUSIVE.
OD-1 (`c7-owner-silhouette-t2.40`) is classified OPEN_OWNER_DECISION and is never counted as PASS."""
import argparse, ast, base64, hashlib, io, json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'qa'))
from _browser import launch, serve  # noqa: E402

W, H = 941, 1672
BASELINE_REF_DEFAULT = '186c347dc0482b33dfd1d1e75eb46bd9d9bfcb1b'   # last commit before D1 (pre-change engine + asset)
CROP_X0, CROP_Y0, CROP_W, CROP_H = 120, 560, 684, 612              # same crop as prepare_assets_b1.extend_card_apex_d1
TIMES = (7.14, 7.15, 7.20)
GATE_X = list(range(440, 505))        # formal +-2 px acceptance window: x = 440..504 inclusive
SHOULDER_X = list(range(505, 511))    # informational ONLY: x = 505..510 (never part of any gate)
TOL_PX = 2
TIP_BOX = (436, 1138, 518, 1172)      # x0, y0, x1, y1 (exclusive): the declared D1 region; includes the 1 px tuck / AA margin
CONFINE_FRAMES = (0.78, 2.40, 6.38, 7.14, 7.15, 7.20, 8.5)
CONFINE_OUTSIDE_MAX_LEVEL = 6         # owner-approved cap across CONFINE_FRAMES; measured noise is <= 5/255
CONFINE_OUTSIDE_MAX_PX = 100          # owner-approved cap across CONFINE_FRAMES; t=0.78 has a separate exact-identity gate
EXPECTED = {
    'engine_blob': '6d78612488a0a37a185c0b73365956869bc2e858',
    'asset_blob': 'fa7493229285fb1d0faac546d6e2ec9a22ddaca5',
    'asset_visible_sha256': '77617ae17acc17c6ebd53acfd1084503492e884049d5543f146c138893b34b2c',
    'asset_size_wh': [684, 612],
}
OD1_NAME = 'c7-owner-silhouette-t2.40'

PAGE_JS = """async (t) => {
  if (!window.__e) {
    const c = document.createElement('canvas'); c.id = 'b2c'; c.style.cssText = 'position:fixed;left:0;top:0;width:941px;height:1672px';
    document.body.appendChild(c); window.__e = new window.DZEnvelopeEngine(c, {assetBase: 'assets/'}); await window.__e.preload();
  }
  window.__e.render(t); return window.__e.canvas.toDataURL('image/png');
}"""

results = []


def rec(name, status, **kw):
    assert status in ('PASS', 'FAIL', 'INFO', 'INCONCLUSIVE', 'OPEN_OWNER_DECISION'), status
    results.append(dict(name=name, result=status, **kw))
    print(f'{status:<20} {name} ' + json.dumps({k: v for k, v in kw.items() if k in ("max_abs_err_px", "note", "reason")}, default=str), flush=True)


def git(*a, cwd=ROOT, text=True):
    return subprocess.check_output(['git', *a], cwd=cwd, text=text).strip() if text else subprocess.check_output(['git', *a], cwd=cwd)


def export_ref(ref, dest):
    dest.mkdir(parents=True, exist_ok=True)
    tar = subprocess.run(['git', 'archive', '--format=tar', ref], cwd=ROOT, check=True, capture_output=True).stdout
    subprocess.run(['tar', '-x', '-C', str(dest)], input=tar, check=True)
    return dest


def copy_worktree(dest):
    """Copy every tracked file as it is in the working tree (so uncommitted D1 changes are included). Does not touch .git."""
    files = git('ls-files', '-z', text=False).split(b'\0')
    for f in files:
        if not f:
            continue
        rel = f.decode(); src = ROOT / rel
        if src.is_file():
            (dest / rel).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(src, dest / rel)
    return dest


def load_rgb(p):
    return np.asarray(Image.open(p).convert('RGB'))


# ---------------------------------------------------------------- engine / generator text facts
def parse_engine_target(engine_js):
    m = re.search(r'const target=(\[\[.*?\]\]);', engine_js)
    return [tuple(p) for p in ast.literal_eval(m.group(1))]


def parse_generator_apex(gen_py):
    m = re.search(r'D1_APEX_BOUNDARY = (\[.*?\])\n', gen_py, re.S)
    return [tuple(p) for p in ast.literal_eval(m.group(1).replace('\n', ' '))]


def apex_run(target):
    """vertices of `target` strictly between the unchanged left run (x<=440) and the unchanged right segment (x>=540)."""
    return [p for p in target if 440 < p[0] < 540]


# ---------------------------------------------------------------- measurement
def body_component(img):
    """Same paper detector as prepare_assets_b1.extend_card_apex_d1 (largest closed paper component of the 684x612 card crop)."""
    crop = img[CROP_Y0:CROP_Y0 + CROP_H, CROP_X0:CROP_X0 + CROP_W].astype(np.int16)
    r, g, b = crop[..., 0], crop[..., 1], crop[..., 2]
    paper = (r > 150) & (g > 125) & (b > 90) & ((g - b) > 10)
    closed = ndi.binary_closing(paper, structure=np.ones((3, 3), dtype=bool))
    lab, n = ndi.label(closed)
    sizes = ndi.sum(closed, lab, range(1, n + 1))
    return lab == (1 + int(np.argmax(sizes))), paper


def paper_bottoms(img, cols):
    body, _ = body_component(img)
    out = {}
    for x in cols:
        ys = np.flatnonzero(body[:, x - CROP_X0])
        out[x] = (CROP_Y0 + int(ys[-1]) + 1) if len(ys) else None     # exclusive bottom, scene y
    return out


def apex_errors(eng, ref):
    return {x: (eng[x] - ref[x]) for x in eng if eng[x] is not None and ref[x] is not None}


def apex_gate(eng_img, ref_img):
    """Formal gate: |engine paper bottom - Ref07 paper bottom| <= 2 px at every column x=440..504 (also reported every 4 px)."""
    eb, rb = paper_bottoms(eng_img, GATE_X), paper_bottoms(ref_img, GATE_X)
    errs = apex_errors(eb, rb)
    missing = [x for x in GATE_X if x not in errs]
    mx = max((abs(v) for v in errs.values()), default=None)
    ok = (not missing) and mx is not None and mx <= TOL_PX
    return dict(ok=bool(ok), missing_columns=missing, max_abs_err_px=mx, columns=len(errs),
                err_every_4px={str(x): errs[x] for x in GATE_X[::4] if x in errs}, worst_columns=sorted(errs, key=lambda x: -abs(errs[x]))[:5])


def shoulder_info(eng_img, ref_img):
    eb, rb = paper_bottoms(eng_img, SHOULDER_X), paper_bottoms(ref_img, SHOULDER_X)
    return {str(x): (None if eb[x] is None or rb[x] is None else eb[x] - rb[x]) for x in SHOULDER_X}


def tip_slice(img, box=TIP_BOX):
    x0, y0, x1, y1 = box
    return img[y0:y1, x0:x1]


def black_px(img, box=TIP_BOX, level=10):
    return int((tip_slice(img, box).max(axis=2) <= level).sum())


def dark_px(img, box=TIP_BOX, luma=35.0):
    t = tip_slice(img, box).astype(np.float32)
    return int(((t @ np.array([.299, .587, .114], np.float32)) < luma).sum())


def clip_violations(img, target):
    """Visible paper must not extend below the engine's pocket-clip polyline (+1 px anti-alias allowance)."""
    bx = np.array([p[0] for p in target], float); by = np.array([p[1] for p in target], float)
    cols = list(range(440, 510)); pb = paper_bottoms(img, cols); bad = {}
    for x in cols:
        if pb[x] is None:
            continue
        lim = float(np.interp(x + 0.5, bx, by)) + 1.0
        if pb[x] > lim:
            bad[x] = round(pb[x] - lim, 2)
    return bad


def gap_and_detached(img):
    """No gaps: in each column x=440..509 the closed-paper body is contiguous from y=1100 down to its last row.
    No detached paper: raw paper pixels inside the tip box that are not part of the body component (after 1 px dilation)."""
    body, paper = body_component(img)
    gaps = {}
    for x in range(440, 510):
        ys = np.flatnonzero(body[:, x - CROP_X0]); ys = ys[ys + CROP_Y0 >= 1100]
        if len(ys):
            missing = int((ys[-1] - ys[0] + 1) - len(ys))
            if missing:
                gaps[x] = missing
    x0, y0, x1, y1 = TIP_BOX
    sub_p = paper[y0 - CROP_Y0:y1 - CROP_Y0, x0 - CROP_X0:x1 - CROP_X0]
    sub_b = ndi.binary_dilation(body, iterations=1)[y0 - CROP_Y0:y1 - CROP_Y0, x0 - CROP_X0:x1 - CROP_X0]
    detached = int((sub_p & ~sub_b).sum())
    return gaps, detached


def diff_outside_box(a, b, box=TIP_BOX):
    d = np.abs(a.astype(np.int16) - b.astype(np.int16)).max(axis=2)
    inside = np.zeros(d.shape, bool); x0, y0, x1, y1 = box; inside[y0:y1, x0:x1] = True
    out = d[~inside]; inn = d[inside]
    return dict(outside_changed_px=int((out > 0).sum()), outside_max_level=int(out.max()) if out.size else 0,
                inside_changed_px=int((inn > 0).sum()), inside_max_level=int(inn.max()) if inn.size else 0)


# ---------------------------------------------------------------- rendering
def render(root, times, errs):
    from playwright.sync_api import sync_playwright
    srv, base = serve(root); frames = {}
    with sync_playwright() as pw:
        b = launch(pw); p = b.new_page(viewport={'width': W, 'height': H}, device_scale_factor=1)
        p.on('pageerror', lambda e: errs.append(f'pageerror: {e}'))
        p.on('requestfailed', lambda r: errs.append(f'requestfailed: {r.url}'))
        p.on('console', lambda m: errs.append(f'console.error: {m.text}') if m.type == 'error' else None)
        p.on('response', lambda r: errs.append(f'HTTP {r.status}: {r.url}') if r.status >= 400 and not r.url.endswith('/favicon.ico') else None)
        p.goto(base + '/index.html'); p.wait_for_function('!!window.DZEnvelopeEngine', timeout=30000)
        for t in times:
            url = p.evaluate(PAGE_JS, t)
            frames[t] = np.asarray(Image.open(io.BytesIO(base64.b64decode(url.split(',', 1)[1]))).convert('RGB'))
        b.close()
    srv.shutdown()
    return frames


def visible_sha(rgba):
    v = rgba.copy(); v[v[..., 3] == 0, :3] = 0
    return hashlib.sha256(v.tobytes()).hexdigest()


# ---------------------------------------------------------------- phase: b1 (retargeted, scratch)
def b1_retargets(scratch):
    """Explicit retarget list. Every entry must match exactly once; tolerances are NOT changed anywhere."""
    eng = parse_engine_target((scratch / 'src/engine.js').read_text())
    run = apex_run(eng)
    run_sq = ', '.join(f'[{x}, {y}]' for x, y in run)
    run_rd = ', '.join(f'({x}, {y})' for x, y in run)
    APEX_X465 = float(np.interp(465, [p[0] for p in eng], [p[1] for p in eng]))     # new approved apex at x=465 (engine polyline)
    apex_s = f'{APEX_X465:.2f}'
    chk, c3 = 'qa/b1_checks.py', 'qa/b1_c3.py'
    return [
        (chk, 'card_crop = K07[CARD_Y0:CARD_Y1, CARD_X0:CARD_X1]', 'card_crop = K07[CARD_Y0:CARD_Y0 + 612, CARD_X0:CARD_X1]', 'D1 card height 598 -> 612: compare against a 612-row Ref07 crop'),
        (chk, 'if count and card_crop.shape[:2] == (598, 684) and', 'if count and card_crop.shape[:2] == (612, 684) and', 'D1 card height'),
        (chk, 'alpha_match = (card_asset.shape[:2] == (598, 684) and edge_lengths_match', 'alpha_match = (card_asset.shape[:2] == (612, 684) and edge_lengths_match', 'D1 card height'),
        (chk, "card_alpha['size'] == [684,598]", "card_alpha['size'] == [684,612]", 'D1 card height'),
        (chk, 'C7_V_APEX_BOTTOM = 1156.75', f'C7_V_APEX_BOTTOM = {apex_s}', 'approved V apex at x=465: old polyline 1156.75 -> D1 polyline'),
        (chk, 'expected_center_bottom = 1156.75', f'expected_center_bottom = {apex_s}', 'same apex constant, Ref06 centerline gate (tolerance 8 unchanged)'),
        (chk, '[460, 1157], [480, 1156], [500, 1155],', run_sq + ',', 'V vertex run (apex) replaced by the D1 Ref07 boundary points'),
        (c3, '(460, 1157), (480, 1156), (500, 1155),', run_rd + ',', 'C7_V vertex run (apex) replaced by the D1 Ref07 boundary points'),
    ]


D1_RESIDUAL_MARKER = '# B2-CP2 retarget: declared D1 tip box'
D1_RESIDUAL_SNIPPET = f"""

{D1_RESIDUAL_MARKER} (x=436..518, y=1138..1172, inclusive of the 1 px tuck): the only newly allowed changed region, capped by its own area.
for _k in list(ZONE_MAIN):
    RESIDUALS.setdefault(_k, []).append({{'name': 'b2-cp2-d1-rounded-apex-tip-box', 'rect': (1138, 1172, 436, 518), 'max_level': 255, 'max_px': 82 * 34}})
# B1 retarget residual: frame-specific (t=6.38 only), capped at 100 px / 6 levels, supported by the noise-origin control.
# Separately, CP2 confinement applies the owner-approved 100 px / 6-level cap across CONFINE_FRAMES; t=0.78 remains exactly bit-identical.
# These are bounded resampling allowances, not global tolerance changes.
RESIDUALS.setdefault('t6.38', []).append({{'name': 'b2-cp2-d1-taller-image-resample-noise', 'rect': (700, 900, 100, 840), 'max_level': 6, 'max_px': 100}})
"""


def run_b1(out, baseline_ref, tag, retarget):
    tmp = Path(tempfile.mkdtemp(prefix=f'b2cp2-{tag}-'))
    if retarget:
        copy_worktree(tmp)
        applied = []
        for rel, old, new, why in b1_retargets(tmp):
            p = tmp / rel; s = p.read_text(); n = s.count(old)
            assert n == 1, f'retarget must match exactly once ({n}x): {rel}: {old!r}'
            p.write_text(s.replace(old, new)); applied.append(dict(file=rel, old=old, new=new, why=why))
        p = tmp / 'qa/b1_c3.py'; s = p.read_text(); assert D1_RESIDUAL_MARKER not in s
        p.write_text(s + D1_RESIDUAL_SNIPPET); applied.append(dict(file='qa/b1_c3.py', old='(append)', new=D1_RESIDUAL_MARKER, why='declared D1 tip box added as a capped residual to every compared frame'))
    else:
        export_ref(baseline_ref, tmp); applied = []
    log = out / f'b1_{tag}.log'
    env = dict(os.environ)
    t0 = time.time()
    with open(log, 'w') as lf:
        rc = subprocess.run([sys.executable, '-u', 'qa/b1_checks.py', str(tmp / 'b1_out')], cwd=tmp, env=env, stdout=lf, stderr=subprocess.STDOUT, timeout=290).returncode
    rj = tmp / 'qa/b1-results.json'
    data = json.loads(rj.read_text()) if rj.exists() else {}
    tests = data.get('tests', [])
    shutil.copy2(rj, out / f'b1_{tag}_results.json') if rj.exists() else None
    return dict(tag=tag, returncode=rc, seconds=round(time.time() - t0, 1), n=len(tests), tests=[dict(name=t['name'], result=t['result']) for t in tests],
                full_tests=tests, retargets=applied, scratch=str(tmp))


def phase_b1_baseline(out, baseline_ref):
    r = run_b1(out, baseline_ref, 'baseline', False)
    npass = sum(t['result'] == 'PASS' for t in r['tests']); nfail = r['n'] - npass
    ok = r['n'] == 89 and nfail == 0 and r['returncode'] == 0
    rec('b1-baseline-unmodified-suite-environment-control', 'PASS' if ok else ('INCONCLUSIVE' if r['n'] != 89 else 'FAIL'), baseline_ref=baseline_ref, n=r['n'], passed=npass, failed=nfail, seconds=r['seconds'])
    return dict(phase='b1-baseline', summary=dict(n=r['n'], passed=npass, failed=nfail), results=results[-1:])


def phase_b1(out, baseline_ref):
    r = run_b1(out, baseline_ref, 'retargeted', True)
    tests = r['tests']; names = {t['name'] for t in tests}
    if r['n'] != 89:
        rec('b1-retargeted-suite-completed', 'INCONCLUSIVE', n=r['n'], expected=89, reason='suite did not report 89 tests (crash/timeout?)')
    for t in tests:
        if t['result'] == 'PASS':
            rec('b1:' + t['name'], 'PASS')
        elif t['name'] == OD1_NAME:
            ft = next(x for x in r['full_tests'] if x['name'] == t['name'])
            rec('b1:' + t['name'], 'OPEN_OWNER_DECISION', note='OD-1 unresolved: owner hand-drawn annotation deviates ~30 px vs 26 px tolerance; tolerance NOT widened, annotation NOT changed', measured={k: v for k, v in ft.items() if k not in ('name', 'result')})
        else:
            ft = next(x for x in r['full_tests'] if x['name'] == t['name'])
            rec('b1:' + t['name'], 'FAIL', measured={k: v for k, v in ft.items() if k not in ('name', 'result')})
    if OD1_NAME not in names:
        rec('b1:' + OD1_NAME, 'INCONCLUSIVE', reason='check missing from results')
    npass = sum(x['result'] == 'PASS' for x in results if x['name'].startswith('b1:'))
    return dict(phase='b1', summary=dict(n=r['n'], passed=npass, retargets=len(r['retargets'])), retargets=r['retargets'], results=[x for x in results if x['name'].startswith('b1')])


# ---------------------------------------------------------------- phase: cp2
def phase_cp2(out, baseline_ref):
    base_dir = export_ref(baseline_ref, Path(tempfile.mkdtemp(prefix='b2cp2-base-')))
    ref07 = load_rgb(ROOT / 'reference/07.webp')
    assert ref07.shape == (H, W, 3), ref07.shape
    # ---- source / asset invariants
    eng_blob = git('hash-object', 'src/engine.js'); asset_blob = git('hash-object', 'assets/invitation-card-rect.webp')
    rec('engine-blob-is-reviewed-d1-engine', 'PASS' if eng_blob == EXPECTED['engine_blob'] else 'FAIL', actual=eng_blob, expected=EXPECTED['engine_blob'])
    rec('asset-git-blob-matches-expected', 'PASS' if asset_blob == EXPECTED['asset_blob'] else 'FAIL', actual=asset_blob, expected=EXPECTED['asset_blob'])
    new_asset = np.asarray(Image.open(ROOT / 'assets/invitation-card-rect.webp').convert('RGBA'))
    old_asset = np.asarray(Image.open(base_dir / 'assets/invitation-card-rect.webp').convert('RGBA'))
    rec('asset-size-684x612', 'PASS' if list(new_asset.shape[1::-1]) == EXPECTED['asset_size_wh'] else 'FAIL', size_wh=list(new_asset.shape[1::-1]))
    sha = visible_sha(new_asset)
    rec('asset-visible-pixel-sha256', 'PASS' if sha == EXPECTED['asset_visible_sha256'] else 'FAIL', actual=sha, expected=EXPECTED['asset_visible_sha256'])
    h0 = old_asset.shape[0]; o = np.zeros_like(new_asset); o[:h0] = old_asset
    inside = np.zeros(new_asset.shape[:2], bool); inside[:, 440 - CROP_X0:510 - CROP_X0] = True
    a_out = int((o[..., 3][~inside] != new_asset[..., 3][~inside]).sum())
    vis = (new_asset[..., 3] > 0) | (o[..., 3] > 0)
    rgb_out = int(((o[..., :3] != new_asset[..., :3]).any(-1) & vis & ~inside).sum())
    rec('asset-alpha-unchanged-outside-d1-window', 'PASS' if a_out == 0 else 'FAIL', changed_px=a_out)
    rec('asset-visible-rgb-unchanged-outside-d1-window', 'PASS' if rgb_out == 0 else 'FAIL', changed_px=rgb_out)
    blk = int(((new_asset[..., :3].max(-1) <= 8) & (new_asset[..., 3] > 0)).sum())
    rec('asset-no-black-visible-pixels', 'PASS' if blk == 0 else 'FAIL', black_visible_px=blk)
    gen_apex = parse_generator_apex((ROOT / 'prepare_assets_b1.py').read_text()); eng_run = apex_run(parse_engine_target((ROOT / 'src/engine.js').read_text()))
    full_eng = [p for p in parse_engine_target((ROOT / 'src/engine.js').read_text()) if 440 <= p[0] <= 510]
    rec('engine-apex-vertices-equal-generator-boundary', 'PASS' if full_eng == gen_apex else 'FAIL', engine=full_eng, generator=gen_apex)
    # ---- render both builds
    errs_new, errs_old = [], []
    times = sorted(set(TIMES) | set(CONFINE_FRAMES))
    new = render(ROOT, times, errs_new); old = render(base_dir, times, errs_old)
    # ---- apex accuracy at 7.14 / 7.15 / 7.20 (formal gate x=440..504, +-2 px)
    target = parse_engine_target((ROOT / 'src/engine.js').read_text())
    for t in TIMES:
        g = apex_gate(new[t], ref07)
        rec(f'apex-accuracy-t{t:.2f}', 'PASS' if g['ok'] else ('INCONCLUSIVE' if g['missing_columns'] else 'FAIL'), **g, tolerance_px=TOL_PX, window_x=[440, 504])
    # ---- shoulder: informational only
    for t in TIMES:
        rec(f'shoulder-x505-510-informational-t{t:.2f}', 'INFO', signed_error_px=shoulder_info(new[t], ref07), note='informational only; unchanged right-shoulder segment; not a gate; no corrective geometry in CP2')
    # ---- positive control: same gate on the pre-change engine + asset MUST fail
    for t in TIMES:
        g = apex_gate(old[t], ref07)
        rec(f'positive-control-baseline-fails-apex-gate-t{t:.2f}', 'PASS' if (not g['ok'] and not g['missing_columns']) else 'FAIL',
            control_gate_result='FAIL (expected)' if not g['ok'] else 'PASS (UNEXPECTED: gate does not discriminate)', max_abs_err_px=g['max_abs_err_px'], worst_columns=g['worst_columns'])
    # ---- visual integrity (engine renders)
    for t in TIMES:
        cv = clip_violations(new[t], target)
        rec(f'no-card-pixels-below-clip-t{t:.2f}', 'PASS' if not cv else 'FAIL', violating_columns=cv)
        gaps, det = gap_and_detached(new[t])
        gaps_ref, det_ref = gap_and_detached(ref07)
        if gaps_ref:
            rec(f'no-gaps-t{t:.2f}', 'INCONCLUSIVE', reason='criterion invalid: Ref07 itself shows gaps', ref_gaps=gaps_ref)
        else:
            rec(f'no-gaps-t{t:.2f}', 'PASS' if not gaps else 'FAIL', gap_rows_by_column=gaps)
        rec(f'no-detached-paper-t{t:.2f}', 'PASS' if det == 0 else 'FAIL', detached_paper_px=det, ref07_detached_px=det_ref)
        bn, bo = black_px(new[t]), black_px(old[t]); dn, do = dark_px(new[t]), dark_px(old[t])
        rec(f'no-black-pixels-in-tip-box-t{t:.2f}', 'PASS' if bn == 0 else 'FAIL', black_px_new=bn, black_px_old=bo, ref07_black_px=black_px(ref07))
        rec(f'no-new-dark-artifacts-in-tip-box-t{t:.2f}', 'PASS' if dn <= do else 'FAIL', dark_px_lt35_new=dn, dark_px_lt35_old=do, ref07_dark_px=dark_px(ref07),
            note='C3/D3 baked-rim crescent is measured, not fixed: new must not exceed old')
    # ---- confinement to the declared D1 region
    conf = {}
    for t in CONFINE_FRAMES:
        conf[str(t)] = diff_outside_box(new[t], old[t])
    c078 = conf['0.78']
    rec('confinement-t0.78-identical', 'PASS' if c078['outside_changed_px'] == 0 and c078['inside_changed_px'] == 0 else 'FAIL', **c078)
    bad = {k: v for k, v in conf.items() if v['outside_max_level'] > CONFINE_OUTSIDE_MAX_LEVEL or v['outside_changed_px'] > CONFINE_OUTSIDE_MAX_PX}
    rec('confinement-changes-inside-declared-d1-box', 'PASS' if not bad else 'FAIL', frames=conf, violations=bad, box_xyxy=list(TIP_BOX),
        allowance=f'outside box: <= {CONFINE_OUTSIDE_MAX_PX} px and <= {CONFINE_OUTSIDE_MAX_LEVEL}/255 levels (measured raster noise of the taller card image); t=0.78 must be exactly identical')
    present = conf['7.15']['inside_changed_px']
    rec('confinement-d1-change-is-actually-present-t7.15', 'PASS' if present >= 100 else 'FAIL', inside_changed_px=present, minimum=100)
    # ---- synthetic positive controls for the detectors themselves
    f = new[7.15].copy(); x0, y0, _, _ = TIP_BOX; f[y0 + 20:y0 + 24, x0 + 40:x0 + 45] = 0
    rec('detector-control-black-pixel-gate-rejects-injected-black', 'PASS' if black_px(f) > 0 else 'FAIL', injected_black_px=black_px(f))
    f2 = new[7.15].copy(); f2[300:320, 300:320] = 255 - f2[300:320, 300:320]
    d2 = diff_outside_box(f2, new[7.15])
    rec('detector-control-confinement-gate-rejects-outside-change', 'PASS' if d2['outside_max_level'] > CONFINE_OUTSIDE_MAX_LEVEL or d2['outside_changed_px'] > CONFINE_OUTSIDE_MAX_PX else 'FAIL', **d2)
    f3 = new[7.15].copy(); f3[1130:1150, 470:480] = f3[1100, 440]          # paint paper colour well below the clip -> clip gate must flag
    f3[1166:1172, 466:476] = np.array([232, 214, 180], np.uint8)
    rec('detector-control-clip-gate-rejects-paper-below-clip', 'PASS' if clip_violations(f3, target) else 'FAIL', flagged_columns=sorted(clip_violations(f3, target))[:6])
    # ---- noise-origin control: taller image with UNCHANGED pixels must reproduce the outside-box noise (justifies the t6.38 residual)
    ctl = copy_worktree(Path(tempfile.mkdtemp(prefix='b2cp2-ctl-')))
    pad = np.zeros((CROP_H, CROP_W, 4), np.uint8); pad[:old_asset.shape[0]] = old_asset
    Image.fromarray(pad, 'RGBA').save(ctl / 'assets/invitation-card-rect.webp', lossless=True, exact=True)
    cf = render(ctl, [6.38], [])[6.38]
    def _out(a, b):
        d = np.abs(a.astype(np.int16) - b.astype(np.int16)).max(axis=2); x0, y0, x1, y1 = TIP_BOX; d[y0:y1, x0:x1] = 0; return d
    dn, dc = _out(new[6.38], old[6.38]), _out(cf, old[6.38])
    same = bool(((dn > 0) == (dc > 0)).all() and (dn == dc).all())
    rec('noise-origin-control-t6.38-taller-image-alone-reproduces-outside-box-change', 'PASS' if same and int((dn > 0).sum()) > 0 else 'FAIL',
        real_px=int((dn > 0).sum()), control_px=int((dc > 0).sum()), max_level=int(dn.max()), identical=same)
    # ---- browser errors
    rec('no-browser-errors-or-failed-requests-new-build', 'PASS' if not errs_new else 'FAIL', errors=errs_new[:5], frames_rendered=len(times))
    rec('no-browser-errors-or-failed-requests-baseline-build', 'PASS' if not errs_old else 'FAIL', errors=errs_old[:5])
    # ---- error profiles for the record
    prof = {}
    for t in TIMES:
        eb, rb, ob = paper_bottoms(new[t], GATE_X + SHOULDER_X), paper_bottoms(ref07, GATE_X + SHOULDER_X), paper_bottoms(old[t], GATE_X + SHOULDER_X)
        prof[str(t)] = {str(x): dict(ref07=rb[x], new=eb[x], old=ob[x]) for x in GATE_X + SHOULDER_X}
    (out / 'apex_error_profile.json').write_text(json.dumps(prof, indent=1))
    return dict(phase='cp2', results=[x for x in results if not x['name'].startswith('b1')])


# ---------------------------------------------------------------- phase: evidence
def phase_evidence(out, baseline_ref):
    ev = out / 'evidence'; ev.mkdir(parents=True, exist_ok=True)
    base_dir = export_ref(baseline_ref, Path(tempfile.mkdtemp(prefix='b2cp2-base-')))
    ref07 = load_rgb(ROOT / 'reference/07.webp'); errs = []
    ts = sorted(set(TIMES) | {0.78, 2.40, 6.38})
    new = render(ROOT, ts, errs); old = render(base_dir, ts, errs)
    CX0, CY0, CX1, CY1, S = 420, 1120, 530, 1185, 8
    def crop(a): return Image.fromarray(a[CY0:CY1, CX0:CX1]).resize(((CX1 - CX0) * S, (CY1 - CY0) * S), Image.NEAREST)
    files = []
    for t in ts:
        if t in TIMES or t == 6.38:
            Image.fromarray(new[t]).save(ev / f'full_new_t{t:.2f}.png'); files.append(f'full_new_t{t:.2f}.png')
    for t in TIMES:
        eb, rb, ob = paper_bottoms(new[t], range(CX0, CX1)), paper_bottoms(ref07, range(CX0, CX1)), paper_bottoms(old[t], range(CX0, CX1))
        panels = []
        for label, img, bt in (('Ref07', ref07, rb), ('NEW D1', new[t], eb), ('OLD pre-change', old[t], ob)):
            im = crop(img).convert('RGB'); d = ImageDraw.Draw(im)
            for x in range(CX0, CX1):
                for series, col in ((rb, (255, 0, 0)), (bt, (0, 255, 0))):
                    y = series.get(x)
                    if y is not None and not (series is rb and bt is rb):
                        d.rectangle([(x - CX0) * S, (y - CY0) * S - 1, (x - CX0 + 1) * S - 1, (y - CY0) * S], fill=col)
            d.text((6, 6), f'{label}  t={t:.2f}  red=Ref07 paper bottom  green=this build', fill=(255, 255, 255))
            panels.append(im)
        dn = np.abs(new[t].astype(np.int16) - ref07.astype(np.int16)).max(axis=2).clip(0, 255).astype(np.uint8)
        do = np.abs(old[t].astype(np.int16) - ref07.astype(np.int16)).max(axis=2).clip(0, 255).astype(np.uint8)
        pd = [Image.fromarray(a[CY0:CY1, CX0:CX1]).resize(((CX1 - CX0) * S, (CY1 - CY0) * S), Image.NEAREST).convert('RGB') for a in (dn, do)]
        sheet = Image.new('RGB', (panels[0].width * 2, panels[0].height * 3 + 0), (20, 20, 20))
        for i, im in enumerate(panels): sheet.paste(im, ((i % 2) * im.width, (i // 2) * im.height))
        sheet.paste(pd[0], (panels[0].width, panels[0].height)); sheet.paste(pd[1], (0, panels[0].height * 2))
        sheet.save(ev / f'apex_comparison_t{t:.2f}.png'); files.append(f'apex_comparison_t{t:.2f}.png')
        Image.fromarray(np.clip(dn.astype(int) * 4, 0, 255).astype(np.uint8)).save(ev / f'diff_vs_ref07_new_t{t:.2f}_x4.png')
        Image.fromarray(np.clip(do.astype(int) * 4, 0, 255).astype(np.uint8)).save(ev / f'diff_vs_ref07_old_t{t:.2f}_x4.png')
        files += [f'diff_vs_ref07_new_t{t:.2f}_x4.png', f'diff_vs_ref07_old_t{t:.2f}_x4.png']
    for t in (0.78, 2.40, 6.38):
        Image.fromarray(np.hstack([old[t][CY0 - 40:CY1 + 40, CX0 - 40:CX1 + 40], new[t][CY0 - 40:CY1 + 40, CX0 - 40:CX1 + 40]])).save(ev / f'earlier_old_vs_new_crop_t{t:.2f}.png'); files.append(f'earlier_old_vs_new_crop_t{t:.2f}.png')
    meta = dict(files=files, crop_xyxy=[CX0, CY0, CX1, CY1], scale=S, layout='panels: Ref07 | NEW; OLD | diff(NEW,Ref07) x1; diff(OLD,Ref07) | (blank); grid is 2x3', browser_errors=errs)
    (ev / 'evidence_index.json').write_text(json.dumps(meta, indent=1))
    return dict(phase='evidence', files=files, browser_errors=errs)


# ---------------------------------------------------------------- aggregate
def phase_aggregate(out, baseline_ref):
    parts = {}
    for n in ('b1-baseline', 'b1', 'cp2'):
        p = out / f'phase_{n}.json'
        parts[n] = json.loads(p.read_text()) if p.exists() else None
    allres = []
    for n, v in parts.items():
        if v is None:
            allres.append(dict(name=f'phase-{n}-present', result='INCONCLUSIVE', reason='phase result file missing'))
        else:
            allres += v['results']
    from collections import Counter
    c = Counter(r['result'] for r in allres)
    if c['FAIL'] or c['INCONCLUSIVE']:
        overall = 'FAIL' if c['FAIL'] else 'INCONCLUSIVE'
    elif c['OPEN_OWNER_DECISION']:
        overall = 'PASS_WITH_OPEN_OWNER_DECISION'
    else:
        overall = 'PASS'
    summary = dict(overall=overall, counts=dict(c), head=git('rev-parse', 'HEAD'), branch=git('rev-parse', '--abbrev-ref', 'HEAD'), baseline_ref=baseline_ref,
                   generated_at=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), open_owner_decisions=[OD1_NAME],
                   note='PASS is never claimed for skipped/inconclusive checks; OD-1 is reported separately and is not counted as PASS.')
    (out / 'CP2_QA_RESULTS.json').write_text(json.dumps(dict(summary=summary, phases={k: (v and (v.get('summary') or dict(Counter(r['result'] for r in v['results'])))) for k, v in parts.items()}, results=allres), indent=1, default=str))
    print(json.dumps(summary, indent=1))
    return summary


PHASES = {'b1-baseline': phase_b1_baseline, 'b1': phase_b1, 'cp2': phase_cp2, 'evidence': phase_evidence, 'aggregate': phase_aggregate}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--phase', choices=list(PHASES), required=True)
    ap.add_argument('--out', default=str(ROOT / 'forensics/b2/envelope/cp2/qa'))
    ap.add_argument('--baseline-ref', default=BASELINE_REF_DEFAULT)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    r = PHASES[a.phase](out, a.baseline_ref)
    if a.phase != 'aggregate':
        (out / f'phase_{a.phase}.json').write_text(json.dumps(r, indent=1, default=str))
        bad = [x for x in results if x['result'] in ('FAIL', 'INCONCLUSIVE')]
        print(f'\nphase {a.phase}: {len(results)} results, FAIL/INCONCLUSIVE={len(bad)}')
        sys.exit(1 if bad else 0)
    sys.exit(0 if r['overall'] in ('PASS', 'PASS_WITH_OPEN_OWNER_DECISION') else 1)


if __name__ == '__main__':
    main()
