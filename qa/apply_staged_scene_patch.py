#!/usr/bin/env python3
"""Apply the staged-scene loader only to the disposable CI workspace.

The committed production engine remains byte-identical to the approved B2 blob.
This patch runs strictly after the immutable-engine visual regression gate.
"""
from pathlib import Path

path = Path("src/engine.js")
source = path.read_text(encoding="utf-8")

replacements = [
    (
        " const criticalCore={scene:'scene-static.webp',body:'envelope-body-open.webp',pocket:'front-pocket.webp'};",
        " const staged=!!this.options.stagedSceneLoading;\n const criticalCore={scene:staged?'scene-preview-80.webp':'scene-static.webp',body:'envelope-body-open.webp',pocket:'front-pocket.webp'};",
    ),
    (
        " const deferred={flapBack:'flap-back.webp',card:'invitation-card-rect.webp',cardShadow:'invitation-card-shadow.webp',holdRim:'hold-rim-ref07.webp',sealCoin:'dz-seal-coin.webp'};",
        " const deferred={flapBack:'flap-back.webp',card:'invitation-card-rect.webp',cardShadow:'invitation-card-shadow.webp',holdRim:'hold-rim-ref07.webp',sealCoin:'dz-seal-coin.webp'};\n if(staged)deferred.sceneFull='scene-static.webp';",
    ),
    (
        "  Object.assign(this.assets,deferredResult.value);\n  this._buildCardArtworkCache();",
        "  Object.assign(this.assets,deferredResult.value);\n  if(staged){\n   this.assets.scene=this.assets.sceneFull;\n   delete this.assets.sceneFull;\n   this._buildSettleComposite();\n  }\n  this._buildCardArtworkCache();",
    ),
]

for old, new in replacements:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Expected exactly one patch anchor, found {count}: {old[:100]}")
    source = source.replace(old, new, 1)

path.write_text(source, encoding="utf-8")
print("Applied disposable staged-scene patch; committed engine remains untouched.")
