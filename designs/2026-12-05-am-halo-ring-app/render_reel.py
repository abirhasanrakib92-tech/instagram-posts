#!/usr/bin/env python3
"""Render the Halo motion reel (1080x1920, 60 fps, no mockup) from reel.src.html.

Usage: python3 render_reel.py <out.mp4> [--stills t1,t2,...] [--dur 15.5]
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


async def shoot(times, out_dir, url):
    async with async_playwright() as p:
        b = await p.chromium.launch()
        async def worker(chunk):
            pg = await b.new_page(viewport={'width': W, 'height': H})
            await pg.goto(url)
            await pg.evaluate('document.fonts.ready')
            await pg.wait_for_timeout(300)
            for i, t in chunk:
                await pg.evaluate(f'render({t})')
                await pg.screenshot(path=str(out_dir / f'{i:05d}.jpg'), type='jpeg', quality=95)
        items = list(enumerate(times))
        await asyncio.gather(*(worker(items[k::WORKERS]) for k in range(WORKERS)))
        await b.close()


def main():
    out = pathlib.Path(sys.argv[1])
    args = sys.argv[2:]
    dur = float(args[args.index('--dur') + 1]) if '--dur' in args else 15.5
    url = build().as_uri()
    if '--stills' in args:
        ts = [float(x) for x in args[args.index('--stills') + 1].split(',')]
        out.mkdir(parents=True, exist_ok=True)
        asyncio.run(shoot(ts, out, url))
        return
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        asyncio.run(shoot([i / FPS for i in range(int(dur * FPS))], tmp, url))
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', str(FPS), '-i', str(tmp / '%05d.jpg'),
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p',
                        '-movflags', '+faststart', str(out)], check=True)


if __name__ == '__main__':
    main()
