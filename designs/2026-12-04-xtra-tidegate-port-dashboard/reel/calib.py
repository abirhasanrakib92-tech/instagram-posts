import asyncio, json, sys, numpy as np
from PIL import Image
from playwright.async_api import async_playwright
meta=json.load(open('layers.json'))
def page(blur):
  h=['<!doctype html><html><head><style>*{margin:0;padding:0}body{width:1440px;height:960px;position:relative;overflow:hidden}img,.g{position:absolute;left:0;top:0;width:1440px;height:960px}.g{backdrop-filter:blur(%spx);-webkit-mask-size:100%% 100%%;mask-size:100%% 100%%}</style></head><body style="background:#0A0D24"><img src="photo@2x.jpg">'%blur]
  for n,v in meta.items():
    if v['glass']: h.append(f'<div class="g" style="-webkit-mask-image:url(masks/{n}.png);mask-image:url(masks/{n}.png)"></div>')
    h.append(f'<img src="{v["file"]}">')
  return ''.join(h)+'</body></html>'
import threading, functools, http.server, socketserver
H=functools.partial(http.server.SimpleHTTPRequestHandler,directory='.')
class Q(http.server.SimpleHTTPRequestHandler):
  def log_message(self,*a): pass
srv=socketserver.TCPServer(('127.0.0.1',0),functools.partial(Q,directory='.'));PORT=srv.server_address[1]
threading.Thread(target=srv.serve_forever,daemon=True).start()
async def main():
  ref=np.array(Image.open('design@2x.png').convert('RGB')).astype(np.float32)
  async with async_playwright() as p:
    b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1440,'height':960},device_scale_factor=2)
    for blur in map(float,sys.argv[1:]):
      open('calib.html','w').write(page(blur)); await pg.goto(f'http://127.0.0.1:{PORT}/calib.html'); await pg.wait_for_timeout(300)
      await pg.screenshot(path=f'calib_{blur}.png'); im=np.array(Image.open(f'calib_{blur}.png').convert('RGB')).astype(np.float32)
      d=np.abs(im-ref).mean(axis=2); print(blur, d.mean().round(3), np.percentile(d,99).round(2))
    await b.close()
asyncio.run(main())
