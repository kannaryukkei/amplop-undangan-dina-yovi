(() => {
'use strict';
const W=941,H=1672,CX=465,PIVOT_Y=1149,HINGE_Y=812,FLAP_DEPTH=346,FLAP_FOCAL=2200,CARD_PIVOT_X=335,CARD_PIVOT_Y=299;
const BOX=Object.freeze({body:{x:75,y:812,w:792,h:646},pocket:{x:75,y:850,w:792,h:608},card:{x:120,y:560,w:684,h:612}});const ENV_BOTTOM=1417,LIP=Object.freeze({x:80,y:796,w:788,h:24}),MOUTH_CLIP=Object.freeze([[84,812],[854,812],[860.4,1162],[84.2,1162]]);
// Ref06 lower card/pocket boundary measured from the visible cream-card component.
// Samples are 8 scene px apart (plus the measured ends); linear segments preserve the
// measured rounded side transitions without spline overshoot.
const REF06_POCKET_PROFILE=Object.freeze([[80,890],[120,895],[128,862],[136,881],[144,888],[152,896],[160,903],[168,911],[176,918],[184,926],[192,933],[200,938],[208,938],[216,938],[224,938],[232,938],[240,938],[248,938],[256,937],[264,938],[272,938],[280,938],[288,938],[296,937],[304,938],[312,937],[320,937],[328,937],[336,937],[344,937],[352,937],[360,937],[368,937],[376,937],[384,937],[392,936],[400,936],[408,936],[416,936],[424,936],[432,936],[440,936],[448,936],[456,936],[464,936],[472,936],[480,936],[488,936],[496,936],[504,936],[512,935],[520,935],[528,935],[536,935],[544,935],[552,935],[560,935],[568,935],[576,935],[584,935],[592,935],[600,935],[608,935],[616,935],[624,935],[632,935],[640,935],[648,934],[656,935],[664,934],[672,934],[680,934],[688,934],[696,934],[704,934],[712,934],[720,934],[728,934],[736,934],[744,930],[752,922],[760,913],[768,905],[776,899],[784,891],[792,884],[796,876],[804,895],[852,890]]);
// Ref08 final pocket/card occlusion boundary. The measured screen profile is
// inverse-projected through the unified final 1.649x, camX=3.5, camY=-59 scene
// transform so the pocket and card move as one rigid assembly during push-in.
const REF08_POCKET_PROFILE=Object.freeze([
 [180.89,897.46],[193.02,908.38],[205.15,919.9],[217.28,930.82],[229.41,942.33],[241.53,953.86],[253.66,964.77],[265.79,976.29],
 [277.92,987.82],[290.05,999.34],[302.18,1009.65],[314.31,1021.17],[326.43,1032.7],[338.56,1044.22],[350.69,1055.74],[362.82,1066.05],
 [374.95,1078.18],[387.08,1088.49],[399.21,1100.01],[411.33,1111.54],[423.46,1122.44],[435.59,1133.97],[447.72,1143.06],[459.85,1148.53],
 [471.98,1150.35],[484.1,1150.35],[496.23,1145.49],[508.36,1137.0],[520.49,1127.3],[532.62,1115.78],[544.75,1104.86],[556.88,1093.34],
 [569.0,1081.82],[581.13,1069.69],[593.26,1058.16],[605.39,1046.64],[617.52,1034.51],[629.65,1022.39],[641.78,1010.86],[653.9,998.73],
 [666.03,987.21],[678.16,975.08],[690.29,962.95],[702.42,951.43],[714.55,940.52],[726.68,928.39],[738.8,916.86],[750.93,904.74]
]);
const REF08_FLAP_BEND=Object.freeze([[0,0],[.026,0],[.043,-2],[.06,-4.5],[.08,-7.7],[.10,-10.2],[.12,-11.8],[.15,-13.4],[.20,-13.2],[.25,-13.6],[.30,-13],[.317,-14.2],[.335,-14.5],[.352,-13.5],[.36,-3],[.39,0],[1,0]]);
const SETTLE_SOURCE_QUAD=Object.freeze([[83.4,804.5],[852.9,803.2],[864.7,1415.2],[87.3,1416.4]]);
const SETTLE_TARGET_QUAD=Object.freeze([[71.5,857.0],[830.7,793.6],[909.5,1386.7],[111.3,1453.2]]);
const TIMELINE=Object.freeze({duration:10.8,objectSettle:[0,.78],sealPeel:[1.90,2.02],sealFall:[2.02,2.40],flapOpen:[1.42,2.82],cardExtract:[2.25,7.35],fullReveal:[5.05,7.35],pushIn:[6.95,10.8]});
const hermite=(p0,p1,m0,m1,t)=>{const u=clamp(t,0,1),u2=u*u,u3=u2*u;return(2*u3-3*u2+1)*p0+(u3-2*u2+u)*m0+(-2*u3+3*u2)*p1+(u3-u2)*m1;};
const REF06_CARD_POSE=Object.freeze({scaleX:674/685,rotation:Math.atan(-0.00802973512626459)-Math.atan(0.0006720033185337968),dx:-1.1,dy:-2.3862223736629176});
// Attached-seal calibration (Phase 1A). Anchor = flap tip at theta 0 + (4,-9): the Ref01-calibrated plane-space seal position.
// SEAL_SETTLED is the seal pose at t=0.78 (Ref02), measured from the reference: scale from the gold-area ratio (12261 / 10793 at scale 1),
// offsets from the gold-centroid delta. The settle path and the attached path both read it, so they agree at the t=0.78 handoff.
// SEAL_SETTLE_START is the existing Ref01 pose at t=0 and is unchanged.
const SEAL_ANCHOR=Object.freeze({x:469,y:1149}),SEAL_SETTLED=Object.freeze({scale:1.0658,dx:1,dy:1}),SEAL_SETTLE_START=Object.freeze({scale:1.05,dx:8.5,dy:3});
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),lerp=(a,b,t)=>a+(b-a)*t,segment=(t,a,b)=>clamp((t-a)/Math.max(.0001,b-a),0,1);
const easeInOut=t=>{const x=clamp(t,0,1);return x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2;},easeOut=t=>1-Math.pow(1-clamp(t,0,1),3),easeOutBack=t=>{const x=clamp(t,0,1),c1=1.05,c3=c1+1;return 1+c3*Math.pow(x-1,3)+c1*Math.pow(x-1,2);};
const smoothStep5=t=>{const x=clamp(t,0,1);return x*x*x*(x*(x*6-15)+10);};
// Task 1K C1: Ref04 card concealment. Time-local correction window [start,end). Outside it the original curves are used unchanged.
// offset: card offset held through flatEnd (card top ~y=851.4, a level hairline above the pocket edge). lip: flat pocket edge held through flatEnd (~y=855.3, measured from Ref04 luma at x=465).
// lipSettle: the side lip reaches lip by this time. The centre V follows the closing front flap so it is hidden before the card is exposed (draw-order switch at t~2.129).
// seam: px the pocket line sits above the front flap's lower edge, so no card wedge shows between flap and pocket. c1Hold: card tilt is held at 0 (Ref04 hairline is level) through flatEnd, then returns to the original curve by end.
// end (2.70) is a provisional engineering blend endpoint, not a Ref05 retarget; every correction is exactly zero at and after it.
const C1=Object.freeze({start:1.92,flatEnd:2.25,end:2.95,offset:284,lip:855.3,lipSettle:1.99,seam:1.5});
const c1Hold=t=>t<C1.start||t>=C1.end?0:t<=C1.flatEnd?1:1-smoothStep5(segment(t,C1.flatEnd,C1.end));
// Task 1K C2: open-flap silhouette. Ref04/05/06/07 all show the open flap about 1.12x larger than the original engine triangle (virtual apex ~y=422-425 vs 465,
// half-base ~432 vs 386, equal side slopes), with a rounded tip and the axis ~3 px right. Correction = uniform scale about the hinge centre (CX,HINGE_Y), weighted
// by the flap angle: zero for theta<=pi/2 (front-texture phase, attached seal, closing flap, pocket logic untouched), full from from+(to-from). It persists through the whole open pose
// (Ref06/07); during the push-in it shrinks back to scale 1 with push so the protected Ref08 cached flap (push=1) is byte-identical. scale/dx/tipRadius are measured, not offsets. tipRadius=88: the reference tip is a circular arc tangent to both sides (width 67/90/107/120 at 6/12/18/24 rows below the crest fits R=70-83 for the arc alone; with the engine apex 2.4 px higher the best row-wise fit of the real render is 88; R=37 left the crest 14-19 px too high). Shoulders: the enlarged triangle overhangs the envelope body (x 80..852); the reference does not draw it past the envelope edges but rounds the corner into a vertical edge (left edge x=116/104/94/87/84/81/79 at y=736/748/760/772/784/796/808), i.e. a fillet of radius ~100 tangent to the diagonal and to x=80/852, so the silhouette is the scaled triangle intersected with x in [xl,xr] with filleted corners.
const OPEN_FLAP=Object.freeze({scale:1.125,dx:3,tipRadius:88,shoulder:100,xl:80,xr:852,from:Math.PI*.5,to:Math.PI*.85});
// Ref06 visual pose (cardOffset=116) retimed from 6.38s to 5.05s on the continuous
// C2-smooth extraction curve [2.25, 7.35] so velocity never crawls or surges.
const REF06_TIME=5.05;
const ref06CardPoseWeight=t=>t<=2.4||t>=7.15?0:t<=REF06_TIME?smoothStep5(segment(t,2.4,REF06_TIME)):1-smoothStep5(segment(t,REF06_TIME,7.15));
const MID_EXTRACTION_V_FRACTION=.35,midExtractionProgress=t=>easeOut(segment(t,2.72,3.55));
const DEFAULTS={assetBase:'assets/',assetMap:null,onComplete:null,onProgress:null,onStateChange:null};
function loadImage(src,priority='auto'){return new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>resolve(im);im.onerror=()=>reject(new Error('Could not load asset: '+src));if('fetchPriority'in im)im.fetchPriority=priority;im.src=src;});}
function tipSliver(ctx,A,L,R,r,m=4){const a=Math.hypot(L.x-A.x,L.y-A.y),b=Math.hypot(R.x-A.x,R.y-A.y),u={x:(L.x-A.x)/a,y:(L.y-A.y)/a},v={x:(R.x-A.x)/b,y:(R.y-A.y)/b},beta=Math.acos(clamp(u.x*v.x+u.y*v.y,-1,1))/2,t=r/Math.tan(beta),bx=u.x+v.x,by=u.y+v.y,bl=Math.hypot(bx,by),bis={x:bx/bl,y:by/bl},d=r/Math.sin(beta),c={x:A.x+bis.x*d,y:A.y+bis.y*d},p1={x:A.x+u.x*t,y:A.y+u.y*t},p2={x:A.x+v.x*t,y:A.y+v.y*t},out=(w)=>{const n={x:w.y,y:-w.x};return n.x*bis.x+n.y*bis.y>0?{x:-n.x,y:-n.y}:n;},n1=out(u),n2=out(v),q1={x:p1.x+n1.x*m,y:p1.y+n1.y*m},q2={x:p2.x+n2.x*m,y:p2.y+n2.y*m};ctx.moveTo(q1.x,q1.y);ctx.lineTo(p1.x,p1.y);ctx.arc(c.x,c.y,r,Math.atan2(p1.y-c.y,p1.x-c.x),Math.atan2(p2.y-c.y,p2.x-c.x),false);ctx.lineTo(q2.x,q2.y);ctx.lineTo(q2.x-bis.x*(t+120),q2.y-bis.y*(t+120));ctx.lineTo(q1.x-bis.x*(t+120),q1.y-bis.y*(t+120));ctx.closePath();}
function flapOutline(ctx,A,L,R,round,rf,ox=0,oy=0){const xl=OPEN_FLAP.xl,xr=OPEN_FLAP.xr,hit=(P,x)=>{const t=(x-A.x)/(P.x-A.x);return t>=1?P:{x,y:A.y+t*(P.y-A.y)};},cl=hit(L,xl),cr=hit(R,xr);ctx.moveTo(xl+ox,L.y+oy);ctx.arcTo(cl.x+ox,cl.y+oy,A.x+ox,A.y+oy,rf);ctx.arcTo(A.x+ox,A.y+oy,cr.x+ox,cr.y+oy,round);ctx.arcTo(cr.x+ox,cr.y+oy,xr+ox,R.y+oy,rf);ctx.lineTo(xr+ox,R.y+oy);ctx.closePath();}
function affine(s0,s1,s2,d0,d1,d2){const det=(s1.x-s0.x)*(s2.y-s0.y)-(s2.x-s0.x)*(s1.y-s0.y);if(Math.abs(det)<1e-5)return null;const a=((d1.x-d0.x)*(s2.y-s0.y)-(d2.x-d0.x)*(s1.y-s0.y))/det,c=((d2.x-d0.x)*(s1.x-s0.x)-(d1.x-d0.x)*(s2.x-s0.x))/det,b=((d1.y-d0.y)*(s2.y-s0.y)-(d2.y-d0.y)*(s1.y-s0.y))/det,d=((d2.y-d0.y)*(s1.x-s0.x)-(d1.y-d0.y)*(s2.x-s0.x))/det;return{a,b,c,d,e:d0.x-a*s0.x-c*s0.y,f:d0.y-b*s0.x-d*s0.y};}
function drawTriangle(ctx,img,src,dst,round=0){const m=affine(src[0],src[1],src[2],dst[0],dst[1],dst[2]);if(!m)return;ctx.save();ctx.beginPath();ctx.moveTo(dst[0].x,dst[0].y);ctx.lineTo(dst[1].x,dst[1].y);if(round>.5)ctx.arcTo(dst[2].x,dst[2].y,dst[0].x,dst[0].y,round);else ctx.lineTo(dst[2].x,dst[2].y);ctx.closePath();ctx.clip();ctx.transform(m.a,m.b,m.c,m.d,m.e,m.f);ctx.drawImage(img,0,0);ctx.restore();}

function homographyFromQuads(src,dst){
 const rows=[],rhs=[];
 for(let i=0;i<4;i++){
  const [x,y]=src[i],[u,v]=dst[i];
  rows.push([x,y,1,0,0,0,-u*x,-u*y]);rhs.push(u);
  rows.push([0,0,0,x,y,1,-v*x,-v*y]);rhs.push(v);
 }
 const a=rows.map((r,i)=>r.concat(rhs[i]));
 for(let col=0;col<8;col++){
  let pivot=col;for(let r=col+1;r<8;r++)if(Math.abs(a[r][col])>Math.abs(a[pivot][col]))pivot=r;
  if(Math.abs(a[pivot][col])<1e-10)throw new Error('Degenerate settle homography');
  [a[col],a[pivot]]=[a[pivot],a[col]];
  const d=a[col][col];for(let j=col;j<9;j++)a[col][j]/=d;
  for(let r=0;r<8;r++)if(r!==col){const f=a[r][col];for(let j=col;j<9;j++)a[r][j]-=f*a[col][j];}
 }
 return[a[0][8],a[1][8],a[2][8],a[3][8],a[4][8],a[5][8],a[6][8],a[7][8],1];
}
function projectHomography(m,x,y){
 const z=m[6]*x+m[7]*y+m[8];
 return{x:(m[0]*x+m[1]*y+m[2])/z,y:(m[3]*x+m[4]*y+m[5])/z};
}
function drawMeshTriangle(ctx,img,src,dst){
 const m=affine(src[0],src[1],src[2],dst[0],dst[1],dst[2]);if(!m)return;
 // Expand the destination clip slightly so adjacent antialiased triangles overlap.
 // Their projective mapping is continuous at shared edges; the bleed removes hairline seams.
 const cx=(dst[0].x+dst[1].x+dst[2].x)/3,cy=(dst[0].y+dst[1].y+dst[2].y)/3,bleed=0.9;
 const expanded=dst.map(p=>{const dx=p.x-cx,dy=p.y-cy,len=Math.hypot(dx,dy)||1;return{x:p.x+dx/len*bleed,y:p.y+dy/len*bleed};});
 ctx.save();ctx.beginPath();ctx.moveTo(expanded[0].x,expanded[0].y);ctx.lineTo(expanded[1].x,expanded[1].y);ctx.lineTo(expanded[2].x,expanded[2].y);ctx.closePath();ctx.clip();
 ctx.transform(m.a,m.b,m.c,m.d,m.e,m.f);ctx.drawImage(img,0,0);ctx.restore();
}
function drawPerspectiveMesh(ctx,img,m){
 const x0=32,y0=770,x1=910,y1=1518,cols=8,rows=8,src=[],dst=[];
 for(let j=0;j<=rows;j++){
  src[j]=[];dst[j]=[];const y=y0+(y1-y0)*j/rows;
  for(let i=0;i<=cols;i++){const x=x0+(x1-x0)*i/cols;src[j][i]={x,y};dst[j][i]=projectHomography(m,x,y);}
 }
 for(let j=0;j<rows;j++)for(let i=0;i<cols;i++){
  const a=src[j][i],b=src[j][i+1],c=src[j+1][i+1],d=src[j+1][i];
  const A=dst[j][i],B=dst[j][i+1],C=dst[j+1][i+1],D=dst[j+1][i];
  drawMeshTriangle(ctx,img,[a,b,c],[A,B,C]);drawMeshTriangle(ctx,img,[a,c,d],[A,C,D]);
 }
}
const smooth01=u=>{const x=clamp(u,0,1);return x*x*(3-2*x);};
function drawAmbientMesh(ctx,img,sx0,sy0,sw,sh,dx0,dy0,dw,dh,cols,rows,dispFn){
 const src=[],dst=[];
 for(let j=0;j<=rows;j++){
  src[j]=[];dst[j]=[];const v=j/rows,sy=sy0+sh*v,dy=dy0+dh*v;
  for(let i=0;i<=cols;i++){const u=i/cols,sx=sx0+sw*u,dx=dx0+dw*u,d=dispFn(u,v,dx,dy);src[j][i]={x:sx,y:sy};dst[j][i]={x:dx+d[0],y:dy+d[1]};}
 }
 for(let j=0;j<rows;j++)for(let i=0;i<cols;i++){
  const a=src[j][i],b=src[j][i+1],c=src[j+1][i+1],d=src[j+1][i];
  const A=dst[j][i],B=dst[j][i+1],C=dst[j+1][i+1],D=dst[j+1][i];
  drawMeshTriangle(ctx,img,[a,b,c],[A,B,C]);drawMeshTriangle(ctx,img,[a,c,d],[A,C,D]);
 }
}
class DZEnvelopeEngine{
constructor(canvas,options={}){if(!canvas?.getContext)throw new TypeError('A Canvas element is required.');this.canvas=canvas;this.ctx=canvas.getContext('2d',{alpha:false,desynchronized:true});if(!this.ctx)throw new Error('Canvas 2D is unavailable.');this.options={...DEFAULTS,...options};this.assets={};this.state='idle';this.time=0;this.ambientTime=0;this._ambientEpoch=performance.now();this._ambientRaf=0;this._ambientLastMs=0;this.raf=0;this.startTime=0;this.playPromise=null;this.resolvePlay=null;this.completeNotified=false;this.reduceMotion=window.matchMedia?.('(prefers-reduced-motion: reduce)').matches||false;this.ambientEnabled=this.options.ambient!==false&&!this.reduceMotion;this._resize=this.resize.bind(this);window.addEventListener('resize',this._resize,{passive:true});this.resize();}
setAmbientEnabled(enabled){this.ambientEnabled=!!enabled&&!this.reduceMotion;if(!this.ambientEnabled){cancelAnimationFrame(this._ambientRaf);this._ambientRaf=0;this.ambientTime=0;}else this._startAmbientLoop();if(this.assets.scene)this.render(this.time,this.ambientTime);}
async preload(){
 const map=this.options.assetMap||{};
 const staged=!!this.options.stagedSceneLoading;
 const criticalCore={scene:staged?'scene-preview-80.webp':'scene-static.webp',body:'envelope-body-open.webp',pocket:'front-pocket.webp'};
 const criticalRest={innerMouth:'inner-mouth.webp',plants:'foreground-plants.webp',flapFront:'flap-front.webp',seal:'dz-seal.webp',lip:'top-lip.webp'};
 const deferred={flapBack:'flap-back.webp',card:'invitation-card-rect.webp',cardShadow:'invitation-card-shadow.webp',holdRim:'hold-rim-ref07.webp',sealCoin:'dz-seal-coin.webp'};
 const ambientFiles={sceneAmbientPlate:'scene-ambient-plate.webp',ambientVines:'ambient-vines.webp',ambientDrapery:'ambient-drapery.webp'};
 const loadGroup=async(files,priority)=>Object.fromEntries(await Promise.all(Object.entries(files).map(async([key,file])=>[key,await loadImage(map[key]||this.options.assetBase+file,priority)])));
 const ambientPromise=Promise.all(Object.entries(ambientFiles).map(([k,f])=>loadImage(map[k]||this.options.assetBase+f,'low').then(im=>[k,im],()=>[k,null])));
 try{
  Object.assign(this.assets,await loadGroup(criticalCore,'high'));
  const deferredPromise=loadGroup(deferred,'low').then(value=>({value}),error=>({error}));
  const sceneUpgradePromise=staged?loadImage(map.sceneFull||this.options.assetBase+'scene-static.webp','low').then(scene=>({scene}),error=>({error})):Promise.resolve({loaded:true,at:performance.now()});
  Object.assign(this.assets,await loadGroup(criticalRest,'high'));
  this._buildSettleComposite();
  this.render(0,0);
  this.state='preview';this._emitState();
  await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
  this.state='loading-secondary';this._emitState();
  this._deferredError=null;
  this._deferredAssetsPromise=Promise.all([deferredPromise,ambientPromise]).then(([result,ambEntries])=>{
   for(const [k,im] of ambEntries)if(im)this.assets[k]=im;
   if(result.error){this._deferredError=result.error;if(staged&&this.state!=='playing'){this.state='error';this._emitState();}return false;}
   Object.assign(this.assets,result.value);
   this._buildCardArtworkCache();
   if(!staged){this.render(0,this.ambientTime);}
   this._scheduleLateCaches();
   if(this.ambientEnabled)this._startAmbientLoop();
   return true;
  });
  if(!staged){
   const ok=await this._deferredAssetsPromise;
   if(!ok)throw this._deferredError;
  }
  this.state='ready';this._emitState();
  this.sceneUpgradePromise=sceneUpgradePromise.then(result=>{
   if(result.error)return {error:result.error};
   if(result.scene){
    this.assets.scene=result.scene;
    this._bgCacheScene=null;
    if(this.time<TIMELINE.objectSettle[1]||this.state!=='playing')this._buildSettleComposite();
    if(this._lateCacheHandle!=null&&typeof window.cancelIdleCallback==='function'){window.cancelIdleCallback(this._lateCacheHandle);this._lateCacheHandle=null;}
    if(this._lateCacheTimer!=null){window.clearTimeout(this._lateCacheTimer);this._lateCacheTimer=null;}
    this._releaseCanvasSurface(this._ref08BlurredScene);
    this._ref08BlurredScene=null;this._lateCachesReady=false;this._lateCachePromise=null;
    if(this.assets.flapBack)this._scheduleLateCaches();
    if(this.state!=='playing')this.render(this.time);
   }
   return {loaded:true,at:performance.now()};
  });
  return true;
 }catch(error){
  this.state='error';this._emitState();
  throw error;
 }
}
_scheduleLateCaches(){
 if(this.state==='complete'||this.state==='destroyed')return this._lateCachePromise||Promise.resolve(false);
 if(this._lateCachePromise)return this._lateCachePromise;
 this._lateCachesReady=false;this._lateCacheError=null;
 this._lateCachePromise=new Promise(resolve=>{
  const build=()=>{
   if(this.state==='complete'||this.state==='destroyed'){resolve(false);return;}
   try{this._ensureLateCachesSync();this._lateCachesReady=true;resolve(true);}
   catch(error){this._lateCacheError=error;resolve(false);}
  };
  if(typeof window.requestIdleCallback==='function')this._lateCacheHandle=window.requestIdleCallback(build,{timeout:1400});
  else this._lateCacheTimer=window.setTimeout(build,120);
 });
 return this._lateCachePromise;
}
_ensureLateCachesSync(){
 if(!this._ref08BlurredScene)this._buildRef08SceneBlurCache();
 if(!this._ref08FlapBlend)this._buildRef08FlapCache();
 if(!this._plantsBlurredCache&&this.assets.plants)this._buildPlantsBlurCache();
 this._lateCachesReady=true;
}
async _ensureLateCaches(){
 if(this._lateCachesReady&&this._ref08BlurredScene&&this._ref08FlapBlend)return;
 if(this._lateCacheHandle!=null&&typeof window.cancelIdleCallback==='function'){
  window.cancelIdleCallback(this._lateCacheHandle);this._lateCacheHandle=null;
 }
 if(this._lateCacheTimer!=null){window.clearTimeout(this._lateCacheTimer);this._lateCacheTimer=null;}
 this._lateCachePromise=null;
 this._ensureLateCachesSync();
}
_releaseCanvasSurface(surface){
 if(surface){surface.width=0;surface.height=0;}
}
_releaseSettleComposite(){
 if(!this.settleComposite)return;
 this._releaseCanvasSurface(this.settleComposite);
 this.settleComposite=null;
}
_releaseCardArtworkCache(){
 this._releaseCanvasSurface(this._cardArtworkRgb);
 this._releaseCanvasSurface(this._cardArtworkCanvas);
 this._releaseCanvasSurface(this._cardBlurredShadow);
 this._cardArtworkRgb=null;this._cardArtworkCanvas=null;this._cardArtworkContext=null;this._cardBlurredShadow=null;
}
_releaseBgCache(){
 this._releaseCanvasSurface(this._bgCache);
 this._bgCache=null;this._bgCacheW=0;this._bgCacheH=0;this._bgCacheScene=null;
}
_releaseLateCaches(){
 if(this._lateCacheHandle!=null&&typeof window.cancelIdleCallback==='function'){window.cancelIdleCallback(this._lateCacheHandle);this._lateCacheHandle=null;}
 if(this._lateCacheTimer!=null){window.clearTimeout(this._lateCacheTimer);this._lateCacheTimer=null;}
 this._releaseCanvasSurface(this._ref08BlurredScene);
 this._releaseCanvasSurface(this._ref08BlurredAmbientPlate);
 this._releaseCanvasSurface(this._ref08FlapBase);
 this._releaseCanvasSurface(this._ref08FlapTarget);
 this._releaseCanvasSurface(this._ref08FlapBlend);
 this._releaseCanvasSurface(this._plantsBlurredCache);
 this._ref08BlurredScene=null;this._ref08BlurredAmbientPlate=null;this._ref08FlapBase=null;this._ref08FlapTarget=null;
 this._ref08FlapBlend=null;this._ref08FlapBlendContext=null;this._plantsBlurredCache=null;
 this._lateCachesReady=false;this._lateCachePromise=null;this._lateCacheError=null;
}
_buildPlantsBlurCache(){const x=0,y=1068,w=412,h=454,pad=16,c=document.createElement('canvas');c.width=w+pad*2;c.height=h+pad*2;const g=c.getContext('2d');g.filter='blur(2.5px)';g.drawImage(this.assets.plants,x,y,w,h,pad,pad,w,h);g.filter='none';this._plantsBlurredCache=c;this._plantsBlurredRect={x:x-pad,y:y-pad,w:w+pad*2,h:h+pad*2};}
_ensureSealShadowCache(){if(this._sealShadowCache)return this._sealShadowCache;const c=document.createElement('canvas');c.width=160;c.height=90;const g=c.getContext('2d');g.filter='blur(8px)';g.fillStyle='rgba(17,7,5,.7)';g.beginPath();g.ellipse(80,45,52,16,0,0,Math.PI*2);g.fill();g.filter='none';this._sealShadowCache=c;return c;}
_buildRef08SceneBlurCache(){const blurImg=(im)=>{const pad=18,c=document.createElement('canvas');c.width=W+pad*2;c.height=H+pad*2;const g=c.getContext('2d');g.filter='blur(5px)';g.drawImage(im,pad,pad,W,H);g.filter='none';const crop=document.createElement('canvas');crop.width=W;crop.height=H;crop.getContext('2d').drawImage(c,pad,pad,W,H,0,0,W,H);return crop;};this._ref08BlurredScene=blurImg(this.assets.scene);if(this.assets.sceneAmbientPlate)this._ref08BlurredAmbientPlate=blurImg(this.assets.sceneAmbientPlate);}
_buildRef08FlapCache(){const width=772,theta=Math.PI*.995,tip=this._flapPoint(CX,theta),height=Math.ceil(HINGE_Y-tip.y),source=document.createElement('canvas');source.width=width;source.height=370;const sg=source.getContext('2d',{willReadFrequently:true});sg.drawImage(this.assets.flapBack,0,0,width,370);const src=sg.getImageData(0,0,width,370).data,base=document.createElement('canvas');base.width=width;base.height=height;const bg=base.getContext('2d');drawTriangle(bg,this.assets.flapBack,[{x:0,y:370},{x:772,y:370},{x:386,y:0}],[{x:0,y:height},{x:width,y:height},{x:width/2,y:0}]);const target=document.createElement('canvas');target.width=width;target.height=height;const tg=target.getContext('2d'),out=tg.createImageData(width,height);for(let y=0;y<height;y++){const wanted=y+.5;let lo=0,hi=1;for(let k=0;k<24;k++){const mid=(lo+hi)/2;if(mid*height+this._ref08FlapBend(mid)<wanted)lo=mid;else hi=mid;}const v=(lo+hi)/2,left=width/2-width/2*v,right=width/2+width/2*v,sy=370*v,y0=Math.min(369,Math.floor(sy)),y1=Math.min(369,y0+1),fy=sy-y0;for(let x=Math.max(0,Math.ceil(left-.5));x<Math.min(width,Math.ceil(right-.5));x++){const u=clamp((x+.5-left)/(right-left),0,1),sx=width/2-width/2*v+width*v*u,x0=Math.min(width-1,Math.floor(sx)),x1=Math.min(width-1,x0+1),fx=sx-x0,di=(y*width+x)*4,i00=(y0*width+x0)*4,i10=(y0*width+x1)*4,i01=(y1*width+x0)*4,i11=(y1*width+x1)*4;for(let c=0;c<4;c++){const a=src[i00+c]*(1-fx)+src[i10+c]*fx,b=src[i01+c]*(1-fx)+src[i11+c]*fx;out.data[di+c]=Math.round(a*(1-fy)+b*fy);}}}tg.putImageData(out,0,0);const blend=document.createElement('canvas');blend.width=width;blend.height=height;this._ref08FlapBase=base;this._ref08FlapTarget=target;this._ref08FlapBlend=blend;this._ref08FlapBlendContext=blend.getContext('2d');this._ref08FlapTop=tip.y;}
resize(){const r=this.canvas.getBoundingClientRect();if(!r.width||!r.height)return;const dpr=Math.min(2,Math.max(1,window.devicePixelRatio||1)),cw=Math.round(r.width*dpr),ch=Math.round(r.height*dpr);if(this.canvas.width!==cw||this.canvas.height!==ch){this.canvas.width=cw;this.canvas.height=ch;}this.render(this.time);}
_emitState(){this.options.onStateChange?.(this.state);}
_notifyProgress(t){this.options.onProgress?.(clamp(t/TIMELINE.duration,0,1),t,TIMELINE.duration);}
sample(t){const settle=easeInOut(segment(t,...TIMELINE.objectSettle)),sealPeel=easeOut(segment(t,...TIMELINE.sealPeel)),sealFall=easeInOut(segment(t,...TIMELINE.sealFall)),flap=easeInOut(segment(t,...TIMELINE.flapOpen)),extractU=smoothStep5(segment(t,...TIMELINE.cardExtract)),extraction=extractU,reveal=easeOutBack(segment(t,...TIMELINE.fullReveal)),push=smoothStep5(segment(t,...TIMELINE.pushIn)),cardOffset=C1.offset*(1-extractU),poseWeight=ref06CardPoseWeight(t);return{settle,sealPeel,sealFall,flap,extraction,reveal,push,cardOffset,flapAngle:Math.PI*.995*flap,camScale:lerp(1,1.649,push),camX:lerp(0,3.5,push),camY:lerp(0,-59,push),cardScale:lerp(.975,1,easeOut(segment(t,2.25,7.15))),cardTilt:lerp(-.28*Math.PI/180,0,easeOut(segment(t,2.25,6.2)))*(1-c1Hold(t)),cardPose:{scaleX:lerp(1,REF06_CARD_POSE.scaleX,poseWeight),scaleY:1,rotation:REF06_CARD_POSE.rotation*poseWeight,dx:REF06_CARD_POSE.dx*poseWeight,dy:REF06_CARD_POSE.dy*poseWeight},cardArtwork:{weight:poseWeight,dx:1.75*poseWeight,dy:-8.08*poseWeight},pocketProfileProgress:midExtractionProgress(t),cardFraming:{scaleX:1,scaleY:1,dx:0,dy:0},sealFraming:{scale:lerp(1,1.08,push),dx:lerp(0,-3,push),dy:lerp(0,-74,push)},sceneBlur:5*push,cardShadow:lerp(.12,.34,extractU)};}
_drawBackground(ctx,w,h){
 const ratio=w/h;
 if(ratio<.54||Math.abs(ratio-W/H)<1e-4)return;
 const img=this.assets.scene;
 if(!this._bgCache||this._bgCacheW!==w||this._bgCacheH!==h||this._bgCacheScene!==img){
  const c=this._bgCache||document.createElement('canvas');
  c.width=w;c.height=h;
  const bg=c.getContext('2d'),cover=Math.max(w/W,h/H),cw=W*cover,ch=H*cover,ox=(w-cw)/2,oy=(h-ch)/2;
  bg.save();bg.filter='blur(24px) brightness(.68) saturate(.92)';bg.drawImage(img,ox-28,oy-28,cw+56,ch+56);bg.restore();
  const g=bg.createLinearGradient(0,0,0,h);g.addColorStop(0,'rgba(20,14,10,.07)');g.addColorStop(.5,'rgba(20,14,10,0)');g.addColorStop(1,'rgba(20,14,10,.10)');bg.fillStyle=g;bg.fillRect(0,0,w,h);
  this._bgCache=c;this._bgCacheW=w;this._bgCacheH=h;this._bgCacheScene=img;
 }
 ctx.drawImage(this._bgCache,0,0);
}
_sceneTransform(ctx,w,h,s){const narrow=w/h<.54,scale=narrow?Math.max(w/W,h/H):Math.min(w/W,h/H),cw=W*scale,ch=H*scale,ox=narrow?(w-cw)*.43:(w-cw)/2,oy=(h-ch)/2;ctx.setTransform(scale,0,0,scale,ox,oy);ctx.translate(CX+s.camX,835+s.camY);ctx.scale(s.camScale,s.camScale);ctx.translate(-CX,-835);}
_flapPoint(x,theta){const z=FLAP_DEPTH*Math.sin(theta),y=HINGE_Y+FLAP_DEPTH*Math.cos(theta),q=FLAP_FOCAL/(FLAP_FOCAL-z);return{x:CX+(x-CX)*q,y:HINGE_Y+(y-HINGE_Y)*q};}
_ref08FlapBend(v){const points=REF08_FLAP_BEND;if(v<=points[0][0]||v>=points[points.length-1][0])return 0;let i=0;while(i<points.length-2&&v>points[i+1][0])i++;const [x0,y0]=points[i],[x1,y1]=points[i+1],t=(v-x0)/(x1-x0),p0=points[Math.max(0,i-1)],p3=points[Math.min(points.length-1,i+2)],m0=i===0?(y1-y0)/(x1-x0):(y1-p0[1])/(x1-p0[0]),m1=i+1===points.length-1?(y1-y0)/(x1-x0):(p3[1]-y0)/(p3[0]-x0),h=x1-x0;return(2*t*t*t-3*t*t+1)*y0+(t*t*t-2*t*t+t)*h*m0+(-2*t*t*t+3*t*t)*y1+(t*t*t-t*t)*h*m1;}
_drawCurvedBackFlap(ctx,theta,weight){const g=this._ref08FlapBlendContext;if(!g)return;g.setTransform(1,0,0,1,0,0);g.globalCompositeOperation='source-over';g.globalAlpha=1;g.clearRect(0,0,this._ref08FlapBlend.width,this._ref08FlapBlend.height);g.globalCompositeOperation='lighter';g.globalAlpha=1-weight;g.drawImage(this._ref08FlapBase,0,0);g.globalAlpha=weight;g.drawImage(this._ref08FlapTarget,0,0);g.globalCompositeOperation='source-over';g.globalAlpha=1;const tip=this._flapPoint(CX,theta);ctx.drawImage(this._ref08FlapBlend,80,tip.y);}
_drawFlap(ctx,theta,push=0){const front=theta<Math.PI/2,img=front?this.assets.flapFront:this.assets.flapBack,w=front?0:smoothStep5(segment(theta,OPEN_FLAP.from,OPEN_FLAP.to))*(1-.78*clamp(push,0,1)),k=1+(OPEN_FLAP.scale-1)*w,dx=OPEN_FLAP.dx*w;let L={x:80,y:HINGE_Y},R={x:852,y:HINGE_Y},tip=this._flapPoint(CX,theta);if(w>0){const z=FLAP_DEPTH*k*Math.sin(theta),q=FLAP_FOCAL/(FLAP_FOCAL-z);L={x:CX-(CX-80)*k+dx,y:HINGE_Y};R={x:CX+(852-CX)*k+dx,y:HINGE_Y};tip={x:CX+dx,y:HINGE_Y+FLAP_DEPTH*k*Math.cos(theta)*q};}const poly=[L,R,tip],lift=Math.sin(theta),round=OPEN_FLAP.tipRadius*w,rf=OPEN_FLAP.shoulder*w;if(lift>.025){ctx.save();ctx.filter='blur('+(5+12*lift)+'px)';ctx.fillStyle='rgba(17,4,8,'+(.13+.18*lift)+')';ctx.beginPath();if(w>0)flapOutline(ctx,tip,L,R,round,rf,4,7);else{ctx.moveTo(L.x+4,L.y+7);ctx.lineTo(R.x+4,R.y+7);ctx.lineTo(tip.x+4,tip.y+7);ctx.closePath();}ctx.fill();ctx.restore();}if(!front&&push>0){ctx.save();if(w>0){ctx.beginPath();flapOutline(ctx,tip,L,R,round,rf);ctx.clip();ctx.translate(CX+dx,HINGE_Y);ctx.scale(k,k);ctx.translate(-CX,-HINGE_Y);}this._drawCurvedBackFlap(ctx,theta,push);ctx.restore();}else if(front)drawTriangle(ctx,img,[{x:0,y:0},{x:772,y:0},{x:386,y:346}],poly);else if(w>0){const m=affine({x:0,y:370},{x:772,y:370},{x:386,y:0},L,R,tip);if(m){ctx.save();ctx.beginPath();flapOutline(ctx,tip,L,R,round,rf);ctx.clip();ctx.transform(m.a,m.b,m.c,m.d,m.e,m.f);ctx.drawImage(img,0,0);ctx.restore();}}else drawTriangle(ctx,img,[{x:0,y:370},{x:772,y:370},{x:386,y:0}],poly);}
_drawLip(ctx,theta){const k=Math.cos(theta);if(k<=0)return;ctx.drawImage(this.assets.lip,LIP.x,HINGE_Y-(HINGE_Y-LIP.y)*k,LIP.w,LIP.h*k);}
_sealPose(t){
 const attach=(at)=>{
  const motion=this.sample(at),tip=this._flapPoint(CX,motion.flapAngle),u=easeOut(segment(at,.78,TIMELINE.sealPeel[0]));
  return{x:tip.x+lerp(4+SEAL_SETTLED.dx,6,u),y:tip.y+lerp(-9+SEAL_SETTLED.dy,-2,u),rot:0,sx:lerp(SEAL_SETTLED.scale,1.15,u),sy:lerp(SEAL_SETTLED.scale,1.15,u),shadow:0,attached:true};
 };
 const release=attach(TIMELINE.sealPeel[0]),land={x:474,y:1401};
 if(t<=TIMELINE.sealPeel[0])return attach(t);
 if(t<TIMELINE.sealPeel[1]){
  const u=easeOut(segment(t,...TIMELINE.sealPeel));
  return{x:lerp(release.x,release.x+2,u),y:lerp(release.y,release.y-3,u),rot:0,sx:1.15,sy:1.15,shadow:.12,attached:false};
 }
 const start={x:release.x+2,y:release.y-3},u=easeInOut(segment(t,...TIMELINE.sealFall));
 const bezier=(p0,p1,p2,p3)=>Math.pow(1-u,3)*p0+3*Math.pow(1-u,2)*u*p1+3*(1-u)*u*u*p2+Math.pow(u,3)*p3;
 return{
  x:bezier(start.x,480,478,land.x),
  y:bezier(start.y,start.y+55,land.y-65,land.y),
  rot:lerp(0,.015,u),
  sx:lerp(1.15,1.02,u),
  sy:lerp(1.15,1.02,u),
  shadow:lerp(.12,.35,easeOut(u)),
  attached:false
 };
}
_drawSeal(ctx,t){const p=this._sealPose(t),frame=this.sample(t).sealFraming||{scale:1,dx:0,dy:0},sc=this._ensureSealShadowCache();ctx.save();ctx.globalAlpha=.18+.27*p.shadow;ctx.drawImage(sc,p.x+3+frame.dx-80*frame.scale,p.y+8+frame.dy-45*frame.scale,160*frame.scale,90*frame.scale);ctx.restore();ctx.save();ctx.translate(p.x+frame.dx,p.y+frame.dy);ctx.rotate(p.rot);ctx.scale(p.sx*frame.scale,p.sy*frame.scale);ctx.drawImage(p.attached?this.assets.seal:this.assets.sealCoin,-73,-73,146,146);ctx.restore();}
_buildCardArtworkCache(){const card=this.assets.card,w=card.naturalWidth||card.width,h=card.naturalHeight||card.height,rgb=document.createElement('canvas');rgb.width=w;rgb.height=h;const rctx=rgb.getContext('2d',{willReadFrequently:true});rctx.drawImage(card,0,0,w,h);const pixels=rctx.getImageData(0,0,w,h);for(let i=3;i<pixels.data.length;i+=4)pixels.data[i]=255;rctx.putImageData(pixels,0,0);this._cardArtworkRgb=rgb;this._cardArtworkCanvas=document.createElement('canvas');this._cardArtworkCanvas.width=w;this._cardArtworkCanvas.height=h;this._cardArtworkContext=this._cardArtworkCanvas.getContext('2d');if(this.assets.cardShadow){const pad=24,sc=document.createElement('canvas');sc.width=w+pad*2;sc.height=h+pad*2;const sg=sc.getContext('2d');sg.shadowColor='rgba(18,5,7,.82)';sg.shadowBlur=18;sg.shadowOffsetY=12;sg.drawImage(this.assets.cardShadow,pad,pad,w,h);this._cardBlurredShadow=sc;}}
_registeredCardArtwork(registration,rotation,scaleX,scaleY){if(registration?.weight&&!this._cardArtworkContext)this._buildCardArtworkCache();if(!registration?.weight||!this._cardArtworkContext)return this._d2BypassCardMask?this.assets.card:this.assets.cardShadow;const src=this._cardArtworkRgb,mask=this._d2BypassCardMask?this.assets.card:this.assets.cardShadow,ctx=this._cardArtworkContext,w=src.width,h=src.height,cos=Math.cos(rotation),sin=Math.sin(rotation),dx=(cos*registration.dx+sin*registration.dy)/scaleX,dy=(-sin*registration.dx+cos*registration.dy)/scaleY;ctx.setTransform(1,0,0,1,0,0);ctx.globalCompositeOperation='source-over';ctx.globalAlpha=1;ctx.clearRect(0,0,w,h);ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';ctx.drawImage(src,dx,dy);if(dx>0)ctx.drawImage(src,0,0,1,h,0,dy,dx,h);else if(dx<0)ctx.drawImage(src,w-1,0,1,h,w+dx,dy,-dx,h);if(dy>0)ctx.drawImage(src,0,0,w,1,dx,0,w,dy);else if(dy<0)ctx.drawImage(src,0,h-1,w,1,dx,h+dy,w,-dy);if(dx&&dy){const sx=dx>0?0:w-1,sy=dy>0?0:h-1,tx=dx>0?0:w+dx,ty=dy>0?0:h+dy;ctx.drawImage(src,sx,sy,1,1,tx,ty,Math.abs(dx),Math.abs(dy));}ctx.globalCompositeOperation='destination-in';ctx.drawImage(mask,0,0,w,h);ctx.globalCompositeOperation='source-over';return this._cardArtworkCanvas;}
_drawCard(ctx,s,t){if(t<C1.start)return;const b=BOX.card,x=b.x,y=b.y+s.cardOffset,progress=smoothStep5(segment(t,...TIMELINE.cardExtract)),pose=s.cardPose||{scaleX:1,scaleY:1,rotation:0,dx:0,dy:0},frame=s.cardFraming||{scaleX:1,scaleY:1,dx:0,dy:0},rotation=s.cardTilt+pose.rotation,scaleX=s.cardScale*pose.scaleX*frame.scaleX,scaleY=lerp(.975,1,progress)*pose.scaleY*frame.scaleY,artwork=this._registeredCardArtwork(s.cardArtwork,rotation,scaleX,scaleY);ctx.save();ctx.translate(x+CARD_PIVOT_X+pose.dx+frame.dx,y+CARD_PIVOT_Y+pose.dy+frame.dy);ctx.rotate(rotation);ctx.scale(scaleX,scaleY);ctx.translate(-CARD_PIVOT_X,-CARD_PIVOT_Y);ctx.save();ctx.globalAlpha=s.cardShadow;if(this._cardBlurredShadow)ctx.drawImage(this._cardBlurredShadow,-22,-21,b.w+48,b.h+48);else{ctx.shadowColor='rgba(18,5,7,.82)';ctx.shadowBlur=18;ctx.shadowOffsetY=12;ctx.drawImage(this.assets.cardShadow,2,3,b.w,b.h);}ctx.restore();ctx.drawImage(artwork,0,0,b.w,b.h);ctx.restore();}
_pocketLip(t){
 let left=850,center=1158,right=850;
 if(t<2.4){const u=easeInOut(segment(t,1.92,2.4));left=lerp(850,890,u);center=lerp(1158,890,u);right=lerp(850,890,u);}
 else if(t<6.38){const u=easeInOut(segment(t,2.4,6.38));left=right=890;center=lerp(890,936,u);}
 else{const u=easeInOut(segment(t,6.38,7.15));left=right=lerp(890,850,u);center=lerp(936,1158,u);}
 // Task 1K C1: time-local Ref04 correction, exactly zero outside [C1.start,C1.end).
 if(t>=C1.start&&t<C1.end){
  if(t<C1.flatEnd){
   // Sides ease to the flat Ref04 lip. The centre keeps the original V but is clamped to the closing front flap, so the V stays behind the flap and is flat before the card is exposed.
   const s=smoothStep5(segment(t,C1.start,C1.lipSettle)),tipAt=tt=>this._flapPoint(CX,Math.PI*.995*easeInOut(segment(tt,...TIMELINE.flapOpen))).y,gap=(1158-tipAt(C1.start))*(1-s);
   center=Math.max(C1.lip,Math.min(center,tipAt(t)+gap));left=lerp(left,C1.lip,s);right=lerp(right,C1.lip,s);
  }else{
   const e=smoothStep5(segment(t,C1.flatEnd,C1.end));
   left=lerp(C1.lip,left,e);center=lerp(C1.lip,center,e);right=lerp(C1.lip,right,e);
  }
 }
 return{left,center,right};
}
_drawPocket(ctx,t){
 const lip=this._pocketLip(t);
 // Ref07's card lower edge is a rounded V, not a straight two-segment V.
 // Ref06 uses its own measured, nearly level lower exposure before morphing to Ref07.
 const target=[[80,850],[120,877],[140,888],[160,906],[180,923],[200,940],[220,957],[240,974],[260,991],[280,1008],[300,1025],[320,1042],[340,1059],[360,1076],[380,1094],[400,1111],[420,1129],[440,1146],[446,1152],[450,1155],[454,1159],[458,1161],[462,1162],[466,1163],[470,1164],[474,1164],[478,1163],[482,1163],[486,1162],[490,1161],[494,1159],[498,1157],[502,1154],[510,1147],[540,1123],[580,1086],[620,1049],[660,1012],[700,975],[740,939],[780,902],[852,850]];
 const profileAt=(points,x)=>{
  let lo=0,hi=points.length-1;
  while(hi-lo>1){const mid=(lo+hi)>>1;if(points[mid][0]<=x)lo=mid;else hi=mid;}
  const a=points[lo],b=points[hi],u=clamp((x-a[0])/(b[0]-a[0]),0,1);
  return lerp(a[1],b[1],u);
 };
 // B1-C7 (owner Option A): the paper silhouette recedes from the flap edge to the Ref07 V over t=1.92..2.04 (smoothstep) and the V is held until Ref07 at t=7.15.
 if(t>=C1.start&&t<7.15){
  const q=clamp((t-C1.start)/(2.04-C1.start),0,1),e=q*q*(3-2*q),tip=e<1?this._flapPoint(CX,this.sample(t).flapAngle):null;
  const xs=e<1?[...new Set([...target.map(([x])=>x),...Array.from({length:194},(_,i)=>80+i*4),CX])].sort((a,b)=>a-b):target.map(([x])=>x);
  const yv=(x)=>{const v=profileAt(target,x);if(!tip)return v;const f=Math.min(v,812+(tip.y-812)*(x<=CX?(x-80)/(CX-80):(852-x)/(852-CX))-C1.seam);return f+(v-f)*e;};
  ctx.save();ctx.beginPath();ctx.moveTo(xs[0],yv(xs[0]));
  for(const x of xs.slice(1))ctx.lineTo(x,yv(x));
  ctx.lineTo(900,1500);ctx.lineTo(60,1500);ctx.closePath();ctx.clip();
  ctx.drawImage(this.assets.pocket,BOX.pocket.x,BOX.pocket.y,BOX.pocket.w,BOX.pocket.h);ctx.restore();
  return;
 }
 const baseAt=(x)=>x<=466?lerp(lip.left,lip.center,(x-80)/(466-80)):lerp(lip.center,lip.right,(x-466)/(852-466));
 const c1Edge=t>=C1.start&&t<C1.flatEnd?(tip=>x=>812+(tip.y-812)*(x<=CX?(x-80)/(CX-80):(852-x)/(852-CX))-C1.seam)(this._flapPoint(CX,this.sample(t).flapAngle)):null;
 const ref07Blend=easeInOut(segment(t,6.38,7.15)),ref08Blend=smoothStep5(segment(t,...TIMELINE.pushIn));
 // Owner-directed correction: preserve the exact Ref05 pose, then open the pocket toward one measured intermediate profile.
 // The intermediate profile is 35% of the Ref06-to-Ref07 contour and is reached by t=3.55, then held through Ref06.
 const yAt=(x)=>{
  if(t<=2.4)return c1Edge?Math.max(lip.left,Math.min(baseAt(x),c1Edge(x))):baseAt(x);
  if(t>=7.15)return ref08Blend>0?lerp(profileAt(target,x),profileAt(REF08_POCKET_PROFILE,x),ref08Blend):profileAt(target,x);
  const measured=profileAt(REF06_POCKET_PROFILE,x),ref07=profileAt(target,x);
  const directedMid=lerp(measured,ref07,MID_EXTRACTION_V_FRACTION);
  if(t<6.38)return lerp(baseAt(x),directedMid,midExtractionProgress(t));
  return lerp(directedMid,ref07,ref07Blend);
 };
 // Add the dense Ref06 samples while either transition is active. Keep the original
 // Ref05 and Ref07 vertex sets at their exact endpoints for byte-stable keyframes.
 const c1Xs=c1Edge?Array.from({length:194},(_,i)=>80+i*4).concat([CX]):[];
 const pathX=c1Edge?[...new Set([...target.map(([x])=>x),...c1Xs])].sort((a,b)=>a-b):(t<=2.4||(t>=7.15&&!ref08Blend))?target.map(([x])=>x):[...new Set([...target.map(([x])=>x),...(t>2.4&&t<7.15?REF06_POCKET_PROFILE:[]).map(([x])=>x),...(ref08Blend?REF08_POCKET_PROFILE:[]).map(([x])=>x)])].sort((a,b)=>a-b);
 ctx.save();ctx.beginPath();ctx.moveTo(80,yAt(80));
 for(const x of pathX.slice(1))ctx.lineTo(x,yAt(x));
 ctx.lineTo(900,1500);ctx.lineTo(60,1500);ctx.closePath();ctx.clip();
 ctx.drawImage(this.assets.pocket,BOX.pocket.x,BOX.pocket.y,BOX.pocket.w,BOX.pocket.h);ctx.restore();
}

_holdRimWeight(t){
 const enter=easeInOut(segment(t,5.80,6.95));
 const leave=1-smoothStep5(segment(t,...TIMELINE.pushIn));
 return clamp(enter*leave,0,1);
}
_drawHoldRim(ctx,t){
 const weight=this._holdRimWeight(t);
 if(weight<=0||!this.assets.holdRim)return;
 ctx.save();ctx.globalAlpha=weight;ctx.drawImage(this.assets.holdRim,0,0,W,H);ctx.restore();
}

_drawEnvelopeLayers(ctx,s,t,drawAttachedSeal=true){
  // Ref08 keeps the burgundy envelope body below the source asset's transparent
  // tail. Extend only the lower body edge through the push so no table strip opens.
  const bodyHeight=BOX.body.h+58*(s.push||0);
  ctx.drawImage(this.assets.body,BOX.body.x,BOX.body.y,BOX.body.w,bodyHeight);
 ctx.save();ctx.beginPath();MOUTH_CLIP.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.closePath();ctx.clip();ctx.drawImage(this.assets.innerMouth,75,812,783,350);ctx.restore();
 const flapBehind=s.flap>=.52;
 if(flapBehind)this._drawFlap(ctx,s.flapAngle,s.push);
 ctx.save();ctx.beginPath();ctx.rect(-2000,-2000,5000,2000+ENV_BOTTOM);ctx.clip();this._drawCard(ctx,s,t);ctx.restore();
 this._drawPocket(ctx,t);this._drawHoldRim(ctx,t);
 if(!flapBehind){this._drawFlap(ctx,s.flapAngle,s.push);this._drawLip(ctx,s.flapAngle);}
 const sealPose=this._sealPose(t);if(drawAttachedSeal&&sealPose.attached)this._drawSeal(ctx,t);
}
_buildSettleComposite(){
 const c=document.createElement('canvas');c.width=W;c.height=H;const g=c.getContext('2d');
 if(!g)throw new Error('Could not create settle composite canvas.');
 this._drawEnvelopeLayers(g,this.sample(0),0,false);this.settleComposite=c;
}
_settleHomography(settle){
 const amount=clamp(settle,0,1);
 const dst=SETTLE_SOURCE_QUAD.map((p,i)=>[
  lerp(SETTLE_TARGET_QUAD[i][0],p[0],amount),
  lerp(SETTLE_TARGET_QUAD[i][1],p[1],amount)
 ]);
 return homographyFromQuads(SETTLE_SOURCE_QUAD,dst);
}
_drawSealOnSettlingPlane(ctx,m,settle){
 // The seal rides the settling plane at a fixed anchor. Its scale and offset blend from the Ref01 pose (amount=1) to the Ref02 pose (amount=0),
 // which is exactly _sealPose(0.78). The shadow keeps its original scale law (1.05 -> 1.0), so it still meets the unscaled attached-path shadow.
 const amount=1-clamp(settle,0,1),p={x:SEAL_ANCHOR.x,y:SEAL_ANCHOR.y,shadow:0};
 const center=projectHomography(m,p.x,p.y),px=projectHomography(m,p.x+1,p.y),py=projectHomography(m,p.x,p.y+1);
 const cx=center.x+lerp(SEAL_SETTLED.dx,SEAL_SETTLE_START.dx,amount),cy=center.y+lerp(SEAL_SETTLED.dy,SEAL_SETTLE_START.dy,amount);
 const plane=(scale)=>{const a=(px.x-center.x)*scale,b=(px.y-center.y)*scale,c=(py.x-center.x)*scale,d=(py.y-center.y)*scale;return[a,b,c,d,cx-a*p.x-c*p.y,cy-b*p.x-d*p.y];};
 ctx.save();ctx.transform(...plane(1+.05*amount));ctx.globalAlpha=.18+.27*p.shadow;ctx.drawImage(this._ensureSealShadowCache(),p.x+3-80,p.y+8-45,160,90);ctx.restore();
 ctx.save();ctx.transform(...plane(lerp(SEAL_SETTLED.scale,SEAL_SETTLE_START.scale,amount)));ctx.drawImage(this.assets.seal,p.x-73,p.y-73,146,146);ctx.restore();
}
_drawSettlingPose(ctx,settle){
 const m=this._settleHomography(settle);drawPerspectiveMesh(ctx,this.settleComposite,m);this._drawSealOnSettlingPlane(ctx,m,settle);
}
_drawAmbientVines(ctx,ta){const im=this.assets.ambientVines;if(!im)return;const k=Math.PI*2;drawAmbientMesh(ctx,im,0,0,280,192,220,0,280,192,5,4,(u,v,x,y)=>{const w=smooth01(v/.85),p=x*.015+y*.01;return[4.2*w*Math.sin(k*ta/3.7+p)+1.4*w*Math.sin(k*ta/1.7+p*2.1),1.2*w*Math.sin(k*ta/4.3+p+1.1)];});}
_drawAmbientDrapery(ctx,ta){const im=this.assets.ambientDrapery;if(!im)return;const k=Math.PI*2;drawAmbientMesh(ctx,im,0,0,496,900,445,0,496,900,4,6,(u,v,x,y)=>{const w=smooth01((1-u)/.75)*smooth01(v/.25)*smooth01((1-v)/.2),p=y*.004+x*.003;return[2.5*w*Math.sin(k*ta/6.1+p)+.8*w*Math.sin(k*ta/3.1+p*1.9),.7*w*Math.sin(k*ta/5.3+p+.9)];});}
_drawAmbientLightShimmer(ctx,ta){const k=Math.PI*2,a=.018*(.5+.5*Math.sin(k*ta/7.3+.6*Math.sin(k*ta/4.1)));if(a<=1e-4)return;ctx.save();ctx.globalAlpha=a;const g=ctx.createRadialGradient(260,320,30,260,320,220);g.addColorStop(0,'rgba(255,235,195,1)');g.addColorStop(1,'rgba(255,235,195,0)');ctx.fillStyle=g;ctx.fillRect(0,0,500,540);ctx.restore();}
_drawForegroundPlants(ctx,s,ta){const useAmb=ta>0&&!!this.assets.sceneAmbientPlate;const disp=(u,v,x,y)=>{const w=smooth01(u/.35)*smooth01((1-v)/.25),k=Math.PI*2,p=x*.011+y*.009;return[5.2*w*Math.sin(k*ta/4.3+p)+1.6*w*Math.sin(k*ta/2.3+p*2.2),2.4*w*Math.sin(k*ta/5.1+p+1.3)+.9*w*Math.sin(k*ta/2.7+p*1.7)];};const drawLayer=(im,sx0,sy0,sw,sh,dx0,dy0,dw,dh)=>{if(useAmb)drawAmbientMesh(ctx,im,sx0,sy0,sw,sh,dx0,dy0,dw,dh,5,6,disp);else ctx.drawImage(im,sx0,sy0,sw,sh,dx0,dy0,dw,dh);};if(s.push>0&&this._plantsBlurredCache){const r=this._plantsBlurredRect;if(s.push<1){ctx.save();ctx.globalAlpha=1-s.push;drawLayer(this.assets.plants,0,1080,400,430,0,1080,400,430);ctx.restore();}ctx.save();ctx.globalAlpha=s.push;drawLayer(this._plantsBlurredCache,16,12,400,430,0,1080,400,430);ctx.restore();}else{drawLayer(this.assets.plants,0,1080,400,430,0,1080,400,430);}}
render(t=this.time,ambientTime=this.ambientTime){
 if(!this.assets.scene||!this.ctx)return;this.time=clamp(t,0,TIMELINE.duration);
 const ta=this.ambientEnabled&&!this.reduceMotion?(Number.isFinite(ambientTime)?Math.max(0,ambientTime):this.ambientTime):0;
 const s=this.sample(this.time),ctx=this.ctx,w=this.canvas.width,h=this.canvas.height;
 if(s.settle<1-1e-8&&!this.settleComposite)this._buildSettleComposite();
 if(s.push>0&&(!this._ref08BlurredScene||!this._ref08FlapBlend))this._ensureLateCachesSync();
 ctx.setTransform(1,0,0,1,0,0);ctx.clearRect(0,0,w,h);this._drawBackground(ctx,w,h);
 this._sceneTransform(ctx,w,h,s);
 const useAmbPlate=ta>0&&!!this.assets.sceneAmbientPlate;
 ctx.drawImage(useAmbPlate?this.assets.sceneAmbientPlate:this.assets.scene,0,0,W,H);
 if(s.push>0&&(useAmbPlate?this._ref08BlurredAmbientPlate:this._ref08BlurredScene)){ctx.save();ctx.globalAlpha=s.push;ctx.drawImage(useAmbPlate?this._ref08BlurredAmbientPlate:this._ref08BlurredScene,0,0,W,H);ctx.restore();}
 if(useAmbPlate){this._drawAmbientLightShimmer(ctx,ta);this._drawAmbientVines(ctx,ta);this._drawAmbientDrapery(ctx,ta);}
 const sealPose=this._sealPose(this.time);
 if(s.settle<1-1e-8&&this.settleComposite)this._drawSettlingPose(ctx,s.settle);
 else{ctx.save();this._drawEnvelopeLayers(ctx,s,this.time,true);ctx.restore();}
 this._drawForegroundPlants(ctx,s,ta);
 if(!sealPose.attached)this._drawSeal(ctx,this.time);
 if(this.time>=TIMELINE.objectSettle[1])this._releaseSettleComposite();
 if(this.time>=TIMELINE.fullReveal[1])this._releaseCardArtworkCache();
 if(this.time>=TIMELINE.duration)this._releaseLateCaches();
}
seek(t,ambientTime=this.ambientTime){this.time=clamp(Number(t)||0,0,TIMELINE.duration);if(Number.isFinite(ambientTime))this.ambientTime=Math.max(0,ambientTime);this.render(this.time,this.ambientTime);this._notifyProgress(this.time);return this.time;}
_startAmbientLoop(){if(this._ambientRaf||!this.ambientEnabled||this.reduceMotion||this.state==='destroyed')return;const step=(now)=>{this._ambientRaf=0;if(!this.ambientEnabled||this.reduceMotion||this.state==='destroyed')return;if(this.state==='playing')return;if(!document.hidden&&now-this._ambientLastMs>=33){this._ambientLastMs=now;this.ambientTime=(now-this._ambientEpoch)/1000;this.render(this.time,this.ambientTime);}this._ambientRaf=requestAnimationFrame(step);};this._ambientRaf=requestAnimationFrame(step);}
play(){
 if(!this.assets.scene)throw new Error('Call preload() before play().');
 if(this.state==='playing'||this.state==='preparing')return this.playPromise||Promise.resolve();
 if(this.state==='complete')this.reset();
 this.state='preparing';this.completeNotified=false;this._emitState();
 this.playPromise=new Promise((resolve,reject)=>{this.resolvePlay=resolve;this.rejectPlay=reject;});
 Promise.resolve(this._deferredAssetsPromise).then(ok=>{
  if(ok===false||this._deferredError)throw this._deferredError||new Error('Deferred assets failed to load.');
  return this._ensureLateCaches();
 }).then(()=>{
  if(this.state!=='preparing')return;
  if(!this._cardArtworkContext)this._buildCardArtworkCache();
  this.state='playing';this.startTime=performance.now()-this.time*1000;this._emitState();
  if(this.reduceMotion){this.finish();return;}
  this.raf=requestAnimationFrame(this._tick.bind(this));
 }).catch(error=>{
  this.state='error';this._emitState();
  this.rejectPlay?.(error);this.rejectPlay=null;this.resolvePlay=null;
 });
 return this.playPromise;
}
_tick(now){if(this.state!=='playing')return;this.time=Math.min(TIMELINE.duration,(now-this.startTime)/1000);if(this.ambientEnabled&&!this.reduceMotion)this.ambientTime=(now-this._ambientEpoch)/1000;this.render(this.time,this.ambientTime);this._notifyProgress(this.time);if(this.time>=TIMELINE.duration){this.finish();return;}this.raf=requestAnimationFrame(this._tick.bind(this));}
finish(){cancelAnimationFrame(this.raf);this.raf=0;this.time=TIMELINE.duration;this.render(this.time,this.ambientTime);this.state='complete';this._emitState();if(!this.completeNotified){this.completeNotified=true;this.options.onComplete?.();}this.resolvePlay?.();this.resolvePlay=null;}
skip(){this.finish();}
reset(){cancelAnimationFrame(this.raf);this.raf=0;this.time=0;this.state='ready';this.completeNotified=false;if(!this.settleComposite)this._buildSettleComposite();this.render(0,this.ambientTime);this._emitState();if(this.ambientEnabled)this._startAmbientLoop();return this;}
destroy(){cancelAnimationFrame(this.raf);this.raf=0;cancelAnimationFrame(this._ambientRaf);this._ambientRaf=0;window.removeEventListener('resize',this._resize);this._releaseSettleComposite();this._releaseCardArtworkCache();this._releaseLateCaches();this._releaseBgCache();this._releaseCanvasSurface(this._sealShadowCache);this._sealShadowCache=null;this.state='destroyed';this._emitState();}
}
DZEnvelopeEngine.TIMELINE=TIMELINE;DZEnvelopeEngine.create=(canvas,options)=>new DZEnvelopeEngine(canvas,options);window.DZEnvelopeEngine=DZEnvelopeEngine;
})();
