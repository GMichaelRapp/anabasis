"""3.0 the one-click install notice: offered only where the browser installs in one click, not on a first visit or a
first day, not over a dialog, never once installed; Install asks the browser, Not now waits two weeks, Don't ask again
holds; and Settings still installs."""
import asyncio, json
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from playwright.async_api import async_playwright

FAKE = """() => { window.__prompted = 0; const e = new Event('beforeinstallprompt', { cancelable: true });
  e.prompt = () => { window.__prompted++; }; e.userChoice = Promise.resolve({ outcome: window.__outcome || 'accepted' }); dispatchEvent(e); }"""


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        async def page(prefs):
            ctx = await b.new_context(viewport={'width': 1280, 'height': 860})
            await ctx.add_init_script("localStorage.setItem('commonplace.prefs', JSON.stringify(%s))" % json.dumps(dict({'startHome': False, 'toured': True, 'seenVersion': '9.9.9'}, **prefs)))
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            await pg.goto(URL); await pg.wait_for_timeout(1200); return pg
        shown = lambda pg: pg.evaluate("!$('#instBar').classList.contains('hidden')")

        pg = await page({'useDays': 0})
        await pg.evaluate(FAKE); await pg.wait_for_timeout(1800)
        check('not on the first day you use it', not await shown(pg))
        pg = await page({'useDays': 3})
        await pg.wait_for_timeout(1800)
        check('not where the browser can’t install in one click', not await shown(pg))
        await pg.evaluate("() => $('#helpDlg').showModal()"); await pg.evaluate(FAKE); await pg.wait_for_timeout(1800)
        check('not over an open dialog', not await shown(pg))
        await pg.evaluate("() => $('#helpDlg').close()"); await pg.wait_for_timeout(4500)
        check('…but once it closes, the notice appears', await shown(pg))
        t = await pg.inner_text('#instBar')
        check('it says what installing gives you', 'own window' in t and 'without the internet' in t and 'clear your work' in t, t)
        await pg.click('#instBar [data-ib=go]'); await pg.wait_for_timeout(200)
        check('Install asks the browser, and the notice goes', await pg.evaluate("window.__prompted") == 1 and not await shown(pg))

        pg = await page({'useDays': 3})
        await pg.evaluate(FAKE); await pg.wait_for_timeout(1800)
        await pg.click('#instBar [data-ib=later]')
        r = await pg.evaluate("() => PREFS.instLater - Date.now()")
        check('Not now waits two weeks', 13.9 * 864e5 < r < 14.1 * 864e5, r)
        await pg.evaluate(FAKE); await pg.wait_for_timeout(1800)
        check('…and doesn’t ask before then', not await shown(pg))

        pg = await page({'useDays': 3, 'instLater': 1})
        await pg.evaluate("() => { window.__outcome = 'dismissed'; }"); await pg.evaluate(FAKE); await pg.wait_for_timeout(1800)
        check('after two weeks it asks again', await shown(pg))
        await pg.click('#instBar [data-ib=go]'); await pg.wait_for_timeout(200)
        check('if you cancel the browser’s own prompt, it waits two weeks too', await pg.evaluate("() => PREFS.instLater > Date.now()"))

        pg = await page({'useDays': 3})
        await pg.evaluate(FAKE); await pg.wait_for_timeout(1800)
        await pg.click('#instBar [data-ib=never]'); await pg.wait_for_timeout(100)
        check('Don’t ask again is kept', await pg.evaluate("JSON.parse(localStorage.getItem('commonplace.prefs')).instNever === true"))
        await pg.evaluate(FAKE); await pg.wait_for_timeout(1800)
        check('…and holds', not await shown(pg))
        await pg.evaluate("() => openSettings()"); await pg.wait_for_timeout(200)
        check('Settings still offers Install', await pg.evaluate("!!$('#stInstallGo')"))

        pg = await page({'useDays': 3, 'useCount': False})
        await pg.evaluate(FAKE); await pg.wait_for_timeout(1800)
        check('with usage counting off, a later visit is enough', await shown(pg))
        await b.close()
    check('no page errors', not errs, errs[:3])
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
