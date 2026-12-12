#!/usr/bin/env python3
"""B2-CP1B2B -- runtime V-pocket contour and card/pocket alignment forensics.

DIAGNOSIS ONLY / READ-ONLY.  This script never writes to src/, assets/, reference/, qa/ or any
repository file other than its own --output-dir.  It loads the REAL DZEnvelopeEngine through the
repository's own index.html in Chromium (Playwright) at 941x1672, DPR 1, and measures what the
engine actually rasterises.

Independent measurement channels
  A. Canvas clip instrumentation: the real clip() path that _drawPocket hands to Canvas 2D is
     recorded (vertex list + transform) by wrapping CanvasRenderingContext2D methods at runtime.
  B. Pixel transmittance probes.  Every layer composites as source-over, so a pixel is
     result = backdrop * T + C with T = product(1 - alpha_i).  Rendering the same frame over a
     white and a black backdrop gives T = (R_white - R_black) / 255 per pixel, i.e. the exact
     opacity O = 1 - T of whatever is drawn above the backdrop, independent of its colour.
       * pocket probe : card replaced by a white/black slab, pocket drawn (real texture alpha).
       * clip probe   : same, but the pocket texture is replaced by an opaque canvas, so O is the
                        pure rasterised clip coverage (no texture alpha).
       * card probe   : pocket disabled, scene/body/mouth replaced by white/black, so O is the
                        opacity of the card layers.  The default probe zeroes only the translucent
                        shadow/ghost pass (pure card alpha); a second probe keeps it so its reach
                        below the card edge is measured separately.
  C. Composite differencing on the unmodified render (pocket on/off, seal/plants/flap on/off).
No geometry is changed; engine instance methods are wrapped in the page only, and the page is
discarded afterwards.

Reference inputs (not re-derived): CP1B2A notch measurements.
Exit codes: 0 ok, 1 page/runtime error, 2 positive control failed.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import math
import shutil
import subprocess
import sys
import time
import traceback
from importlib import metadata
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

W, H = 941, 1672
TIMES = [1.90, 1.92, 2.04, 2.10, 2.166, 2.40, 2.72, 3.55, 4.40, 6.38, 6.80, 7.14, 7.15, 7.20]
POCKET_IMG_TOP = 850           # BOX.pocket.y in src/engine.js: the pocket bitmap cannot paint above it
COLS = np.arange(80, 852)      # pocket clip spans x=80..852
SAVE_COLS = sorted(set(range(80, 852, 4)) | set(range(380, 561)))
APEX_WINDOW = (440, 510)       # columns around the rounded notch / V apex
MASK_THR = 8                   # per-channel difference regarded as "layer present" in composite masks
ZOOM = dict(x0=380, x1=560, y0=1110, y1=1200, scale=4)
FULL = dict(x0=60, x1=882, y0=780, y1=1260)
# Card-bottom search window.  The upper limit is unchanged; the lower limit is the canvas height (last row = H-1).
# The former hard limit of row 1299 clamped the card bottom wherever the card extends below it (t<=4.40).
CARD_SEARCH_Y0 = 600
CARD_SEARCH_Y1 = H
# vis_row (visible card = card alpha x (1 - pocket opacity)) keeps the ORIGINAL window; it is a different measurement
# and must not change silently.  Columns that touch this limit are now reported (vis_row_columns_at_window_limit).
VIS_ROW_Y0, VIS_ROW_Y1 = 600, 1300

# ----------------------------------------------------------------------------------------------
# Page-side instrumentation (installed once; wraps engine *instance* methods and Canvas prototype)
# ----------------------------------------------------------------------------------------------
INSTALL_JS = r"""
(() => {
  const eng = window.envelopeDemo && window.envelopeDemo.engine;
  if (!eng) throw new Error('window.envelopeDemo.engine missing');
  for (const n of ['_drawPocket','_drawCard','_drawFlap','_drawLip','_drawSeal','seek','render']) {
    if (typeof eng[n] !== 'function') throw new Error('engine method missing: ' + n);
  }
  const P = window.__probe = {mode: {}, rec: {active:false, path:[], clips:[], draws:[]}, last: null, cache: {},
                              assets0: Object.assign({}, eng.assets)};
  const proto = CanvasRenderingContext2D.prototype;
  const wrap = (name, fn) => { const o = proto[name]; proto[name] = function(...a){ fn.call(this, a); return o.apply(this, a); }; };
  const M = (ctx) => { const m = ctx.getTransform(); return [m.a, m.b, m.c, m.d, m.e, m.f]; };
  wrap('beginPath', function(a){ if (P.rec.active) P.rec.path = []; });
  wrap('moveTo',    function(a){ if (P.rec.active) P.rec.path.push(['M', a[0], a[1]]); });
  wrap('lineTo',    function(a){ if (P.rec.active) P.rec.path.push(['L', a[0], a[1]]); });
  wrap('closePath', function(a){ if (P.rec.active) P.rec.path.push(['Z']); });
  for (const n of ['arc','arcTo','rect','bezierCurveTo','quadraticCurveTo','ellipse'])
    wrap(n, function(a){ if (P.rec.active) P.rec.path.push([n]); });
  wrap('clip', function(a){ if (P.rec.active) P.rec.clips.push({path: P.rec.path.slice(), rule: a[0] || 'nonzero', m: M(this)}); });
  wrap('drawImage', function(a){
    if (!P.rec.active) return;
    const s = a[0];
    P.rec.draws.push({src: (s === P.assets0.pocket || s === P.cache.pocketSolid) ? 'pocket' : 'other',
                      w: s.width, h: s.height, args: a.slice(1).map(Number), m: M(this), alpha: this.globalAlpha});
  });
  const mk = (w, h, color) => {
    const k = w + 'x' + h + ':' + color;
    if (!P.cache[k]) {
      const c = document.createElement('canvas'); c.width = w; c.height = h;
      if (color) { const g = c.getContext('2d'); g.fillStyle = color; g.fillRect(0, 0, w, h); }
      P.cache[k] = c;
    }
    return P.cache[k];
  };
  P.cache.pocketSolid = mk(792, 608, '#202020');
  const o = {pocket: eng._drawPocket, card: eng._drawCard, flap: eng._drawFlap, lip: eng._drawLip, seal: eng._drawSeal,
             sample: eng.sample};
  P.orig = o;
  // card-alpha probes zero ONLY the translucent shadow/ghost pass (s.cardShadow is its globalAlpha); geometry is untouched
  eng.sample = function(t) { const s = o.sample.call(this, t); if (P.mode.noCardShadow && s && 'cardShadow' in s) s.cardShadow = 0; return s; };
  eng._drawPocket = function(ctx, t) {
    const m = P.mode; P.last = null;
    if (m.pocket === 'off') return;
    P.rec.active = true; P.rec.path = []; P.rec.clips = []; P.rec.draws = [];
    try {
      ctx.save();
      if (m.pocketShiftY) ctx.translate(0, m.pocketShiftY);
      o.pocket.call(this, ctx, t);
      ctx.restore();
    } finally { P.rec.active = false; }
    P.last = {clips: P.rec.clips, draws: P.rec.draws};
  };
  eng._drawCard = function(ctx, s, t) {
    const m = P.mode;
    if (m.card === 'off') return;
    if (m.card === 'slab') { ctx.save(); ctx.fillStyle = m.slab; ctx.fillRect(-2000, -2000, 5000, 6000); ctx.restore(); return; }
    if (m.cardShiftY) { ctx.save(); ctx.translate(0, m.cardShiftY); o.card.call(this, ctx, s, t); ctx.restore(); return; }
    return o.card.call(this, ctx, s, t);
  };
  eng._drawFlap = function(...a) { if (P.mode.flap === 'off') return; return o.flap.apply(this, a); };
  eng._drawLip  = function(...a) { if (P.mode.lip  === 'off') return; return o.lip.apply(this, a); };
  eng._drawSeal = function(...a) { if (P.mode.seal === 'off') return; return o.seal.apply(this, a); };
  P.apply = (mode) => {
    Object.assign(eng.assets, P.assets0);
    if (mode.backdrop) {
      eng.assets.scene = mk(941, 1672, mode.backdrop);
      eng.assets.body = mk(792, 646, mode.backdrop);
      eng.assets.innerMouth = mk(783, 350, mode.backdrop);
    }
    if (mode.pocketAsset === 'solid') eng.assets.pocket = P.cache.pocketSolid;
    if (mode.plants === 'off') eng.assets.plants = mk(1, 1, null);
    P.mode = mode;
  };
  P.restore = () => { eng.sample = o.sample; eng._drawPocket = o.pocket; eng._drawCard = o.card; eng._drawFlap = o.flap;
                      eng._drawLip = o.lip; eng._drawSeal = o.seal; Object.assign(eng.assets, P.assets0); };
  P.capture = (mode, t, wantRec) => {
    P.apply(mode); P.last = null;
    eng.seek(t);
    const url = eng.canvas.toDataURL('image/png');
    return {url: url, rec: wantRec ? P.last : null, time: eng.time};
  };
  P.canvasInfo = () => {
    const r = eng.canvas.getBoundingClientRect();
    return {w: eng.canvas.width, h: eng.canvas.height, rect: [r.left, r.top, r.width, r.height],
            dpr: window.devicePixelRatio, state: eng.state};
  };
  return 'installed';
})()
"""


# ----------------------------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------------------------
def rnd(v, n=3):
    return None if v is None or (isinstance(v, float) and not math.isfinite(v)) else round(float(v), n)


def clean(o):
    """JSON-safe: numpy -> python, nan/inf -> null, floats rounded."""
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, np.ndarray):
        return clean(o.tolist())
    if isinstance(o, (np.floating, float)):
        return rnd(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o


def stats(a):
    a = np.asarray(a, dtype=float)
    a = a[np.isfinite(a)]
    if a.size == 0:
        return {"n": 0}
    return {"n": int(a.size), "min": rnd(a.min()), "max": rnd(a.max()), "mean": rnd(a.mean()),
            "median": rnd(np.median(a)), "p95_abs": rnd(np.percentile(np.abs(a), 95))}


def sha256(path: Path):
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def mode(**kw):
    base = dict(pocket="on", card="real", flap="on", lip="on", seal="on", plants="on", backdrop=None,
                pocketAsset="real", slab=None, pocketShiftY=0, cardShiftY=0, noCardShadow=False)
    base.update(kw)
    return base


PROBE_OFF = dict(flap="off", lip="off", seal="off", plants="off")


def decode(url: str) -> np.ndarray:
    return np.asarray(Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))).convert("RGB"))


def opacity(white: np.ndarray, black: np.ndarray) -> np.ndarray:
    t = (white.astype(np.float32) - black.astype(np.float32)).mean(axis=2) / 255.0
    return np.clip(1.0 - t, 0.0, 1.0)


class Probe:
    def __init__(self, page):
        self.page = page
        self.captures = 0

    def cap(self, md, t, rec=False):
        r = self.page.evaluate("([m, t, r]) => window.__probe.capture(m, t, r)", [md, t, rec])
        self.captures += 1
        return decode(r["url"]), r["rec"]


# ----------------------------------------------------------------------------------------------
# Edge extraction
# ----------------------------------------------------------------------------------------------
def clip_polyline(rec):
    """Upper chain of the recorded clip polygon, in canvas pixels.  Returns dict."""
    info = {"ok": False}
    if not rec or not rec.get("clips"):
        info["reason"] = "no clip() recorded during _drawPocket"
        return info
    c = rec["clips"][0]
    path, m = c["path"], c["m"]
    unsupported = sorted({p[0] for p in path if p[0] not in ("M", "L", "Z")})
    pts = [(p[1], p[2]) for p in path if p[0] in ("M", "L")]
    a, b, cc, d, e, f = m
    tp = [(a * x + cc * y + e, b * x + d * y + f) for x, y in pts]
    closing = []
    chain = list(tp)
    while chain and chain[-1][1] >= 1400 and len(closing) < 4:
        closing.append(chain.pop())
    xs = np.array([p[0] for p in chain])
    ys = np.array([p[1] for p in chain])
    order = np.argsort(xs, kind="stable")
    xs, ys = xs[order], ys[order]
    keep = np.concatenate([[True], np.diff(xs) > 1e-9])
    info.update(ok=True, transform=m, unsupported_ops=unsupported, clip_count=len(rec["clips"]),
                rule=c["rule"], n_vertices=len(chain), vertices=[[rnd(x, 2), rnd(y, 2)] for x, y in chain],
                closing_points=[[rnd(x, 2), rnd(y, 2)] for x, y in closing[::-1]],
                _xs=xs[keep], _ys=ys[keep])
    info["draws"] = [{"src": dr["src"], "args": dr["args"], "alpha": dr["alpha"],
                      "transform": dr["m"]} for dr in rec.get("draws", [])]
    return info


def clip_y_at(info, cols):
    if not info.get("ok"):
        return np.full(len(cols), np.nan)
    xs, ys = info["_xs"], info["_ys"]
    xc = np.asarray(cols, dtype=float) + 0.5
    y = np.interp(xc, xs, ys)
    y[(xc < xs[0]) | (xc > xs[-1])] = np.nan
    return y


def pocket_edge_area(O, x, hint, shift=0.0):
    """Sub-pixel top edge of a coverage region that rises 0 -> 1 going down (area method)."""
    if not np.isfinite(hint):
        return None, "no_hint"
    top = max(hint, POCKET_IMG_TOP + shift)
    lo = max(0, int(math.floor(hint - 30)))
    hi = min(H - 2, int(math.ceil(top + 30)))
    col = O[lo:hi + 1, x]
    idx = np.nonzero(col >= 0.5)[0]
    if idx.size == 0:
        return None, "no_coverage"
    r = int(idx[0])
    if r < 4:
        return None, "covered_at_window_start"
    yb = min(r + 8, col.size - 1)
    ya = r - 3
    flag = "ok"
    tail = col[min(r + 2, yb):yb + 1]
    if tail.size == 0 or tail.min() < 0.9:
        flag = "not_solid_below_edge"
    if col[:ya + 1].size and col[:ya + 1].max() > 0.1:
        flag = "content_above_edge"
    return float((lo + yb + 1) - col[ya:yb + 1].sum()), flag


def lowest_half_row(O, x, y0=600, y1=1300):
    """Lowest row with O>=0.5 in a column and the sub-pixel crossing (row centres)."""
    col = O[y0:y1, x]
    idx = np.nonzero(col >= 0.5)[0]
    if idx.size == 0:
        return None, None
    r = int(idx[-1])
    b = float(col[r])
    a = float(col[r + 1]) if r + 1 < col.size else 0.0
    y = (r + 0.5) + ((b - 0.5) / (b - a) if b > a else 0.5)
    return y0 + y, y0 + r


def card_bottom_edge(O, x, y0=CARD_SEARCH_Y0, y1=None):
    """Lowest row with O>=0.5 in column x and its sub-pixel crossing (same formula as lowest_half_row).

    Returns (y, row, status).  status is
      "ok"      a card edge with opacity < 0.5 below it was found inside the search window,
      "missing" no row of the column reaches O>=0.5 (card absent in this column) -> y is None,
      "clamped" the lowest row reaches O>=0.5 at the last searched row, so the true edge is at or beyond the
                search limit and is NOT measured -> y is None (the limit is never returned as an edge).
    The search runs to the canvas height by default."""
    y1 = O.shape[0] if y1 is None else min(int(y1), O.shape[0])
    col = O[y0:y1, x]
    idx = np.nonzero(col >= 0.5)[0]
    if idx.size == 0:
        return None, None, "missing"
    r = int(idx[-1])
    if r == col.size - 1:
        return None, y0 + r, "clamped"
    b = float(col[r])
    a = float(col[r + 1])
    y = (r + 0.5) + ((b - 0.5) / (b - a) if b > a else 0.5)
    return y0 + y, y0 + r, "ok"


def card_edge_diag(status, cols=None):
    """Per-measurement search diagnostics: counts, clamped column coordinates, and a run-length record of the
    status of EVERY sampled column ([x_first, x_last, status])."""
    cols = [int(x) for x in (COLS if cols is None else cols)]
    runs = []
    for x, st in zip(cols, status):
        if runs and runs[-1][2] == st and runs[-1][1] == x - 1:
            runs[-1][1] = x
        else:
            runs.append([x, x, st])
    return {"search_rows": [CARD_SEARCH_Y0, CARD_SEARCH_Y1 - 1],
            "sampled_columns": len(cols),
            "found_columns": sum(s == "ok" for s in status),
            "clamped_columns": sum(s == "clamped" for s in status),
            "clamped_column_x": [x for x, s in zip(cols, status) if s == "clamped"],
            "missing_columns": sum(s == "missing" for s in status),
            "status_runs": runs}


def diff_top_edge(D, x, hint, thr=12):
    if not np.isfinite(hint):
        return None
    lo = max(0, int(hint - 30))
    hi = min(H - 5, int(max(hint, POCKET_IMG_TOP) + 30))
    col = D[lo:hi, x] >= thr
    for i in range(col.size - 3):
        if col[i] and col[i + 1] and col[i + 2] and col[i + 3]:
            return float(lo + i)
    return None


def measure_pocket(pr: Probe, t, shift=0.0, off=False, hint=None, real=False):
    """Pixel-derived pocket edge per COLS.  real=True keeps the pocket texture alpha."""
    base = dict(card="slab", pocketShiftY=shift, **PROBE_OFF)
    if off:
        base["pocket"] = "off"
    if real:
        mw, mk_ = mode(slab="#ffffff", **base), mode(slab="#000000", **base)
    else:
        mw, mk_ = mode(slab="#ffffff", pocketAsset="solid", **base), mode(slab="#000000", pocketAsset="solid", **base)
    w, rec = pr.cap(mw, t, rec=not off)
    k, _ = pr.cap(mk_, t)
    O = opacity(w, k)
    info = clip_polyline(rec) if not off else {"ok": False}
    cy = clip_y_at(info, COLS) if not off else (np.asarray(hint) + shift if hint is not None else np.full(len(COLS), np.nan))
    edge = np.full(len(COLS), np.nan)
    flags = []
    for i, x in enumerate(COLS):
        e, fl = pocket_edge_area(O, int(x), cy[i] if np.isfinite(cy[i]) else np.nan, shift)
        flags.append(fl)
        if e is not None:
            edge[i] = e
    return {"O": O, "info": info, "clip_y": cy, "edge": edge, "flags": flags}


def measure_card(pr: Probe, t, shift=0.0, off=False, shadow=False):
    """Card opacity map and lowest-row boundary.  shadow=False zeroes the translucent shadow/ghost pass
    (pure card alpha); shadow=True keeps the engine's real shadow pass."""
    base = dict(pocket="off", cardShiftY=shift, noCardShadow=not shadow, **PROBE_OFF)
    if off:
        base["card"] = "off"
    w, _ = pr.cap(mode(backdrop="#ffffff", **base), t)
    k, _ = pr.cap(mode(backdrop="#000000", **base), t)
    O = opacity(w, k)
    bottom = np.full(len(COLS), np.nan)
    row = np.full(len(COLS), np.nan)
    status = []
    for i, x in enumerate(COLS):
        y, r, st = card_bottom_edge(O, int(x))
        status.append(st)
        if st == "ok":                      # clamped / missing columns stay NaN: never a window-limit value
            bottom[i], row[i] = y, r
    return {"O": O, "bottom": bottom, "row": row, "status": status}


def luma(a):
    return 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]


def sample_y(L, x, y):
    y0 = int(math.floor(y))
    f = y - y0
    if y0 < 0 or y0 + 1 >= L.shape[0]:
        return np.nan
    return L[y0, x] * (1 - f) + L[y0 + 1, x] * f


def rim_contrast(img, trace, xr=(420, 520), off=8):
    L = luma(img.astype(np.float32))
    vals = []
    for x, y in trace:
        if y is None or not (xr[0] <= x <= xr[1]):
            continue
        c, a, b = sample_y(L, int(x), y), sample_y(L, int(x), y - off), sample_y(L, int(x), y + off)
        if np.isfinite(c) and np.isfinite(a) and np.isfinite(b):
            vals.append(c - 0.5 * (a + b))
    return rnd(np.mean(vals), 2) if vals else None


# ----------------------------------------------------------------------------------------------
# Per-time measurement
# ----------------------------------------------------------------------------------------------
def measure_time(pr: Probe, t, refs, baked, outdir: Path, diag: Path):
    t0 = time.time()
    pk = measure_pocket(pr, t, real=False)       # pure clip coverage
    pr_real = measure_pocket(pr, t, real=True)   # clip x texture alpha
    cd = measure_card(pr, t)                    # pure card alpha boundary
    cg = measure_card(pr, t, shadow=True)       # with the real translucent shadow/ghost pass
    clip_y = pk["clip_y"]

    # composite family (unmodified render + single-layer removals)
    F0, _ = pr.cap(mode(), t)
    F1, _ = pr.cap(mode(pocket="off"), t)
    Fns, _ = pr.cap(mode(seal="off"), t)
    Fnp, _ = pr.cap(mode(plants="off"), t)
    Fnf, _ = pr.cap(mode(flap="off", lip="off"), t)
    seal_m = np.abs(F0.astype(int) - Fns.astype(int)).max(axis=2) > MASK_THR
    plants_m = np.abs(F0.astype(int) - Fnp.astype(int)).max(axis=2) > MASK_THR
    flap_m = np.abs(F0.astype(int) - Fnf.astype(int)).max(axis=2) > MASK_THR
    D = np.abs(F0.astype(int) - F1.astype(int)).max(axis=2)

    n = len(COLS)
    diff_top = np.full(n, np.nan)
    occl = {"seal": np.zeros(n, bool), "plants": np.zeros(n, bool), "flap_lip": np.zeros(n, bool)}
    vis_row = np.full(n, np.nan)
    vis_at_limit = []
    vis = cd["O"] * (1.0 - pr_real["O"])
    for i, x in enumerate(COLS):
        x = int(x)
        d = diff_top_edge(D, x, clip_y[i])
        if d is not None:
            diff_top[i] = d
        e = pr_real["edge"][i]
        if np.isfinite(e):
            r0, r1 = int(e) - 3, int(e) + 4
            occl["seal"][i] = bool(seal_m[r0:r1, x].any())
            occl["plants"][i] = bool(plants_m[r0:r1, x].any())
            occl["flap_lip"][i] = bool(flap_m[r0:r1, x].any())
        _, vr = lowest_half_row(vis, x, VIS_ROW_Y0, VIS_ROW_Y1)
        if vr is not None:
            vis_row[i] = vr
            if vr == VIS_ROW_Y1 - 1:
                vis_at_limit.append(x)

    clip_px = pk["edge"]
    real_px = pr_real["edge"]
    card_b = cd["bottom"]
    ghost_extra = cg["bottom"] - cd["bottom"]    # extra opacity>=0.5 reach below the card alpha edge caused by the shadow pass
    gap = real_px - card_b                      # >0 exposed gap, <0 card tucked under pocket
    slope = np.gradient(clip_y, COLS + 0.5)
    perp = gap / np.sqrt(1.0 + slope ** 2)

    # --- agreement of the two independent channels (instrumentation vs pixels) -----------
    inner = (COLS >= 100) & (COLS <= 830)
    agree = (clip_px - clip_y)[inner]
    ok_flags = np.array([f == "ok" for f in pk["flags"]])

    # --- runtime vs baked texture notch -----------------------------------------------------
    bx = np.array([x for x, y in baked if y is not None and COLS[0] <= x <= COLS[-1]])
    by = np.array([y for x, y in baked if y is not None and COLS[0] <= x <= COLS[-1]], dtype=float)
    idx = bx - COLS[0]
    d_clip = by - clip_y[idx]                   # >0: baked rim lies below the clip edge (so it is painted)
    d_real = by - real_px[idx]
    apex_i = np.nanargmax(np.where((COLS >= APEX_WINDOW[0]) & (COLS <= APEX_WINDOW[1]), clip_y, np.nan))
    baked_bottom_i = int(np.nanargmax(by))
    rim_painted = d_real > 1.0
    bt = [(int(x), float(y)) for x, y in baked if y is not None]
    rim_c = rim_contrast(F0, bt)

    # --- card / pocket alignment ----------------------------------------------------------
    both = np.isfinite(gap)
    win = (COLS >= APEX_WINDOW[0]) & (COLS <= APEX_WINDOW[1])
    gap_cols = both & (gap > 1.0)
    over_cols = both & (gap < -1.0)
    area_gap = float(np.nansum(np.where(both & (gap > 0), gap, 0.0)))
    area_over = float(np.nansum(np.where(both & (gap < 0), -gap, 0.0)))
    # colour actually shown inside exposed gaps (real composite)
    gap_px_rgb, gap_seal, gap_flap, gap_plants, gap_n = [], 0, 0, 0, 0
    for i in np.nonzero(gap_cols)[0]:
        x = int(COLS[i])
        for y in range(int(math.ceil(card_b[i])), int(math.floor(real_px[i]))):
            if 0 <= y < H:
                gap_n += 1
                gap_px_rgb.append(F0[y, x])
                gap_seal += int(seal_m[y, x]); gap_flap += int(flap_m[y, x]); gap_plants += int(plants_m[y, x])
    gap_rgb = np.mean(gap_px_rgb, axis=0).round(1).tolist() if gap_px_rgb else None

    # --- comparison with Ref07 (rounded tip) at t >= 7.14 ----------------------------------
    ref07 = None
    r7 = refs.get("07") or {}
    contour = (r7.get("card_envelope_boundary") or {}).get("lower_boundary_x_y_every_4px")
    if contour and t >= 7.14:
        pairs = [(int(x), int(y)) for x, y in contour if 130 <= x <= 798]
        dev = np.array([vis_row[x - COLS[0]] - y if COLS[0] <= x <= COLS[-1] and np.isfinite(vis_row[x - COLS[0]]) else np.nan
                        for x, y in pairs])
        tipx = [(x, y) for x, y in pairs if 465 <= x <= 483]
        tip_dev = np.array([vis_row[x - COLS[0]] - y for x, y in tipx], dtype=float)
        ref07 = {"engine_minus_ref_lowest_row_all_130_798": stats(dev),
                 "engine_minus_ref_lowest_row_notch_440_510": stats([d for (x, y), d in zip(pairs, dev) if 440 <= x <= 510]),
                 "engine_minus_ref_lowest_row_tip_465_483": stats(tip_dev),
                 "engine_lowest_visible_card_row_in_tip_465_483": float(np.nanmax(vis_row[(COLS >= 465) & (COLS <= 483)])),
                 "ref07_lowest_y": (r7.get("card_envelope_boundary") or {}).get("lowest_y"),
                 "ref07_rounded_tip": (r7.get("card_envelope_boundary") or {}).get("rounded_tip"),
                 "ref07_notch_bottom_xy": (r7.get("notch") or {}).get("bottom_xy")}

    # --- overlays ---------------------------------------------------------------------------
    make_overlays(t, F0, F1, clip_y, real_px, card_b, baked, refs, diag)

    cols_idx = [int(x - COLS[0]) for x in SAVE_COLS if COLS[0] <= x <= COLS[-1]]
    edge_json = {
        "t": t,
        "clip_path": {k: v for k, v in pk["info"].items() if not k.startswith("_")},
        "clip_path_vs_pixel_clip_edge": {"deviation_px_x100_830": stats(agree),
                                         "columns_flag_ok": int(ok_flags.sum()),
                                         "flag_counts": {f: pk["flags"].count(f) for f in sorted(set(pk["flags"]))}},
        "columns": [int(COLS[i]) for i in cols_idx],
        "clip_path_y": clean([clip_y[i] for i in cols_idx]),
        "clip_edge_pixel_y": clean([clip_px[i] for i in cols_idx]),
        "pocket_edge_real_texture_y": clean([real_px[i] for i in cols_idx]),
        "composite_diff_top_y": clean([diff_top[i] for i in cols_idx]),
        "apex_clip": {"x": int(COLS[apex_i]), "y": rnd(clip_y[apex_i])},
        "apex_clip_pixel_y": rnd(clip_px[apex_i]),
        "runtime_vs_baked_notch": {
            "baked_columns": int(bx.size), "baked_bottom_xy": [int(bx[baked_bottom_i]), rnd(by[baked_bottom_i])],
            "baked_minus_clip_path_y": stats(d_clip), "baked_minus_real_pocket_edge_y": stats(d_real),
            "baked_minus_clip_path_y_at_apex_column": rnd(by[np.argmin(np.abs(bx - COLS[apex_i]))] - clip_y[apex_i]),
            "columns_where_baked_rim_painted_below_edge": int(rim_painted.sum()),
            "columns_where_baked_rim_clipped_away": int((~rim_painted).sum()),
            "rim_luma_contrast_in_composite_x420_520": rim_c},
        "occlusion_of_pocket_edge_columns": {k: int(v.sum()) for k, v in occl.items()},
        "composite_diff_columns_detected": int(np.isfinite(diff_top).sum()),
        "composite_diff_vs_clip_path": stats((diff_top - clip_y)[np.isfinite(diff_top)]),
    }
    align_json = {
        "t": t,
        "columns": edge_json["columns"],
        "card_bottom_y": clean([card_b[i] for i in cols_idx]),
        "pocket_edge_real_texture_y": clean([real_px[i] for i in cols_idx]),
        "gap_px_vertical": clean([gap[i] for i in cols_idx]),
        "gap_px_perpendicular": clean([perp[i] for i in cols_idx]),
        "visible_card_lowest_row": clean([vis_row[i] for i in cols_idx]),
        "summary": {
            "columns_with_card_and_pocket_edge": int(both.sum()),
            "gap_vertical_all": stats(gap[both]),
            "gap_vertical_notch_window_440_510": stats(gap[both & win]),
            "columns_exposed_gap_gt1px": int(gap_cols.sum()),
            "columns_card_tucked_under_pocket_gt1px": int(over_cols.sum()),
            "exposed_gap_area_px2": rnd(area_gap, 1), "card_under_pocket_area_px2": rnd(area_over, 1),
            "max_gap_px": rnd(np.nanmax(np.where(both, gap, np.nan))) if both.any() else None,
            "max_gap_x": int(COLS[np.nanargmax(np.where(both, gap, np.nan))]) if both.any() else None,
            "exposed_gap_pixels": gap_n, "exposed_gap_mean_rgb_in_composite": gap_rgb,
            "exposed_gap_pixels_covered_by_seal": gap_seal, "by_flap_or_lip": gap_flap, "by_plants": gap_plants,
            "card_columns_with_alpha_boundary": int(np.isfinite(card_b).sum()),
            "card_edge_search": {
                "card_alpha": card_edge_diag(cd["status"]),
                "card_alpha_with_shadow_pass": card_edge_diag(cg["status"]),
                "vis_row_window_rows": [VIS_ROW_Y0, VIS_ROW_Y1 - 1],
                "vis_row_columns_at_window_limit": vis_at_limit},
            "shadow_ghost_extra_reach_below_card_alpha_edge_px": stats(ghost_extra),
            "apex_card_bottom_in_notch_window": rnd(np.nanmax(np.where(win, card_b, np.nan))) if np.isfinite(card_b[win]).any() else None,
            "apex_pocket_edge_in_notch_window": rnd(np.nanmax(np.where(win, real_px, np.nan))) if np.isfinite(real_px[win]).any() else None,
        },
        "ref07_comparison": ref07,
        "ref07_comparison_basis": "visible card = pure card alpha (shadow pass excluded) x (1 - pocket opacity)",
        "confidence": ("high where flag=ok and no occluder in the edge band; see occlusion_of_pocket_edge_columns "
                       "in runtime_edge_measurements.json"),
    }
    return edge_json, align_json, round(time.time() - t0, 2)


# ----------------------------------------------------------------------------------------------
# Diagnostics images
# ----------------------------------------------------------------------------------------------
def _lines(draw, xs, ys, colour, S, x0, y0, dot=False, off=0.5):
    pts = [((x + off - x0) * S, (y - y0) * S) for x, y in zip(xs, ys) if np.isfinite(y)]
    if dot:
        for px, py in pts:
            draw.ellipse([px - 1.5, py - 1.5, px + 1.5, py + 1.5], fill=colour)
    elif len(pts) > 1:
        draw.line(pts, fill=colour, width=1)


def make_overlays(t, F0, F1, clip_y, real_px, card_b, baked, refs, diag: Path):
    tag = f"t{t:.3f}"
    for name, box in (("overlay_full", FULL), ("overlay_notch", ZOOM)):
        S = box.get("scale", 1)
        crop = Image.fromarray(F0[box["y0"]:box["y1"], box["x0"]:box["x1"]])
        if S != 1:
            crop = crop.resize((crop.width * S, crop.height * S), Image.NEAREST)
        d = ImageDraw.Draw(crop)
        cols = COLS
        _lines(d, cols, clip_y, (0, 255, 255), S, box["x0"], box["y0"])                    # cyan: instrumented clip path
        _lines(d, cols, real_px, (255, 255, 0), S, box["x0"], box["y0"], dot=(S > 1))      # yellow: pixel pocket edge
        _lines(d, cols, card_b, (255, 0, 255), S, box["x0"], box["y0"], dot=(S > 1))        # magenta: card alpha bottom
        bx = [x for x, y in baked if y is not None]
        by = [y + 0.5 for x, y in baked if y is not None]
        _lines(d, bx, by, (0, 255, 0), S, box["x0"], box["y0"], dot=(S > 1))                 # green: baked texture notch
        r7 = refs.get("07") or {}
        if t >= 7.14:
            cont = (r7.get("card_envelope_boundary") or {}).get("lower_boundary_x_y_every_4px") or []
            _lines(d, [x for x, y in cont], [y + 1.0 for x, y in cont], (255, 255, 255), S, box["x0"], box["y0"], dot=True)
            tr = (r7.get("notch") or {}).get("trace_x_y") or []
            _lines(d, [x for x, y in tr if y is not None], [y + 0.5 for x, y in tr if y is not None], (255, 140, 0), S,
                   box["x0"], box["y0"], dot=(S > 1))
        d.rectangle([0, 0, crop.width, 12], fill=(0, 0, 0))
        d.text((2, 0), f"{tag} cyan=clip path  yellow=pocket edge px  magenta=card alpha bottom  green=baked notch"
                       + ("  white=Ref07 card  orange=Ref07 notch" if t >= 7.14 else ""), fill=(255, 255, 255))
        crop.save(diag / f"{name}_{tag}.png", optimize=True)
    # before / after pocket (left: pocket disabled, right: pocket enabled) at the notch
    b = ZOOM
    S = 3
    pair = []
    for im, lab in ((F1, "pocket OFF"), (F0, "pocket ON")):
        c = Image.fromarray(im[b["y0"]:b["y1"], b["x0"]:b["x1"]]).resize(((b["x1"] - b["x0"]) * S, (b["y1"] - b["y0"]) * S), Image.NEAREST)
        ImageDraw.Draw(c).text((2, 0), f"{tag} {lab}", fill=(255, 255, 255))
        pair.append(c)
    sheet = Image.new("RGB", (pair[0].width * 2 + 4, pair[0].height), (40, 40, 40))
    sheet.paste(pair[0], (0, 0))
    sheet.paste(pair[1], (pair[0].width + 4, 0))
    sheet.save(diag / f"before_after_pocket_{tag}.png", optimize=True)


def contact_sheet(diag: Path, times, prefix, out_name, cell_w=480):
    ims = []
    for t in times:
        p = diag / f"{prefix}_t{t:.3f}.png"
        if p.exists():
            im = Image.open(p).convert("RGB")
            ims.append(im.resize((cell_w, int(im.height * cell_w / im.width)), Image.LANCZOS))
    if not ims:
        return
    ncol = 3
    cell_h = max(i.height for i in ims)
    nrow = math.ceil(len(ims) / ncol)
    sheet = Image.new("RGB", (ncol * cell_w, nrow * cell_h), (30, 30, 30))
    for k, im in enumerate(ims):
        sheet.paste(im, ((k % ncol) * cell_w, (k // ncol) * cell_h))
    sheet.save(diag / out_name, optimize=True)


# ----------------------------------------------------------------------------------------------
# Positive controls
# ----------------------------------------------------------------------------------------------
def evaluate_card_shift(cb, cs, shift=5.0):
    """Card-shift positive control on two measure_card() results (baseline, shifted).  Returns (passed, details).

    Validity precondition: every column that carries card opacity in either measurement (status != "missing") must
    hold a valid, unclamped edge in BOTH.  Columns missing in both are outside the card and are only counted.
    If the precondition fails the control is invalid (passed=False, valid=False) and NO displacement is computed.
    Acceptance thresholds are unchanged: >300 columns, |median-shift|<0.3 px, p95|error|<0.6 px."""
    sb, ss = np.asarray(cb["status"]), np.asarray(cs["status"])
    present = (sb != "missing") | (ss != "missing")
    bad = present & ((sb != "ok") | (ss != "ok"))
    det = {"shift_px": shift, "baseline_edge_diag": card_edge_diag(list(sb)), "shifted_edge_diag": card_edge_diag(list(ss)),
           "columns_present": int(present.sum()), "columns_absent_in_both": int((~present).sum())}
    if not present.any() or bad.any():
        if not present.any():
            reason = "no card columns found in baseline or shifted measurement"
        else:
            reason = ("invalid precondition: %d sampled column(s) clamped (baseline %d, shifted %d) or without a valid edge "
                      "in both measurements; displacement not computed" % (
                          int(bad.sum()), int((sb == "clamped").sum()), int((ss == "clamped").sum())))
        det.update(valid=False, reason=reason, invalid_column_x=[int(x) for x in COLS[bad]])
        return False, det
    ok2 = present
    delta = (cs["bottom"] - cb["bottom"])[ok2]
    p95 = float(np.percentile(np.abs(delta - shift), 95)) if delta.size else None
    mx = float(np.max(np.abs(delta - shift))) if delta.size else None
    passed = delta.size > 300 and abs(np.median(delta) - shift) < 0.3 and p95 is not None and p95 < 0.6
    det.update(valid=True, columns=int(delta.size), median_delta=np.median(delta) if delta.size else None,
               p95_abs_error=p95, max_abs_error=mx)
    return bool(passed), det


def run_controls(pr: Probe, ts=(4.40, 7.15)):
    res = []

    def rec(name, t, passed, **kw):
        res.append({"control": name, "t": t, "pass": bool(passed), **clean(kw)})

    for t in ts:
        base = measure_pocket(pr, t)
        again = measure_pocket(pr, t)
        dd = np.nanmax(np.abs(base["edge"] - again["edge"]))
        rec("determinism_repeat_identical", t, dd < 0.01, max_abs_diff_px=dd)
        valid = np.array([f == "ok" for f in base["flags"]]) & (base["clip_y"] > 880)
        for sh in (6.0, 0.5):
            sft = measure_pocket(pr, t, shift=sh)
            ok2 = valid & np.array([f == "ok" for f in sft["flags"]])
            delta = (sft["edge"] - base["edge"])[ok2]
            cdelta = (sft["clip_y"] - base["clip_y"])[np.isfinite(sft["clip_y"]) & np.isfinite(base["clip_y"])]
            tol_med, tol_p95 = (0.15, 0.4) if sh >= 1 else (0.12, 0.3)
            ok = delta.size >= 300 and abs(np.median(delta) - sh) < tol_med and np.percentile(np.abs(delta - sh), 95) < tol_p95
            rec(f"pocket_shift_{sh}px_pixel_edge_follows", t, ok, columns=int(delta.size),
                median_delta=np.median(delta) if delta.size else None, p95_abs_error=np.percentile(np.abs(delta - sh), 95) if delta.size else None)
            rec(f"pocket_shift_{sh}px_instrumented_clip_follows", t, cdelta.size > 300 and abs(np.median(cdelta) - sh) < 1e-3,
                median_delta=np.median(cdelta) if cdelta.size else None)
        off = measure_pocket(pr, t, off=True, hint=base["clip_y"])
        rec("pocket_missing_boundary_not_detected", t, int(np.isfinite(off["edge"]).sum()) == 0 and float(off["O"][700:1300].max()) < 0.05,
            detected_columns=int(np.isfinite(off["edge"]).sum()), max_opacity_rows700_1300=float(off["O"][700:1300].max()))
        cb = measure_card(pr, t)
        cs = measure_card(pr, t, shift=5.0)
        passed, det = evaluate_card_shift(cb, cs, 5.0)
        rec("card_shift_5px_edge_follows", t, passed, **det)
        co = measure_card(pr, t, off=True)
        rec("card_missing_boundary_not_detected", t, int(np.isfinite(co["bottom"]).sum()) == 0 and float(co["O"][700:1300].max()) < 0.05,
            detected_columns=int(np.isfinite(co["bottom"]).sum()), max_opacity_rows700_1300=float(co["O"][700:1300].max()))
    return res


# ----------------------------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------------------------
def load_json(p: Path):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--output-dir", default="forensics/b2/envelope/runtime_geometry/output")
    ap.add_argument("--times", default=None, help="comma list (default: the CP1B2B timestamp set)")
    ap.add_argument("--skip-controls", action="store_true")
    args = ap.parse_args()
    root = Path(args.repo_root).resolve()
    out = Path(args.output_dir)
    if not out.is_absolute():
        out = root / out
    if out.exists():
        shutil.rmtree(out)
    diag = out / "diagnostics"
    diag.mkdir(parents=True)
    times = [float(x) for x in args.times.split(",")] if args.times else TIMES
    started = time.time()
    status = {"milestone": "B2-CP1B2B", "ok": False}

    sys.path.insert(0, str(root / "qa"))
    from _browser import launch, serve  # repo's own helper

    cp = root / "forensics/b2/envelope/pixel_measurements/output"
    env_j = load_json(cp / "envelope_pixel_measurements.json") or {}
    notch_j = load_json(cp / "notch_reference_measurements.json") or {}
    refs = notch_j.get("references", {})
    baked = (env_j.get("texture_notch", {}).get("front-pocket", {}) or {}).get("trace_x_y") or []
    if not baked:
        baked = (refs.get("04", {}).get("notch", {}) or {}).get("trace_x_y") or []
        status["baked_notch_source"] = "FALLBACK ref04 notch trace (pocket texture trace missing)"
    else:
        status["baked_notch_source"] = "CP1B2A texture_notch.front-pocket.trace_x_y"
    baked = [(int(x), y) for x, y in baked]

    page_events = []
    srv, base = serve(root)
    edge_all, align_all, timing = [], [], {}
    try:
        with sync_playwright() as pw:
            browser = launch(pw)
            ctx = browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=1)
            page = ctx.new_page()
            page.on("pageerror", lambda e: page_events.append({"type": "pageerror", "text": str(e)}))
            page.on("console", lambda m: page_events.append({"type": "console." + m.type, "text": m.text,
                                                             "location": m.location}))
            page.on("requestfailed", lambda r: page_events.append({"type": "requestfailed", "text": r.url}))
            page.goto(base + "/index.html")
            page.wait_for_function("window.envelopeDemo && window.envelopeDemo.engine.state === 'ready'", timeout=30000)
            page.add_style_tag(content=(
                ".controls,.replay-button,.debug-panel{display:none!important}"
                "#envelope-canvas{position:fixed!important;left:0!important;top:0!important;right:auto!important;bottom:auto!important;"
                "width:941px!important;height:1672px!important;max-width:none!important;max-height:none!important;"
                "min-width:0!important;min-height:0!important;margin:0!important;transform:none!important;inset:0 auto auto 0!important}"))
            page.evaluate("window.envelopeDemo.engine.resize()")
            page.evaluate(INSTALL_JS)
            cinfo = page.evaluate("window.__probe.canvasInfo()")
            status["canvas"] = cinfo
            if cinfo["w"] != W or cinfo["h"] != H or abs(cinfo["rect"][2] - W) > 0.01 or abs(cinfo["rect"][3] - H) > 0.01:
                raise RuntimeError(f"canvas is not 941x1672 at DPR1: {cinfo}")
            pr = Probe(page)
            for t in times:
                e, a, sec = measure_time(pr, t, refs, baked, out, diag)
                edge_all.append(e)
                align_all.append(a)
                timing[f"{t:.3f}"] = sec
                print(f"t={t:.3f} done in {sec}s", flush=True)
            controls = [] if args.skip_controls else run_controls(pr)
            status["captures"] = pr.captures
            browser.close()
    finally:
        srv.shutdown()

    # reference rim contrast (indicative; Ref07 image and the engine at 7.15 on the Ref07 notch trace)
    extra = {}
    try:
        r07 = np.asarray(Image.open(root / "reference/07.webp").convert("RGB"))
        tr7 = [(int(x), y) for x, y in (refs.get("07", {}).get("notch", {}) or {}).get("trace_x_y", []) if y is not None]
        extra["rim_contrast_ref07_image_on_ref07_notch"] = rim_contrast(r07, tr7)
        extra["rim_contrast_ref07_image_on_baked_notch"] = rim_contrast(r07, [(x, y) for x, y in baked if y is not None])
    except Exception as exc:  # noqa: BLE001
        extra["rim_contrast_error"] = repr(exc)

    contact_sheet(diag, times, "overlay_notch", "contact_sheet_notch_overlays.png")
    contact_sheet(diag, times, "before_after_pocket", "contact_sheet_before_after_pocket.png", cell_w=640)

    controls_ok = all(c["pass"] for c in controls) if controls else None
    errs = [e for e in page_events if e["type"] in ("pageerror", "requestfailed") or e["type"] == "console.error"]

    (out / "runtime_edge_measurements.json").write_text(json.dumps(clean({
        "milestone": "B2-CP1B2B", "coordinate_system": "941x1672 scene px, DPR 1; edge y in continuous pixel-edge "
        "coordinates (row r spans [r,r+1)); baked-notch trace uses CP1B2A index coordinates (row centre = integer)",
        "method": __doc__.split("Independent measurement channels")[1].split("No geometry")[0].strip(),
        "times": times, "per_time": edge_all}), indent=1))
    (out / "card_pocket_alignment.json").write_text(json.dumps(clean({
        "milestone": "B2-CP1B2B", "sign_convention": "gap = pocket_edge_y - card_alpha_bottom_y; >0 exposed gap, <0 card tucked under pocket",
        "per_time": align_all}), indent=1))
    (out / "positive_controls.json").write_text(json.dumps(clean({"all_pass": controls_ok, "controls": controls}), indent=1))
    (out / "page_console_report.json").write_text(json.dumps(clean({
        "event_count": len(page_events), "error_count": len(errs), "events": page_events}), indent=1))

    def git(*a):
        try:
            return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, timeout=20).stdout.strip()
        except Exception:  # noqa: BLE001
            return None

    status.update(
        ok=(not errs) and (controls_ok is not False),
        page_errors=len(errs), controls_all_pass=controls_ok, elapsed_s=round(time.time() - started, 1),
        timing_s=timing, times=times, git_head=git("rev-parse", "HEAD"),
        versions={"python": sys.version.split()[0], "numpy": np.__version__, "pillow": Image.__version__,
                  "playwright": metadata.version("playwright")},
        inputs_sha256={p: sha256(root / p) for p in ["src/engine.js", "index.html", "assets/front-pocket.webp",
                                                      "assets/invitation-card-rect.webp", "assets/envelope-body-open.webp",
                                                      "reference/07.webp",
                                                      "forensics/b2/envelope/pixel_measurements/output/notch_reference_measurements.json",
                                                      "forensics/b2/envelope/pixel_measurements/output/envelope_pixel_measurements.json"]},
        extra=extra,
        limitations=[
            "Clip instrumentation records the polygon vertices given to Canvas clip(); rasterisation (antialiasing) is "
            "implementation-defined, which is why the pixel clip probe is measured separately.",
            "Opacity maps assume source-over compositing (linear in the backdrop); filters/blend modes would break this. "
            "The card alpha probe zeroes the translucent shadow pass (s.cardShadow=0); the shadow pass reach is measured by a "
            "second probe. card_bottom uses the O=0.5 crossing, accurate to ~0.1-0.5 px on slanted edges.",
            "Pocket edge above y=850 is not paintable (pocket bitmap top); those columns measure the bitmap top, not the clip.",
            "Body and pocket textures share RGB, so where no card lies behind the pocket the clip edge has no visible "
            "effect; composite_diff_top_y is therefore defined only where the card is behind the pocket.",
            "Probe frames disable seal, plants and flap/lip to isolate geometry; their real occlusion is reported through "
            "composite single-layer-removal masks (threshold %d levels)." % MASK_THR,
            "Ref07 comparison uses CP1B2A integer lowest-row convention (+-1 px antialias uncertainty).",
            "Card-bottom search spans rows 600..1671 (canvas height). A column whose card opacity is >=0.5 at row 1671 is "
            "reported as clamped (NaN, never a limit value). vis_row keeps its original 600..1299 window; columns at that "
            "limit are listed in card_edge_search.vis_row_columns_at_window_limit.",
        ])
    (out / "runtime_geometry_summary.json").write_text(json.dumps(clean(status), indent=1))
    print(json.dumps(clean({k: status[k] for k in ("ok", "page_errors", "controls_all_pass", "elapsed_s", "captures")}), indent=1))
    if errs:
        sys.exit(1)
    if controls_ok is False:
        sys.exit(2)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        sys.exit(1)
