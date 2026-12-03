#!/usr/bin/env python3
"""Render the Halo motion reel (1080x1920, 60 fps, no mockup) from reel.src.html.

Usage: python3 render_reel.py <out.mp4> [--stills t1,t2,...] [--dur 15.5] [--phone]
--phone: 1080x1350 post video; the screen animates (fixed camera) inside the hand-phone mockup of slide 1.
Every frame is drawn from t by window.render(t), so renders are repeatable.
"""
import asyncio, pathlib, re, subprocess, sys, tempfile
from playwright.async_api import async_playwright

D = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(D.parents[1] / 'tools'))
import render as R  # expand_icons

FPS, W, H, WORKERS = 60, 1080, 1920, 4


def build():
    scr = (D / 'screen.html').read_text()
    css = re.search(r'<style>(.*?)</style>', scr, re.S).group(1)
    svg = re.search(r'<svg width="329".*?</svg>', scr, re.S).group(0)
    html = (D / 'reel.src.html').read_text().replace('/*SCREEN_CSS*/', css).replace('CHART_SVG', svg)
    out = D / 'reel.html'
    out.write_text(R.expand_icons(html))
    return out


async def shoot(times, out_dir, url, vp=(W, H), dsf=1):
    async with async_playwright() as p:
        b = await p.chromium.launch()
        async def worker(chunk):
            pg = await b.new_page(viewport={'width': vp[0], 'height': vp[1]}, device_scale_factor=dsf)
            await pg.goto(url)
            await pg.evaluate('document.fonts.ready')
            await pg.wait_for_timeout(300)
            for i, t in chunk:
                await pg.evaluate(f'render({t})')
                # let the compositor settle; without this, glass (backdrop-filter) layers sometimes drop out of a frame
                await pg.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
                await pg.screenshot(path=str(out_dir / f'{i:05d}.jpg'), type='jpeg', quality=95)
        items = list(enumerate(times))
        await asyncio.gather(*(worker(items[k::WORKERS]) for k in range(WORKERS)))
        await b.close()


def phone_composite(src, dst):
    """Put each screen frame into the phone of the existing slide 1, using the same geometry as
    render.compose_app + carousel.make_room('shift'); the screen box is grown 2px so no old edge shows."""
    from PIL import Image, ImageDraw
    import numpy as np
    root = D.parents[1]
    slide = Image.open(root / 'posts/2026-12/2026-12-05-am-halo-ring-app-1.jpg').convert('RGB')
    s, cx0, dy = 1080 / 957, 255, 130
    x0, y0, sw, sh, r = (538 - cx0) * s - 2, 43 * s + dy - 2, 392 * s + 4, 853 * s + 4, 60 * s + 2
    X, Y, SW, SH = round(x0), round(y0), round(sw), round(sh)
    k = 4
    m = Image.new('L', (SW * k, SH * k), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, SW * k - 1, SH * k - 1], r * k, fill=255)
    m = m.resize((SW, SH), Image.LANCZOS)
    # dynamic island from the hand photo (same rule as compose_app)
    ref = Image.open(root / 'assets/mockups/hand-phone.png').convert('RGB')
    base = np.array(ref.crop((cx0, 0, cx0 + 957, 1196)).resize((1080, 1350), Image.LANCZOS)).astype(float)
    ix0, ix1, iy0, iy1 = round((664 - cx0) * s), round((804 - cx0) * s), round(46 * s), round(96 * s)
    reg = base[iy0:iy1, ix0:ix1]
    al = np.clip((120 - reg.mean(2)) / 90, 0, 1)[..., None]
    for f in sorted(src.glob('*.jpg')):
        o = slide.copy()
        o.paste(Image.open(f).convert('RGB').resize((SW, SH), Image.LANCZOS), (X, Y), m)
        a = np.array(o).astype(float)
        a[iy0 + dy:iy1 + dy, ix0:ix1] = reg * al + a[iy0 + dy:iy1 + dy, ix0:ix1] * (1 - al)
        Image.fromarray(a.round().astype(np.uint8)).save(dst / f.name, quality=95)


def main():
    out = pathlib.Path(sys.argv[1])
    args = sys.argv[2:]
    dur = float(args[args.index('--dur') + 1]) if '--dur' in args else 15.5
    url = build().as_uri()
    phone = '--phone' in args
    if phone:
        url += '?phone=1'
    kw = dict(vp=(393, 852), dsf=2.5) if phone else {}
    if '--stills' in args:
        ts = [float(x) for x in args[args.index('--stills') + 1].split(',')]
        out.mkdir(parents=True, exist_ok=True)
        if phone:
            raw = out / 'raw'; raw.mkdir(exist_ok=True)
            asyncio.run(shoot(ts, raw, url, **kw)); phone_composite(raw, out)
        else:
            asyncio.run(shoot(ts, out, url))
        return
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        frames = [i / FPS for i in range(int(dur * FPS))]
        if phone:
            (tmp / 'raw').mkdir(); (tmp / 'out').mkdir()
            asyncio.run(shoot(frames, tmp / 'raw', url, **kw)); phone_composite(tmp / 'raw', tmp / 'out'); tmp = tmp / 'out'
        else:
            asyncio.run(shoot(frames, tmp, url))
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', str(FPS), '-i', str(tmp / '%05d.jpg'),
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p',
                        '-movflags', '+faststart', str(out)], check=True)


if __name__ == '__main__':
    main()
