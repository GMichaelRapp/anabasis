"""Arranging Project home: a bar says you're arranging, with Done arranging always there (even after moving, hiding
or widening cards), Escape finishes too, and leaving Project home ends it."""
import asyncio
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from playwright.async_api import async_playwright


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for w, h in ((1440, 900), (390, 800)):
            ctx = await b.new_context(viewport={'width': w, 'height': h})
            await ctx.add_init_script("localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: true, toured: true, seenVersion: '9.9.9' }))")
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            await pg.goto(URL); await pg.wait_for_timeout(1500)
            if not await pg.evaluate("homeOn"): await pg.evaluate("() => openHome()"); await pg.wait_for_timeout(400)
            st = lambda: pg.evaluate("() => ({ edit: document.body.classList.contains('hm-edit'), bar: !!$('.hm-editbar'), btn: ($('#hmCustomize') || {}).textContent, pressed: ($('#hmCustomize') || { getAttribute: () => null }).getAttribute('aria-pressed'), reset: !!$('#hmLayoutReset'), vis: (() => { const r = $('#hmCustomize').getBoundingClientRect(); return r.width > 0 && r.top >= 0 && r.bottom <= innerHeight; })() })")
            r = await st()
            check(f'{w}px: Arrange this page, no bar', r['btn'] == 'Arrange this page' and not r['edit'] and not r['bar'], r)
            await pg.click('#hmCustomize'); await pg.wait_for_timeout(400)
            r = await st()
            check(f'{w}px: arranging shows a bar with Done arranging and the reset', r['edit'] and r['bar'] and r['btn'] == 'Done arranging' and r['pressed'] == 'true' and r['reset'] and r['vis'], r)
            await pg.click('.hm-grid > [data-card] [data-hme=up] >> nth=1'); await pg.wait_for_timeout(400)
            await pg.click('.hm-grid > [data-card] [data-hme=hide] >> nth=2'); await pg.wait_for_timeout(400)
            r = await st()
            check(f'{w}px: after moving and hiding cards, Done arranging is still there', r['edit'] and r['btn'] == 'Done arranging' and r['bar'], r)
            await pg.evaluate("() => document.querySelector('#hmArea').scrollTop = 99999"); await pg.evaluate("() => scrollTo(0, 99999)"); await pg.wait_for_timeout(200)
            check(f'{w}px: …and stays in view as you scroll', (await st())['vis'])
            await pg.click('#hmCustomize'); await pg.wait_for_timeout(400)
            r = await st()
            check(f'{w}px: Done arranging finishes', not r['edit'] and not r['bar'] and r['btn'] == 'Arrange this page', r)
            await pg.click('#hmCustomize'); await pg.wait_for_timeout(300); await pg.keyboard.press('Escape'); await pg.wait_for_timeout(400)
            r = await st()
            check(f'{w}px: Escape finishes too', not r['edit'] and r['btn'] == 'Arrange this page', r)
            await pg.click('#hmCustomize'); await pg.wait_for_timeout(300); await pg.evaluate("() => closeHome()"); await pg.wait_for_timeout(200)
            check(f'{w}px: leaving Project home ends arranging', not await pg.evaluate("document.body.classList.contains('hm-edit')"))
            await ctx.close()
        await b.close()
    check('no page errors', not errs, errs[:3])
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
