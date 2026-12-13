#!/usr/bin/env python3
"""Patch staged scene loading only in the disposable CI workspace."""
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
        " const deferred={flapBack:'flap-back.webp',card:'invitation-card-rect.webp',cardShadow:'invitation-card-shadow.webp',holdRim:'hold-rim-ref07.webp',sealCoin:'dz-seal-coin.webp'};",
    ),
    (
        "  const deferredResult=await deferredPromise;\\n  if(deferredResult.error)throw deferredResult.error;\\n  Object.assign(this.assets,deferredResult.value);\\n  this._buildCardArtworkCache();",
        "  this._deferredAssetsPromise=deferredPromise.then(result=>{\\n   if(result.error)throw result.error;\\n   Object.assign(this.assets,result.value);\\n   this._buildCardArtworkCache();\\n   this._scheduleLateCaches();\\n   return true;\\n  });",
    ),
    (
        "  const deferredPromise=loadGroup(deferred,'low').then(value=>({value}),error=>({error}));",
        "  const deferredPromise=loadGroup(deferred,'low').then(value=>({value}),error=>({error}));\n  const sceneUpgradePromise=staged?loadImage(map.sceneFull||this.options.assetBase+'scene-static.webp','low').then(scene=>({scene}),error=>({error})):Promise.resolve({loaded:true,at:performance.now()});",
    ),
    (
        "  this.state='ready';this._emitState();\n  this._scheduleLateCaches();",
        "  this.state='ready';this._emitState();\n  this.sceneUpgradePromise=sceneUpgradePromise.then(result=>{\n   if(result.error)return {error:result.error};\n   if(result.scene){\n    this.assets.scene=result.scene;\n    this._buildSettleComposite();\n    if(this._lateCacheHandle!=null&&typeof window.cancelIdleCallback==='function'){window.cancelIdleCallback(this._lateCacheHandle);this._lateCacheHandle=null;}\n    if(this._lateCacheTimer!=null){window.clearTimeout(this._lateCacheTimer);this._lateCacheTimer=null;}\n    this._ref08BlurredScene=null;this._ref08FlapBlend=null;this._lateCachesReady=false;this._lateCachePromise=null;\n    this._scheduleLateCaches();\n    if(this.state!=='playing')this.render(this.time);\n   }\n   return {loaded:true,at:performance.now()};\n  });\n  this._scheduleLateCaches();",
    ),
    (
        " this._ensureLateCaches().then(()=>{",
        " Promise.resolve(this._deferredAssetsPromise).then(()=>this._ensureLateCaches()).then(()=>{",
    ),
]
for old, new in replacements:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Expected exactly one patch anchor, found {count}: {old[:120]}")
    source = source.replace(old, new, 1)
path.write_text(source, encoding="utf-8")
print("Applied async scene-upgrade patch in disposable CI workspace.")
