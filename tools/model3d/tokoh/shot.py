import asyncio, sys, subprocess, os, time, urllib.parse
from playwright.async_api import async_playwright
# pemakaian: python3 shot.py out.png "f=out/a.glb&v=0,90&..." [w h]
async def main(out, q, w=1400, h=800):
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        pg = await b.new_page(viewport={'width': w, 'height': h}); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: m.type == 'error' and errs.append(m.text))
        await pg.goto('http://localhost:8099/index.html?' + q)
        await pg.wait_for_function('window.READY===true', timeout=120000)
        await pg.screenshot(path=out)
        if errs: print('ERR', errs[:3])
        await b.close()
a = sys.argv
asyncio.run(main(a[1], a[2], *(int(x) for x in a[3:5])))
