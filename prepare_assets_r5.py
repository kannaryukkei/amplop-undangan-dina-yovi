"""Rebuild clean R5 stationery layers from the approved keyframes.

The fixed environment remains a single full-frame plate. Moving assets are
strictly paper/seal pixels: foreground calla lilies and tabletop are excluded
from all rotating envelope/flap layers.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
import cv2

ROOT=Path(__file__).parent
AS=ROOT/'assets'; REF=ROOT/'reference'
AS.mkdir(exist_ok=True)
W,H=941,1672
k2=Image.open(REF/'02.webp').convert('RGB')
k4=Image.open(REF/'04.webp').convert('RGB')
k7=Image.open(REF/'07.webp').convert('RGB')

scene=Image.open(AS/'scene-static.webp').convert('RGB').resize((W,H),Image.Resampling.LANCZOS)
scene.save(AS/'scene-static.webp','WEBP',quality=95,method=6)

plants=Image.new('L',(W,H),0)
d=ImageDraw.Draw(plants)
d.polygon([(0,1070),(18,1068),(40,1075),(68,1088),(96,1103),(124,1120),(148,1142),(164,1166),(160,1188),(145,1202),(120,1197),(92,1186),(63,1174),(31,1163),(0,1150)],fill=255)
d.polygon([(0,1205),(25,1198),(55,1205),(87,1220),(120,1242),(153,1265),(185,1292),(211,1320),(220,1343),(212,1361),(190,1365),(165,1352),(136,1337),(104,1318),(72,1299),(38,1279),(0,1258)],fill=255)
d.polygon([(0,1360),(28,1353),(62,1365),(94,1384),(123,1408),(150,1438),(157,1457),(0,1457)],fill=255)
plants=plants.filter(ImageFilter.MaxFilter(21))
plant_arr=np.array(plants)
plant_rgba=k4.crop((0,0,W,H)).convert('RGBA')
plant_rgba.putalpha(plants.filter(ImageFilter.GaussianBlur(.25)))
plant_rgba.save(AS/'foreground-plants.webp','WEBP',lossless=True,method=6)

landing=Image.new('L',(W,H),0)
ImageDraw.Draw(landing).ellipse((360,1290,580,1510),fill=255)
landing=landing.filter(ImageFilter.GaussianBlur(12))
k4_clean=Image.composite(k2,k4,landing)

body_mask=Image.new('L',(W,H),0)
ImageDraw.Draw(body_mask).polygon([(80,812),(852,812),(852,1457),(80,1457)],fill=255)
body_arr=np.array(body_mask)
body_arr[plant_arr>0]=0
body_arr[:,851:853]=0
body_mask=Image.fromarray(body_arr).filter(ImageFilter.GaussianBlur(.35))
body_rgba=k4_clean.crop((75,812,858,1458)).convert('RGBA')
body_alpha=body_mask.crop((75,812,858,1458))
body_alpha_arr=np.array(body_rgba.getchannel('A'))
body_alpha_arr[27:54,40:748]=0
body_rgba.putalpha(Image.fromarray(body_alpha_arr))
body_rgba.save(AS/'envelope-body-open.webp','WEBP',lossless=True,method=6)

pocket_mask=Image.new('L',(W,H),0)
ImageDraw.Draw(pocket_mask).polygon([(80,850),(466,1158),(852,850),(852,1457),(80,1457)],fill=255)
pocket_arr=np.array(pocket_mask)
pocket_arr[plant_arr>0]=0
pocket_mask=Image.fromarray(pocket_arr).filter(ImageFilter.GaussianBlur(.3))
pocket_rgba=k4_clean.crop((75,850,858,1458)).convert('RGBA')
pocket_rgba.putalpha(pocket_mask.crop((75,850,858,1458)))
pocket_rgba.save(AS/'front-pocket.webp','WEBP',lossless=True,method=6)

w,h=783,350
rng=np.random.default_rng(48)
y=np.linspace(0,1,h)[:,None,None]
base=np.array([43,6,13],float)[None,None,:]*(1-y)+np.array([61,10,19],float)[None,None,:]*y
noise=rng.normal(0,1.0,(h,w,1))
rgb=np.clip(base+noise,0,255).astype(np.uint8)
inner_mask=Image.new('L',(w,h),0)
ImageDraw.Draw(inner_mask).polygon([(0,0),(w-1,0),(w//2,h-1)],fill=255)
inner_arr=np.array(inner_mask)
for row in range(h):
    feather=1.0 if row < 18 else min(1,max(0,(row-8)/10))
    inner_arr[row]=np.round(inner_arr[row]*feather).astype(np.uint8)
Image.fromarray(np.dstack((rgb,inner_arr)),'RGBA').save(AS/'inner-mouth.webp','WEBP',lossless=True,method=6)

flap_box=(80,812,852,1158)
k2_flap_clean=k2.copy()
patch_size=200
patch=k2.crop((360,870,360+patch_size,870+patch_size)).convert('RGB')
from PIL import ImageEnhance
patch=ImageEnhance.Brightness(patch).enhance(.90)
pmask=Image.new('L',(patch_size,patch_size),0)
ImageDraw.Draw(pmask).ellipse((3,3,patch_size-3,patch_size-3),fill=255)
pmask=pmask.filter(ImageFilter.GaussianBlur(10))
k2_flap_clean.paste(patch,(469-patch_size//2,1149-patch_size//2),pmask)
flap_front=k2_flap_clean.crop(flap_box).convert('RGBA')
flap_mask=Image.new('L',flap_front.size,0)
ImageDraw.Draw(flap_mask).polygon([(6,4),(766,4),(386,342)],fill=255)
ImageDraw.Draw(flap_mask).polygon([(0,220),(100,220),(148,346),(0,346)],fill=0)
plant_crop=plants.crop(flap_box)
fa=np.array(flap_mask)
fa[np.array(plant_crop)>0]=0
flap_mask=Image.fromarray(fa).filter(ImageFilter.GaussianBlur(.35))
flap_front.putalpha(flap_mask)
flap_front.save(AS/'flap-front.webp','WEBP',lossless=True,method=6)

back_box=(80,442,852,812)
flap_back=k4_clean.crop(back_box).convert('RGBA')
back_mask=Image.new('L',flap_back.size,0)
ImageDraw.Draw(back_mask).polygon([(386,0),(772,370),(0,370)],fill=255)
flap_back.putalpha(back_mask.filter(ImageFilter.GaussianBlur(.3)))
flap_back.save(AS/'flap-back.webp','WEBP',lossless=True,method=6)

seal_box=(392,1072,548,1228)
seal=Image.open(REF/'02.webp').crop(seal_box).convert('RGBA')
sm=Image.new('L',seal.size,0)
ImageDraw.Draw(sm).ellipse((5,5,151,151),fill=255)
seal.putalpha(sm.filter(ImageFilter.GaussianBlur(.7)))
seal.save(AS/'dz-seal.webp','WEBP',lossless=True,method=6)

card_box=(120,560,790,1158)
card=Image.open(REF/'07.webp').crop(card_box).convert('RGB')
arr=np.array(card).copy()
hc,wc=arr.shape[:2]
valid=Image.new('L',(wc,hc),0)
ImageDraw.Draw(valid).polygon([(0,0),(wc-1,0),(wc-1,265),(wc//2,hc-1),(0,265)],fill=255)
valid_arr=np.array(valid)>0
paper=np.array([232,216,190],dtype=np.int16)
rng=np.random.default_rng(24)
noise=rng.normal(0,2.0,(hc,wc,1))
filled=np.clip(paper[None,None,:]+noise,0,255).astype(np.uint8)
filled[valid_arr]=arr[valid_arr]
card_rgba=Image.fromarray(filled).convert('RGBA')
card_array=np.array(card_rgba)
card_array[:3,:,:3]=card_array[3:6,:,:3]
card_rgba=Image.fromarray(card_array,'RGBA')
card_rgba.save(AS/'invitation-card-rect.webp','WEBP',lossless=True,method=6)

for name in ['envelope-body-open.webp','front-pocket.webp','inner-mouth.webp','flap-front.webp','flap-back.webp','dz-seal.webp','invitation-card-rect.webp']:
    im=Image.open(AS/name)
    print(name, im.size, im.mode, im.getchannel('A').getextrema() if 'A' in im.getbands() else None)
print('R5 assets written. Static scene is unchanged; no moving asset includes the foreground plant/table pixels.')
