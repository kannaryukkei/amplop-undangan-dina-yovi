"""B1 input audit (read-only). Reproducible measurements for the scene-static reconstruction spec.
Usage: python qa/analyze_b1_inputs.py [--json out.json]
Only metrics that proved reliable are included; color-threshold envelope/foliage segmentation was tried and rejected
(see docs/B1_CAPABILITY_AND_SPEC.md, 'Measurement caveats')."""
import hashlib, json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
KEYS = ['01', '02', '03', '04', '05', '06', '07']
ASSETS = ['scene-static', 'foreground-plants', 'envelope-body-open', 'front-pocket',
          'flap-front', 'flap-back', 'inner-mouth', 'invitation-card-rect', 'dz-seal']
TOP = slice(0, 300)          # band above any envelope pixel (flap-back starts at y=442)

def load(p, mode): return np.asarray(Image.open(ROOT / p).convert(mode)).astype(np.float32)
def edges(g): return np.abs(np.diff(g, axis=1))[:-1] + np.abs(np.diff(g, axis=0))[:, :-1]
def shift(a, b):
    R = np.fft.fft2(a) * np.conj(np.fft.fft2(b)); R /= np.abs(R) + 1e-6
    r = np.fft.ifft2(R).real; y, x = np.unravel_index(r.argmax(), r.shape)
    return (int(x - a.shape[1] if x > a.shape[1] // 2 else x), int(y - a.shape[0] if y > a.shape[0] // 2 else y))

out = {'inventory': {}, 'keyframes': {}, 'scene_vs_02': {}, 'alpha': {}}
for rel in [f'reference/{k}.webp' for k in KEYS] + ['reference/master.webp'] + [f'assets/{a}.webp' for a in ASSETS]:
    p = ROOT / rel; im = Image.open(p)
    out['inventory'][rel] = dict(size=list(im.size), mode=im.mode, bytes=p.stat().st_size,
                                 sha256=hashlib.sha256(p.read_bytes()).hexdigest()[:16])
g = {k: load(f'reference/{k}.webp', 'L')[TOP] for k in KEYS}
c = {k: load(f'reference/{k}.webp', 'RGB')[TOP] for k in KEYS}
for k in KEYS:
    out['keyframes'][k] = dict(
        shift_vs_02=shift(g[k], g['02']),
        gain_to_match_02=[round(float(c['02'][..., i].mean() / c[k][..., i].mean()), 3) for i in range(3)],
        edge_corr_vs_02=round(float(np.corrcoef(edges(g[k]).ravel(), edges(g['02']).ravel())[0, 1]), 3),
        mean_abs_diff_vs_02=round(float(np.abs(g[k] - g['02']).mean()), 1))
sc = load('assets/scene-static.webp', 'L')[TOP]
out['scene_vs_02'] = dict(edge_corr=round(float(np.corrcoef(edges(sc).ravel(), edges(g['02']).ravel())[0, 1]), 3),
                          mean_abs_diff=round(float(np.abs(sc - g['02']).mean()), 1))
for a in ASSETS:
    al = np.asarray(Image.open(ROOT / f'assets/{a}.webp').convert('RGBA').getchannel('A'))
    opaque = al > 200; holes = ndi.binary_fill_holes(opaque) & ~opaque
    lab, n = ndi.label(holes); comps = []
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        px = int((lab[sl] == i).sum())
        if px >= 40: comps.append(dict(px=px, x=[sl[1].start, sl[1].stop], y=[sl[0].start, sl[0].stop]))
    out['alpha'][a] = dict(opaque_pct=round(100 * float(opaque.mean()), 1), interior_holes=comps)
txt = json.dumps(out, indent=1)
if '--json' in sys.argv: Path(sys.argv[sys.argv.index('--json') + 1]).write_text(txt)
print(txt)
