#!/usr/bin/env python3
"""Tidegate Instagram post video: 1080x1350 (4:5), the locked slide-1 layout (brand bar, browser window, WhatsApp pill)
with only the dashboard inside the window animated. Same layers and motion as render.py. Design layers are Figma exports (unchanged);
only motion is added. Usage: python3 render.py out.mp4 [--frames t1,t2,...]"""
import asyncio, json, sys, os, subprocess, threading, functools, http.server, socketserver
from playwright.async_api import async_playwright
os.chdir(os.path.dirname(os.path.abspath(__file__)))
W,H,FPS,DUR=1080,1350,30,16.5
PX,PY,PW,PH=60,367,960,640  # dashboard screen inside the simple light frame (owner ref, 2026-12-04): 1440x960 at 2/3
PAD=12
meta=json.load(open('layers.json')); A=json.load(open('anim/anim.json'))

def html():
  L=[]
  for n,v in meta.items():
    if n=='grades': continue
    x,y,w,h=v['box'];pos=f'left:{x}px;top:{y}px;width:{w}px;height:{h}px'
    g=f'<div class="g" style="{pos};-webkit-mask-image:url(crop/{n}-mask.png);mask-image:url(crop/{n}-mask.png)"></div>' if v['glass'] else ''
    L.append(f'<div class="L" id="L-{n}">{g}<img class="im" data-ox="{x}" data-oy="{y}" style="{pos}" src="crop/{n}.png"></div>')
  lights=''.join(f'<i class="lt" style="left:{x-r}px;top:{y-r}px;width:{2*r}px;height:{2*r}px"></i>' for x,y,r in A['lights'])
  water='<img id="wimg" src="anim/water/00.jpg">'
  cx,cy,cw,ch=A['container']; px,py,pw,ph=A['plate']
  return f"""<!doctype html><html><head><meta charset=utf-8><link rel="stylesheet" href="fonts.css"><style>
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{W}px;height:{H}px;overflow:hidden;background:#EEEEEE url(post-frame-simple.png) 0 0/{W}px {H}px no-repeat}}
#bezel{{position:absolute;left:{PX-PAD}px;top:{PY-PAD}px;width:{PW+2*PAD}px;height:{PH+2*PAD}px;border-radius:30px;background:linear-gradient(180deg,#FBFBFC,#F1F2F4);box-shadow:inset 0 0 0 1.5px rgba(255,255,255,.95),0 0 0 1px rgba(20,24,40,.07),0 30px 60px -30px rgba(20,24,40,.28),0 10px 24px -14px rgba(20,24,40,.12)}}
#port{{position:absolute;left:{PX}px;top:{PY}px;width:{PW}px;height:{PH}px;overflow:hidden;border-radius:18px;box-shadow:0 0 0 1px rgba(20,24,40,.08)}}
#cam{{position:absolute;left:0;top:0;width:1440px;height:960px;transform-origin:0 0}}
#shadow{{position:absolute;inset:0;border-radius:24px;box-shadow:0 0 0 1px rgba(10,13,36,.06),0 40px 80px -24px rgba(10,13,36,.28),0 12px 24px -12px rgba(10,13,36,.16)}}
#dash{{position:absolute;inset:0;overflow:hidden;background:#0A0D24}}
#dash img,.L,.g{{position:absolute;left:0;top:0;width:1440px;height:960px}}
.L>img,.L>.g{{width:auto;height:auto}}
.g{{backdrop-filter:blur(16px);-webkit-mask-size:100% 100%;mask-size:100% 100%}}
#plate{{left:{px}px!important;top:{py}px!important;width:{pw}px!important;height:{ph}px!important}}
#box{{left:{cx}px!important;top:{cy}px!important;width:{cw}px!important;height:{ch}px!important}}
#water{{position:absolute;left:0;top:{A['water_y']}px;width:1440px;height:{960-A['water_y']}px;-webkit-mask-image:linear-gradient(transparent,#000 32px)}}
#water img{{height:{960-A['water_y']}px!important}}
.lt{{position:absolute;border-radius:50%;background:radial-gradient(circle,rgba(255,250,235,.95) 0,rgba(255,214,160,.55) 18%,rgba(255,190,120,.12) 45%,transparent 70%);mix-blend-mode:screen}}
.num{{position:absolute;font-family:'Geist';font-weight:300;white-space:pre;font-feature-settings:"tnum" 0}}
#cur{{position:absolute;width:44px;height:44px;margin:-22px 0 0 -22px;border-radius:50%;border:3px solid rgba(255,255,255,.95);box-shadow:0 0 0 1px rgba(10,13,36,.25),0 6px 16px rgba(10,13,36,.35);opacity:0}}
#rip{{position:absolute;width:44px;height:44px;margin:-22px 0 0 -22px;border-radius:50%;border:2px solid #62E6FF;opacity:0}}
#veil{{position:absolute;inset:0;background:#FAFAFA}}
</style></head><body>
<div id="bezel"></div><div id="port"><div id="cam"><div id="dash">
 <img src="photo@2x.jpg"><img id="plate" src="anim/plate.png"><img id="box" src="anim/container.png">
 <div id="water">{water}</div>{lights}
 <img src="{meta['grades']['file']}">
 {''.join(L)}
 <span class="num" id="c-n334" style="left:44px;top:684px;font-size:48px;line-height:56px;letter-spacing:-1.44px;color:#fff"></span>
 <span class="num" id="c-n78" style="left:476px;top:668px;font-size:48px;line-height:56px;letter-spacing:-1.44px;color:#fff"></span>
 <span class="num" id="c-teu" style="left:748px;top:844px;font-size:32px;line-height:40px;letter-spacing:-.64px;color:#0A0D24"></span>
 <span class="num" id="c-turn" style="left:980px;top:844px;font-size:32px;line-height:40px;letter-spacing:-.64px;color:#fff"></span>
 <span class="num" id="c-co2" style="left:1220px;top:844px;font-size:32px;line-height:40px;letter-spacing:-.64px;color:#fff"></span>
 <div id="rip"></div><div id="cur"></div>
</div></div></div><div id="veil" style="display:none"></div>
<script>__JS__</script></body></html>"""

JS=r"""
const $=s=>document.querySelector(s), D=document;
const cl=x=>Math.max(0,Math.min(1,x)), sp=(t,a,b)=>cl((t-a)/(b-a));
const eio=x=>x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2, eo=x=>1-Math.pow(1-x,3), eo5=x=>1-Math.pow(1-x,5);
const back=x=>{const c=1.70158,c3=c+1;return 1+c3*Math.pow(x-1,3)+c*Math.pow(x-1,2)};
const lerp=(a,b,p)=>a+(b-a)*p;
// clone a layer into column/row copies for staggered reveals
function split(name,rects){const L=$('#L-'+name),img=L.querySelector('img');img.style.display='none';
 return rects.map(r=>{const c=img.cloneNode();c.style.display='';L.appendChild(c);return {el:c,r}})}
const O=e=>[+e.dataset.ox,+e.dataset.oy];
const poly=(e,x0,y0,x1,y1)=>{const [ox,oy]=O(e);return `polygon(${x0-ox}px ${y0-oy}px,${x1-ox}px ${y0-oy}px,${x1-ox}px ${y1-oy}px,${x0-ox}px ${y1-oy}px)`};
const bars=split('cranebars',[66,113,160,207,254,301,348,395].map(x=>[x-22,760,x+22,940]));
const rows=split('tiles',[0,1,2,3,4,5].map(i=>[480,752+i*24,700,776+i*24]));
const nk=split('nkpi',[[736,836,952,892],[952,836,1420,892]]);
const ribs=split('ribbons',[[790,688,1410,720],[790,720,1410,752],[790,752,1410,784]]);
const lights=[...D.querySelectorAll('.lt')].map((e,i)=>({e,p:1.1+((i*37)%19)/10,f:(i*2.399)%6.283}));
const wimg=$('#wimg');let wcur=0;const NW=__NW__;
const ORDER=['nav','topright','live','title','subtitle','pass','pinpill','pinmark','feed','crane','yard','berth','kpis'];
const KEEP_HIDDEN=['passfill','cranebars','bubble','n334','tiles','n78','ribbons','now','segs','nkpi'];
const cam=$('#cam'),veil=$('#veil'),cur=$('#cur'),rip=$('#rip');
// camera keys: [t, scale, cx, cy]
const PW=__PW__,PH=__PH__,S0=PW/1440;
const K=[[0,1,720,480],[2.7,1,720,480],[3.9,1.8,400,694],[5.3,1.8,400,694],[6.3,1.8,860,694],[7.7,1.8,860,694],[8.5,2.2,990,400],[10.0,2.2,990,400],[11.0,1.8,1040,694],[12.6,1.8,1040,694],[14.0,1,720,480],[16.5,1,720,480]];
function camAt(t){let i=0;while(i<K.length-2&&t>K[i+1][0])i++;const a=K[i],b=K[i+1];const p=(i==K.length-2)?eio(sp(t,a[0],b[0])):eio(sp(t,a[0],b[0]));
 // zoom in log space for smoothness
 const z=Math.exp(lerp(Math.log(a[1]),Math.log(b[1]),p)),s=S0*z,hw=720/z,hh=480/z;
 const cx=Math.min(1440-hw,Math.max(hw,lerp(a[2],b[2],p))),cy=Math.min(960-hh,Math.max(hh,lerp(a[3],b[3],p)));return [s,cx,cy]}
function count(id,t,a,b,to,fmt){const e=$('#c-'+id),p=eo(sp(t,a,b));e.textContent=fmt(to*p);return p}
const nf=(v,d)=>v.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});
window.__frame=function(t){
 const [s,cx,cy]=camAt(t);cam.style.transform=`translate(${PW/2-cx*s}px,${PH/2-cy*s}px) scale(${s})`;
 veil.style.opacity=1-eo(sp(t,0,0.7));
 // entries
 ORDER.forEach((n,i)=>{const a=0.35+i*0.14,p=eo5(sp(t,a,a+0.8)),L=$('#L-'+n);
  L.style.transform=n=='title'?`translateY(${(1-p)*40}px)`:`translateY(${(1-p)*28}px) scale(${0.985+0.015*p})`;L.style.transformOrigin='720px 480px';
  L.querySelectorAll('img,.g').forEach(e=>e.style.opacity=p);
  if(n=='title'){L.querySelector('img').style.clipPath=`inset(0 0 ${(1-p)*100}% 0)`}});
 // pass fills wipe
 {const p=eio(sp(t,3.7,4.7)),e=$('#L-passfill img');e.style.clipPath=poly(e,0,0,lerp(39,256,p),960)}
 // crane bars grow
 bars.forEach((b,i)=>{const a=3.9+i*0.1,p=eo(sp(t,a,a+0.7)),[x0,y0,x1,y1]=b.r;const top=lerp(903.5,y0,p);b.el.style.clipPath=poly(b.el,x0,top,x1,y1)});
 {const p=back(cl(sp(t,4.75,5.15)));const e=$('#L-bubble img');e.style.opacity=cl(sp(t,4.75,4.9));e.style.transformOrigin=`${350-O(e)[0]}px ${789-O(e)[1]}px`;e.style.transform=`scale(${Math.max(0,p)})`}
 // numbers: html count then crossfade to the design PNG
 function num(id,layer,a,b,to,fmt){const p=count(id,t,a,b,to,fmt),f=cl(sp(t,b,b+0.25));$('#c-'+id).style.opacity=(t<a?0:1)*(1-f);return f}
 {const f=num('n334','n334',3.9,5.0,33.4,v=>nf(v,1));$('#L-n334 img').style.opacity=f}
 {const f=num('n78','n78',6.2,7.2,78,v=>Math.round(v)+'%');$('#L-n78 img').style.opacity=f}
 {const a=11.0,b=12.1;const f1=num('teu','',6.6,7.7,14862,v=>nf(Math.round(v),0)),f2=num('turn','',a,b,27,v=>Math.round(v)+' min'),f3=num('co2','',a+.15,b+.15,1.9,v=>nf(v,1)+' kg');
  nk[0].el.style.clipPath=poly(nk[0].el,...nk[0].r);nk[0].el.style.opacity=f1;nk[1].el.style.clipPath=poly(nk[1].el,...nk[1].r);nk[1].el.style.opacity=Math.min(f2,f3)}
 // yard tiles rows
 rows.forEach((r,i)=>{const a=6.1+i*0.09,p=eio(sp(t,a,a+0.55)),[x0,y0,x1,y1]=r.r;r.el.style.clipPath=poly(r.el,x0,y0,lerp(x0,x1,p),y1)});
 // berth ribbons + now line
 ribs.forEach((r,i)=>{const a=6.5+i*0.14,p=eio(sp(t,a,a+0.9)),[x0,y0,x1,y1]=r.r;r.el.style.clipPath=poly(r.el,x0,y0,lerp(x0,x1,p),y1)});
 {const p=eo5(sp(t,7.2,8.0)),e=$('#L-now img');e.style.opacity=p;e.style.transform=`translateX(${(1-p)*-60}px)`}
 // segments
 {const p=eio(sp(t,11.1,11.9)),e=$('#L-segs img');e.style.clipPath=poly(e,0,0,lerp(980,1104,p),960)}
 // cursor to STS-09 pin + click
 {const ap=sp(t,8.4,9.0),q=eio(ap),x=lerp(1110,1012,q),y=lerp(560,388,q);cur.style.left=x+'px';cur.style.top=y+'px';
  const click=sp(t,9.05,9.2),rel=sp(t,9.2,9.4);cur.style.opacity=cl(sp(t,8.4,8.6))*(1-cl(sp(t,9.8,10.1)));cur.style.transform=`scale(${1-0.18*click+0.18*rel})`;
  const r=eo(sp(t,9.1,9.9));rip.style.left=x+'px';rip.style.top=y+'px';rip.style.opacity=(t>9.1?1:0)*(1-r);rip.style.transform=`scale(${1+r*2.2})`;
  const pulse=Math.sin(Math.PI*cl(sp(t,9.1,9.7)));const pp=$('#L-pinpill');pp.style.transformOrigin='907px 316px';pp.style.transform=`scale(${1+0.05*pulse})`;
  const pm=$('#L-pinmark');pm.style.transformOrigin='1012px 388px';pm.style.transform=`scale(${1+0.25*pulse})`}
 // photo life: container hoist, water, lights
 {const dy=(t>=6.5&&t<=12.5)?16*(1-Math.cos(2*Math.PI*(t-6.5)/6))/2:(t>=13&&t<=16.5)?10*(1-Math.cos(2*Math.PI*(t-13)/3.5))/2:0;$('#box').style.transform=`translateY(${dy}px)`;
  const pl=$('#plate');pl.style.opacity=dy>0.01?1:0}
 {const k=Math.floor(t*30+1e-6)%NW;if(k!==wcur){wcur=k;wimg.src=`anim/water/${String(k).padStart(2,'0')}.jpg`;window.__wait=wimg.decode().catch(()=>0)}}
 const endf=1-cl(sp(t,15.8,16.45));$('#water').style.opacity=endf;
 lights.forEach(l=>{l.e.style.opacity=endf*Math.pow(0.5+0.5*Math.sin(2*Math.PI*t/l.p+l.f),2)});
};
window.__frame(0);
"""

RAF='Promise.resolve(window.__wait).then(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))'
class Q(http.server.SimpleHTTPRequestHandler):
  def log_message(self,*a): pass
async def main():
  out=sys.argv[1]; frames=None
  if '--frames' in sys.argv: frames=[float(x) for x in sys.argv[sys.argv.index('--frames')+1].split(',')]
  os.makedirs('.stage',exist_ok=True)
  for f in ('fonts.css',):
    css=open('../../../assets/fonts.css').read().replace('../node_modules/','/nm/'); open(f,'w').write(css)
  if not os.path.exists('nm'): os.symlink(os.path.abspath('../../../node_modules'),'nm')
  open('stage-post.html','w').write(html().replace('__JS__',JS.replace('__NW__',str(A['water_frames'])).replace('__PW__',str(PW)).replace('__PH__',str(PH))))
  srv=socketserver.TCPServer(('127.0.0.1',0),functools.partial(Q,directory='.'));port=srv.server_address[1]
  threading.Thread(target=srv.serve_forever,daemon=True).start()
  async with async_playwright() as p:
    b=await p.chromium.launch();pg=await b.new_page(viewport={'width':W,'height':H})
    await pg.goto(f'http://127.0.0.1:{port}/stage-post.html');await pg.wait_for_load_state('networkidle');await pg.evaluate('document.fonts.ready');await pg.wait_for_timeout(500)
    if frames:
      for t in frames:
        await pg.evaluate(f'__frame({t})');await pg.evaluate(RAF);await pg.screenshot(path=f'{out}_{t:05.2f}.png')
    else:
      ff=subprocess.Popen(['ffmpeg','-y','-v','error','-f','image2pipe','-framerate',str(FPS),'-i','-','-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',out],stdin=subprocess.PIPE)
      n=int(DUR*FPS)
      for i in range(n):
        await pg.evaluate(f'__frame({i/FPS})');await pg.evaluate(RAF);ff.stdin.write(await pg.screenshot(type='jpeg',quality=95))
        if i%60==0: print('frame',i,'/',n,flush=True)
      ff.stdin.close();ff.wait()
    await b.close()
asyncio.run(main())
