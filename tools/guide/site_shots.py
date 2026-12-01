#!/usr/bin/env python3
"""Regenerate the 3.0 pictures on the website's front page (web/img/*30-detail.png) by driving the real app.

    python build.py && python tools/guide/site_shots.py

Uses the thesis example project. Each picture is 1100 × 688, the size of the other detail pictures in web/img.
(The 2.x detail pictures there were made by hand and are kept as they are.)
"""
import asyncio, pathlib, sys
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
APP = (ROOT / 'dist' / 'anabasis.html').as_uri()
OUT = ROOT / 'web' / 'img'
PREFS = "localStorage.setItem('commonplace.prefs',JSON.stringify({startHome:false,toured:true,seenVersion:'99.0.0'}))"


async def main():
    if not (ROOT / 'dist' / 'anabasis.html').exists(): sys.exit('Build first: python build.py')
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1100, 'height': 688})
        await ctx.add_init_script(PREFS)
        await ctx.add_init_script("delete window.showSaveFilePicker; delete window.showOpenFilePicker;")
        pg = await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(APP); await pg.wait_for_timeout(1500)
        await pg.evaluate("() => { dirtyFile = false; return openStarter('thesis'); }"); await pg.wait_for_timeout(1500)
        await pg.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); const d = P.docs.find(x => /army|supply|march/i.test(x.title)) || P.docs[0]; openDoc(d.id); switchTab('docs'); }")
        await pg.wait_for_timeout(600)
        tidy = "() => { $('#toast')?.classList.remove('show'); dirtyFile = false; lastFileSave = new Date(); updateSaveState(); }"

        # the manuscript map
        await pg.evaluate("openPlanView('map')"); await pg.wait_for_timeout(800)
        await pg.evaluate(tidy); await pg.wait_for_timeout(200)
        await pg.screenshot(path=str(OUT / 'map30-detail.png'))
        await pg.evaluate("() => closePlan()"); await pg.wait_for_timeout(400)

        # backups, under Project checkpoints
        await pg.evaluate("(async () => { if (!(await bkList()).length) await bkTake('auto'); openCheckpoints(); })()"); await pg.wait_for_timeout(900)
        await pg.evaluate(tidy); await pg.wait_for_timeout(200)
        await pg.screenshot(path=str(OUT / 'backups30-detail.png'))
        await pg.evaluate("() => $('#cpDlg').close()"); await pg.wait_for_timeout(300)

        # the lock: a password, a recovery key, and a passkey where the address allows one
        await pg.evaluate("(async () => { LOCK = await newLock('saddle grain winter coast'); document.body.classList.add('locked'); await addRecoveryKey(); openLockSettings(); })()")
        await pg.wait_for_timeout(900)
        await pg.evaluate(tidy); await pg.wait_for_timeout(200)
        await pg.screenshot(path=str(OUT / 'lock30-detail.png'))

        await b.close()
        if errs: sys.exit('page errors: ' + '; '.join(errs))
    try:
        from PIL import Image
        for n in ('map30', 'backups30', 'lock30'):
            f = OUT / f'{n}-detail.png'
            Image.open(f).convert('RGB').quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(f, optimize=True)
    except ImportError: pass
    print('wrote map30, backups30 and lock30 detail pictures to', OUT.relative_to(ROOT))


if __name__ == '__main__':
    asyncio.run(main())
