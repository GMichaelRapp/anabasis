"""Stress: storage pressure. The browser's space for Anabasis fills up, then is cleared. Passes when a warning comes
before it matters (at four-fifths full), a calm message says so when the working copy can no longer be kept, not a
sentence typed is lost (the project file saved afterward holds everything), and clearing the browser's storage
while Anabasis is open loses nothing either: the file is intact, and the working copy is written again.

The browser's space is played by the test: its estimate is made to read nearly full, then every write to its
database is refused as a real full disk refuses it (QuotaExceededError), then the database is deleted outright."""
import asyncio
from playwright.async_api import async_playwright
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from common import args, Server, Report, launch, new_page, run

A = args()


async def main():
    rep = Report('storage', A.browser); srv = Server(A.port); errs = []
    async with async_playwright() as pw:
        b = await launch(pw, A.browser)
        ctx, pg = await new_page(b, srv.url, errs)
        typed = []
        async def type_line(mk):
            await pg.evaluate("""(() => { const ps = editor.querySelectorAll('p'); const p = ps[ps.length - 1]; const rg = document.createRange(); rg.selectNodeContents(p); rg.collapse(false); editor.focus(); getSelection().removeAllRanges(); getSelection().addRange(rg); })()""")
            await pg.keyboard.type(f' {mk} marched on.', delay=5); typed.append(mk)
            await pg.wait_for_timeout(1200)  # the working copy is written after a pause
        toast = "() => (document.querySelector('#toast.show') || {}).textContent || ''"
        # 1. nearly full: four-fifths used
        has = await pg.evaluate("""() => { if (!navigator.storage) return false;
          const est = async () => ({ usage: 860e6, quota: 1000e6 });
          try { Object.defineProperty(Object.getPrototypeOf(navigator.storage), 'estimate', { value: est, configurable: true, writable: true }); } catch (e) { navigator.storage.estimate = est; }
          storageAt = 0; storageWarned = false; return true; }""")
        await type_line('s1')
        t = await pg.evaluate(toast); warned = await pg.evaluate("storageWarned")
        if has: rep.check('a warning comes when the space is four-fifths used', warned and 'nearly full' in t, {'warned': warned, 'toast': t, 'status': await pg.evaluate("storageStatus()")})
        else: rep.metric('four-fifths warning', 'not checked: this browser gives pages no storage estimate')
        await pg.wait_for_timeout(3500)
        # 2. full: every write to the database refused, as a full disk refuses it
        await pg.evaluate("""() => { window.__idbSet = idb.set; idb.set = async () => { throw new DOMException('The quota has been exceeded.', 'QuotaExceededError'); };
          window.__lsSet = Storage.prototype.setItem; Storage.prototype.setItem = function () { throw new DOMException('The quota has been exceeded.', 'QuotaExceededError'); }; }""")
        for i in range(2, 6): await type_line(f's{i}')
        t = await pg.evaluate(toast); st = await pg.evaluate("$('#saveState') ? $('#saveState').textContent : ''")
        rep.check('a calm message says the work isn’t being kept as you type, with Save', 'no room left' in t and 'Save' in t, t)
        rep.check('…and the save state no longer says “kept in browser”', 'kept in browser' not in st, st)
        rep.check('the page keeps working, with no errors', not errs, errs[:3])
        # Save still works, and holds every word typed
        r = await pg.evaluate("""(async () => { const pk = await packageOpen(new Uint8Array(await projectPackage())); return JSON.parse(pk.text).docs.map(d => d.html).join(' '); })()""")
        lost = [m for m in typed if m not in r]
        rep.check('the project file saved now holds every word typed, full or not', not lost, lost)
        # 3. space again
        await pg.evaluate("() => { idb.set = window.__idbSet; Storage.prototype.setItem = window.__lsSet; if (navigator.storage) Object.defineProperty(Object.getPrototypeOf(navigator.storage), 'estimate', { value: async () => ({ usage: 10e6, quota: 1000e6 }), configurable: true, writable: true }); }")
        await type_line('s6')
        try: await pg.wait_for_function("() => autosaveOk", timeout=15000, polling=200)  # the next write, however slow the browser
        except Exception: pass
        ok = await pg.evaluate("autosaveOk")
        rep.check('with room again, the working copy is kept again', ok, ok)
        # 4. cleared: the browser's storage for the site deleted while Anabasis is open
        await pg.evaluate("""(async () => { await new Promise(r => { const q = indexedDB.deleteDatabase('commonplace'); q.onsuccess = q.onerror = q.onblocked = () => r(); setTimeout(r, 3000); }); try { localStorage.clear(); } catch (e) {} })()""")
        await type_line('s7')
        await pg.wait_for_timeout(1500)
        rec = await pg.evaluate("(async () => { const v = await idb.get(STORE_KEY).catch(() => null); return v ? v.length : 0; })()")
        rep.check('cleared while open: the working copy is written again at the next pause', rec > 0, rec)
        r = await pg.evaluate("""(async () => { const pk = await packageOpen(new Uint8Array(await projectPackage())); return JSON.parse(pk.text).docs.map(d => d.html).join(' '); })()""")
        lost = [m for m in typed if m not in r]
        rep.check('…and the project file still holds everything', not lost, lost)
        # a new tab after the clear (this one closed, as one tab at a time is how Anabasis is used) finds the working copy written since
        pg2 = await ctx.new_page(); await pg.close()  # opened first: Firefox needs a window to open a tab from
        pg2.on('pageerror', lambda e: errs.append(str(e)[:200]))
        await pg2.goto(srv.url); await pg2.wait_for_function('() => typeof appReady !== "undefined" && appReady', timeout=90000)
        h = await pg2.evaluate("P.docs.map(d => d.html).join(' ')")
        rep.check('a new tab opens the working copy written after the clear', 's7' in h, h[-200:])
        rep.check('no page errors', not errs, errs[:3])
        await b.close()
    srv.close()
    return rep.save()

run(main)
