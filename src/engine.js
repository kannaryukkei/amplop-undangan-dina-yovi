/*
 * Dina & Zulfan — Physical Envelope Engine R5 baseline
 *
 * Current R5 baseline fixes three structural defects found in earlier experiments:
 * 1) the opening settle rotates the stationery group, never the camera/background;
 * 2) the invitation is a full rectangular sheet, sliding behind the V-pocket;
 * 3) the background is a clean, single plate and the duplicate hinge/card-sliver lines
 *    are removed. The flap is a separate projected sheet rotating around its top hinge.
 */
(() => {
  'use strict';

  const W = 941, H = 1672;
  const CX = 465;
  const PIVOT_Y = 1149;
  const HINGE_Y = 812;
  const FLAP_DEPTH = 346;
  const FLAP_FOCAL = 2200;

  const BOX = Object.freeze({
    body: { x: 75, y: 812, w: 783, h: 646 },
    pocket: { x: 75, y: 850, w: 783, h: 608 },
    card: { x: 120, y: 560, w: 670, h: 598 },
    flapFront: { x: 80, y: 812, w: 772, h: 346 },
    flapBack: { x: 80, y: 442, w: 772, h: 370 }
  });

  const TIMELINE = Object.freeze({
    duration: 10.8,
    objectSettle: [0.0, 0.78],
    sealPeel: [0.92, 1.48],
    sealFall: [1.48, 2.72],
    flapOpen: [1.42, 2.82],
    cardExtract: [1.92, 6.38],
    fullReveal: [6.1, 7.15],
    pushIn: [8.05, 10.8]
  });

  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const segment = (t, a, b) => clamp((t - a) / Math.max(0.0001, b - a), 0, 1);
  const easeInOut = t => { const x=clamp(t,0,1); return x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2; };
  const easeOut = t => 1-Math.pow(1-clamp(t,0,1),3);
  const easeOutBack = t => { const x=clamp(t,0,1),c1=1.05,c3=c1+1;return 1+c3*Math.pow(x-1,3)+c1*Math.pow(x-1,2); };

  const DEFAULTS = {
    assetBase: 'assets/', assetMap: null,
    onComplete: null, onProgress: null, onStateChange: null
  };

  function loadImage(src) {
    return new Promise((resolve,reject)=>{
      const im=new Image();
      im.onload=()=>resolve(im);
      im.onerror=()=>reject(new Error(`Could not load asset: ${src}`));
      im.src=src;
    });
  }

  function affineFromTriangles(s0,s1,s2,d0,d1,d2) {
    const det=(s1.x-s0.x)*(s2.y-s0.y)-(s2.x-s0.x)*(s1.y-s0.y);
    if(Math.abs(det)<1e-5)return null;
    const a=((d1.x-d0.x)*(s2.y-s0.y)-(d2.x-d0.x)*(s1.y-s0.y))/det;
    const c=((d2.x-d0.x)*(s1.x-s0.x)-(d1.x-d0.x)*(s2.x-s0.x))/det;
    const b=((d1.y-d0.y)*(s2.x-s0.x)-(d2.y-d0.y)*(s1.x-s0.x))/det;
    const d=((d2.y-d0.y)*(s1.x-s0.x)-(d1.y-d0.y)*(s2.x-s0.x))/det;
    return {a,b,c,d,e:d0.x-a*s0.x-c*s0.y,f:d0.y-b*s0.x-d*s0.y};
  }

  function drawTriangle(ctx,img,srcPts,dstPts) {
    const m=affineFromTriangles(srcPts[0],srcPts[1],srcPts[2],dstPts[0],dstPts[1],dstPts[2]);
    if(!m)return;
    ctx.save();
    ctx.beginPath();ctx.moveTo(dstPts[0].x,dstPts[0].y);ctx.lineTo(dstPts[1].x,dstPts[1].y);ctx.lineTo(dstPts[2].x,dstPts[2].y);ctx.closePath();ctx.clip();
    ctx.transform(m.a,m.b,m.c,m.d,m.e,m.f);ctx.drawImage(img,0,0);ctx.restore();
  }

  class DZEnvelopeEngine {
    constructor(canvas,options={}) {
      if(!canvas?.getContext)throw new TypeError('A Canvas element is required.');
      this.canvas=canvas;this.ctx=canvas.getContext('2d',{alpha:false,desynchronized:true});
      if(!this.ctx)throw new Error('Canvas 2D is unavailable.');
      this.options={...DEFAULTS,...options};this.assets={};this.state='idle';
      this.time=0;this.raf=0;this.startTime=0;this.playPromise=null;this.resolvePlay=null;this.completeNotified=false;
      this.reduceMotion=window.matchMedia?.('(prefers-reduced-motion: reduce)').matches||false;
      this._resize=this.resize.bind(this);window.addEventListener('resize',this._resize,{passive:true});this.resize();
    }

    async preload() {
      const map=this.options.assetMap||{};
      const files={
        scene:'scene-static.webp',body:'envelope-body-open.webp',innerMouth:'inner-mouth.webp',pocket:'front-pocket.webp',plants:'foreground-plants.webp',
        flapFront:'flap-front.webp',flapBack:'flap-back.webp',card:'invitation-card-rect.webp',seal:'dz-seal.webp'
      };
      const loaded=await Promise.all(Object.entries(files).map(async([key,file])=>[key,await loadImage(map[key]||`${this.options.assetBase}${file}`)]));
      this.assets=Object.fromEntries(loaded);this.render(0);this.state='ready';this._emitState();return true;
    }

    resize() {
      const r=this.canvas.getBoundingClientRect();if(!r.width||!r.height)return;
      const dpr=Math.min(2,Math.max(1,window.devicePixelRatio||1));
      const cw=Math.round(r.width*dpr),ch=Math.round(r.height*dpr);
      if(this.canvas.width!==cw||this.canvas.height!==ch){this.canvas.width=cw;this.canvas.height=ch;}
      this.render(this.time);
    }

    _emitState(){this.options.onStateChange?.(this.state);}
    _notifyProgress(t){this.options.onProgress?.(clamp(t/TIMELINE.duration,0,1),t,TIMELINE.duration);}

    sample(t) {
      const settle=easeInOut(segment(t,...TIMELINE.objectSettle));
      const sealPeel=easeOut(segment(t,...TIMELINE.sealPeel));
      const sealFall=easeInOut(segment(t,...TIMELINE.sealFall));
      const flap=easeInOut(segment(t,...TIMELINE.flapOpen));
      const extraction=easeInOut(segment(t,...TIMELINE.cardExtract));
      const reveal=easeOutBack(segment(t,...TIMELINE.fullReveal));
      const push=easeInOut(segment(t,...TIMELINE.pushIn));

      const cardOffset=lerp(280,0,extraction);
      const objectAngle=lerp(-3.6*Math.PI/180,0,settle);
      const flapAngle=Math.PI*.995*flap;
      const camScale=lerp(1,1.40,push);
      const camX=0;
      const camY=lerp(0,-20,push);
      const cardScale=lerp(.975,1,easeOut(segment(t,1.92,6.8)));
      const cardTilt=lerp(-.28*Math.PI/180,0,easeOut(segment(t,1.92,6.2)));
      const cardShadow=lerp(.12,.34,extraction);
      return {settle,sealPeel,sealFall,flap,extraction,reveal,push,cardOffset,objectAngle,flapAngle,camScale,camX,camY,cardScale,cardTilt,cardShadow};
    }

    _drawBackground(ctx,w,h) {
      const img=this.assets.scene;
      const cover=Math.max(w/W,h/H),cw=W*cover,ch=H*cover,ox=(w-cw)/2,oy=(h-ch)/2;
      ctx.save();ctx.filter='blur(24px) brightness(.68) saturate(.92)';ctx.drawImage(img,ox-28,oy-28,cw+56,ch+56);ctx.restore();
      const g=ctx.createLinearGradient(0,0,0,h);g.addColorStop(0,'rgba(20,14,10,.07)');g.addColorStop(.5,'rgba(20,14,10,0)');g.addColorStop(1,'rgba(20,14,10,.10)');
      ctx.fillStyle=g;ctx.fillRect(0,0,w,h);
    }

    _sceneTransform(ctx,w,h,s) {
      const narrow=w/h<.54;
      const scale=narrow?Math.max(w/W,h/H):Math.min(w/W,h/H);
      const cw=W*scale,ch=H*scale,ox=narrow?(w-cw)*.43:(w-cw)/2,oy=(h-ch)/2;
      ctx.setTransform(scale,0,0,scale,ox,oy);
      ctx.translate(CX+s.camX,835+s.camY);ctx.scale(s.camScale,s.camScale);ctx.translate(-CX,-835);
    }

    _stationeryTransform(ctx,s) {
      ctx.translate(CX,PIVOT_Y);ctx.rotate(s.objectAngle);ctx.translate(-CX,-PIVOT_Y);
    }

    _flapPoint(x,theta) {
      const z=FLAP_DEPTH*Math.sin(theta),y=HINGE_Y+FLAP_DEPTH*Math.cos(theta);
      const q=FLAP_FOCAL/(FLAP_FOCAL-z);
      return {x:CX+(x-CX)*q,y:HINGE_Y+(y-HINGE_Y)*q};
    }

    _drawFlap(ctx,theta) {
      const front=theta<Math.PI/2;
      const img=front?this.assets.flapFront:this.assets.flapBack;
      const L={x:80,y:HINGE_Y},R={x:852,y:HINGE_Y},tip=this._flapPoint(CX,theta),poly=[L,R,tip];
      const lift=Math.sin(theta);
      if(lift>.025){
        ctx.save();ctx.filter=`blur(${5+12*lift}px)`;ctx.fillStyle=`rgba(17,4,8,${.13+.18*lift})`;
        ctx.beginPath();ctx.moveTo(L.x+4,L.y+7);ctx.lineTo(R.x+4,R.y+7);ctx.lineTo(tip.x+4,tip.y+7);ctx.closePath();ctx.fill();ctx.restore();
      }
      if(front){
        drawTriangle(ctx,img,[{x:0,y:0},{x:772,y:0},{x:386,y:346}],poly);
      }else{
        drawTriangle(ctx,img,[{x:0,y:370},{x:772,y:370},{x:386,y:0}],poly);
      }
    }

    _sealPose(t) {
      const start={x:469,y:1149};
      const land={x:465,y:1490};
      if(t<TIMELINE.sealPeel[0])return {x:start.x,y:start.y,rot:0,sx:1,sy:1,shadow:0,attached:true};
      if(t<TIMELINE.sealPeel[1]){
        const u=easeOut(segment(t,...TIMELINE.sealPeel));
        return {x:lerp(start.x,start.x-5,u),y:lerp(start.y,1080,u),rot:lerp(0,-.10,u),sx:1,sy:lerp(1,.92,u),shadow:.12,attached:false};
      }
      const u=easeInOut(segment(t,...TIMELINE.sealFall));
      const p={
        x:Math.pow(1-u,3)*464+3*Math.pow(1-u,2)*u*420+3*(1-u)*u*u*515+Math.pow(u,3)*land.x,
        y:Math.pow(1-u,3)*1080+3*Math.pow(1-u,2)*u*1080+3*(1-u)*u*u*1450+Math.pow(u,3)*land.y
      };
      const bounce=t>2.72?Math.sin(segment(t,2.72,3.05)*Math.PI)*5:0;
      return {x:p.x,y:p.y-bounce,rot:lerp(-.10,.14,u),sx:1,sy:lerp(.92,.48,u),shadow:clamp(u,0,1),attached:false};
    }

    _drawSeal(ctx,t) {
      const p=this._sealPose(t);
      ctx.save();ctx.globalAlpha=.18+.27*p.shadow;ctx.filter='blur(8px)';ctx.fillStyle='rgba(17,7,5,.7)';
      ctx.beginPath();ctx.ellipse(p.x+3,p.y+8,52,16,0,0,Math.PI*2);ctx.fill();ctx.restore();
      ctx.save();ctx.translate(p.x,p.y);ctx.rotate(p.rot);ctx.scale(p.sx,p.sy);ctx.drawImage(this.assets.seal,-73,-73,146,146);ctx.restore();
    }

    _drawCard(ctx,s,t) {
      if(t<TIMELINE.cardExtract[0])return;
      const b=BOX.card,x=b.x,y=b.y+s.cardOffset;
      const progress=easeOut(segment(t,TIMELINE.cardExtract[0],TIMELINE.cardExtract[1]));
      ctx.save();
      ctx.translate(x+b.w/2,y+b.h/2);ctx.rotate(s.cardTilt);ctx.scale(s.cardScale,lerp(.975,1,progress));ctx.translate(-b.w/2,-b.h/2);
      ctx.save();ctx.globalAlpha=s.cardShadow;ctx.shadowColor='rgba(18,5,7,.82)';ctx.shadowBlur=18;ctx.shadowOffsetY=12;
      ctx.drawImage(this.assets.card,2,3,b.w,b.h);ctx.restore();
      ctx.drawImage(this.assets.card,0,0,b.w,b.h);
      ctx.restore();
    }

    render(t=this.time) {
      if(!this.assets.scene||!this.ctx)return;
      this.time=clamp(t,0,TIMELINE.duration);
      const s=this.sample(this.time),ctx=this.ctx,w=this.canvas.width,h=this.canvas.height;
      ctx.setTransform(1,0,0,1,0,0);ctx.clearRect(0,0,w,h);this._drawBackground(ctx,w,h);this._sceneTransform(ctx,w,h,s);
      ctx.drawImage(this.assets.scene,0,0,W,H);

      ctx.save();this._stationeryTransform(ctx,s);
      ctx.drawImage(this.assets.body,BOX.body.x,BOX.body.y,BOX.body.w,BOX.body.h);
      ctx.drawImage(this.assets.innerMouth,75,812,783,350);

      const flapBehind=s.flap>=.52;
      if(flapBehind)this._drawFlap(ctx,s.flapAngle);
      this._drawCard(ctx,s,this.time);
      ctx.drawImage(this.assets.pocket,BOX.pocket.x,BOX.pocket.y,BOX.pocket.w,BOX.pocket.h);
      if(!flapBehind)this._drawFlap(ctx,s.flapAngle);

      const sealPose=this._sealPose(this.time);
      if(sealPose.attached)this._drawSeal(ctx,this.time);
      ctx.restore();

      ctx.drawImage(this.assets.plants,0,0,W,H);
      if(!sealPose.attached)this._drawSeal(ctx,this.time);
    }

    seek(t){this.time=clamp(Number(t)||0,0,TIMELINE.duration);this.render(this.time);this._notifyProgress(this.time);return this.time;}
    play(){
      if(!this.assets.scene)throw new Error('Call preload() before play().');
      if(this.state==='playing')return this.playPromise||Promise.resolve();
      if(this.state==='complete')this.reset();
      this.state='playing';this.completeNotified=false;this.startTime=performance.now()-this.time*1000;this._emitState();
      this.playPromise=new Promise(resolve=>{this.resolvePlay=resolve;});
      if(this.reduceMotion){this.finish();return this.playPromise;}
      this.raf=requestAnimationFrame(this._tick.bind(this));return this.playPromise;
    }
    _tick(now){
      if(this.state!=='playing')return;
      this.time=Math.min(TIMELINE.duration,(now-this.startTime)/1000);this.render(this.time);this._notifyProgress(this.time);
      if(this.time>=TIMELINE.duration){this.finish();return;}this.raf=requestAnimationFrame(this._tick.bind(this));
    }
    finish(){
      cancelAnimationFrame(this.raf);this.raf=0;this.time=TIMELINE.duration;this.render(this.time);this.state='complete';this._emitState();
      if(!this.completeNotified){this.completeNotified=true;this.options.onComplete?.();}this.resolvePlay?.();this.resolvePlay=null;
    }
    skip(){this.finish();}
    reset(){cancelAnimationFrame(this.raf);this.raf=0;this.time=0;this.state='ready';this.completeNotified=false;this.render(0);this._emitState();return this;}
    destroy(){cancelAnimationFrame(this.raf);this.raf=0;window.removeEventListener('resize',this._resize);this.state='destroyed';this._emitState();}
  }

  DZEnvelopeEngine.TIMELINE=TIMELINE;
  DZEnvelopeEngine.create=(canvas,options)=>new DZEnvelopeEngine(canvas,options);
  window.DZEnvelopeEngine=DZEnvelopeEngine;
})();
