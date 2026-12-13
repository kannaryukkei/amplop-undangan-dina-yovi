from pathlib import Path
import base64
import subprocess
import sys

root = Path(__file__).parent

# Ensure deterministic B2 D2/D3 runtime assets exist before bundling.
required_generated = [
    (root / 'assets' / 'invitation-card-shadow.webp', root / 'qa' / 'build_d2_rectangular_card.py'),
    (root / 'assets' / 'hold-rim-ref07.webp', root / 'qa' / 'build_d3_hold_rim.py'),
]
for asset_path, builder in required_generated:
    if not asset_path.is_file():
        subprocess.run([sys.executable, str(builder)], cwd=root, check=True)

html = (root / 'index.html').read_text(encoding='utf-8')
css = (root / 'src/styles.css').read_text(encoding='utf-8')
engine = (root / 'src/engine.js').read_text(encoding='utf-8')
assets = {
    'scene': ('scene-static.webp', 'image/webp'),
    'plants': ('foreground-plants.webp', 'image/webp'),
    'body': ('envelope-body-open.webp', 'image/webp'),
    'innerMouth': ('inner-mouth.webp', 'image/webp'),
    'pocket': ('front-pocket.webp', 'image/webp'),
    'flapFront': ('flap-front.webp', 'image/webp'),
    'flapBack': ('flap-back.webp', 'image/webp'),
    'card': ('invitation-card-rect.webp', 'image/webp'),
    'cardShadow': ('invitation-card-shadow.webp', 'image/webp'),
    'holdRim': ('hold-rim-ref07.webp', 'image/webp'),
    'seal': ('dz-seal.webp', 'image/webp'),
    'sealCoin': ('dz-seal-coin.webp', 'image/webp'),
    'lip': ('top-lip.webp', 'image/webp'),
}
entries = []
for key, (filename, mime) in assets.items():
    data = base64.b64encode((root / 'assets' / filename).read_bytes()).decode('ascii')
    entries.append(f"{key}: 'data:{mime};base64,{data}'")
asset_map = '{' + ',\n'.join(entries) + '}'
html = html.replace('  <link rel="stylesheet" href="src/styles.css" />', f'  <style>\n{css}\n  </style>')
html = html.replace('  <script src="src/engine.js"></script>', f'  <script>\n{engine}\n  </script>')
html = html.replace("assetBase: 'assets/',", f"assetBase: 'assets/',\n        assetMap: {asset_map},")
out = root / 'dist'
out.mkdir(exist_ok=True)
(out / 'standalone.html').write_text(html, encoding='utf-8')
print('standalone', len(html), 'bytes')
