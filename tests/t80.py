"""3.0 updates you control, through the hosted copy's service worker on a real local web address: each folder keeps its
own caches (the current app and an earlier version side by side), Stay on this version keeps the version you have
when a new one is published, Update now brings the new one, the app opens from its own copy on a slow connection and
says when a new release is ready (3.0.1), an earlier version warns before opening newer work, and the website lists
earlier versions safely."""
import asyncio, functools, http.server, json, shutil, subprocess, sys, tempfile, threading
from pathlib import Path
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import ROOT
from playwright.async_api import async_playwright

PORT = 8796
REAL = __import__('re').search(r"const APP_VERSION = '([^']+)'", (ROOT / 'src/app.js').read_text()).group(1)


def site(root, folder, version, mark):
    """the hosted app built into root/folder as build_site.py does, with a marker to tell builds apart"""
    out = root / ('_new_' + folder.replace('/', '_'))  # built aside, then swapped in whole, as a deploy does
    shutil.rmtree(out, ignore_errors=True)
    # a new release at /app/ is built as that version too (build.py --version), as a real one is, so the worker and the
    # page agree on what version they are; the rest use the app as built
    app = ROOT / 'dist' / 'anabasis.html'
    if folder == 'app' and version != REAL:
        app = root / f'_app_{version}.html'
        if not app.exists(): subprocess.run([sys.executable, str(ROOT / 'build.py'), '--version', version, '--out', str(app)], check=True, capture_output=True)
    r = subprocess.run([sys.executable, '-c', f'import sys, pathlib; sys.path.insert(0, {str(ROOT / "tools/site")!r}); import build_site; build_site.main(pathlib.Path({str(out)!r}), app=pathlib.Path({str(app)!r}), version={version!r})'], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    for n in ('index.html', 'anabasis.html'):
        f = out / n; h = f.read_text(encoding='utf-8'); f.write_text(h.replace('<meta charset="utf-8">', f'<meta charset="utf-8">\n<meta name="t-build" content="{mark}">', 1), encoding='utf-8')
    dest = root / folder; shutil.rmtree(dest, ignore_errors=True); dest.parent.mkdir(parents=True, exist_ok=True); out.rename(dest)


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    root = Path(tempfile.mkdtemp())
    V = __import__('re').search(r"const APP_VERSION = '([^']+)'", (ROOT / 'src/app.js').read_text()).group(1)
    site(root, 'app', V, 'A'); site(root, 'v/old', '2.99.0', 'OLD')
    SLOW = {'s': 0}
    class Slow(http.server.SimpleHTTPRequestHandler):
        def do_GET(self):  # a weak signal: the site answers, eventually
            if SLOW['s'] and self.path.startswith('/app/'): __import__('time').sleep(SLOW['s'])
            return super().do_GET()
    h = functools.partial(Slow, directory=str(root))
    http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
    http.server.SimpleHTTPRequestHandler.extensions_map['.webmanifest'] = 'application/manifest+json'
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), h); threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f'http://localhost:{PORT}/'
    rels = [{'tag_name': 'v3.9.0', 'prerelease': False}]
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1280, 'height': 860})
        await ctx.add_init_script("if (!localStorage.getItem('commonplace.prefs')) localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '9.9.9', movedSeen: true }))")
        async def gh(r): await r.fulfill(status=200, content_type='application/json', body=json.dumps(rels if 'per_page' in r.request.url else rels[0]))
        await ctx.route('https://api.github.com/**', gh)
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        build = lambda: pg.evaluate("document.querySelector('meta[name=t-build]').content")
        await pg.goto(base + 'app/'); await pg.evaluate("() => navigator.serviceWorker.ready")
        await pg.reload(); await pg.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=20000); await pg.wait_for_timeout(800)
        keys = await pg.evaluate("caches.keys()")
        check('the app’s files are kept in a cache named for its folder and version', f'anabasis-_app_-{V}' in keys, keys)

        # an earlier version in its own folder on the same site
        p2 = await ctx.new_page(); p2.on('pageerror', lambda e: errs.append(str(e)[:200]))
        await p2.goto(base + 'v/old/'); await p2.evaluate("() => navigator.serviceWorker.ready"); await p2.reload(); await p2.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=20000); await p2.wait_for_timeout(800)
        await pg.reload(); await pg.wait_for_timeout(1200)
        keys = await pg.evaluate("caches.keys()")
        check('an earlier version’s folder keeps its own cache, and neither clears the other', f'anabasis-_app_-{V}' in keys and 'anabasis-_v_old_-2.99.0' in keys, keys)
        await p2.close()

        # Stay on this version
        await pg.evaluate("() => openSettings()"); await pg.wait_for_timeout(500)
        r = await pg.evaluate("() => ({ shown: !$('#stHoldRow').classList.contains('hidden'), label: $('#stHoldRow label').textContent, on: $('#stHold').checked })")
        check('Settings offers Stay on this version, naming it', r['shown'] and V in r['label'] and not r['on'], r)
        await pg.click('#stHold'); await pg.wait_for_timeout(400)
        r = await pg.evaluate("async () => ({ hold: await (await caches.open('anabasis-_app_-hold')).match(new URL('./hold', location.href).href).then(r => r && r.text()), on: HOLD_ON })")
        check('ticking it holds this version’s cache', r == {'hold': f'anabasis-_app_-{V}', 'on': True}, r)
        await pg.evaluate("() => $$('dialog[open]').forEach(d => d.close())")

        # a new version is published
        site(root, 'app', '3.9.0', 'B')
        await pg.reload(); await pg.wait_for_timeout(2500); await pg.reload(); await pg.wait_for_timeout(1500)
        check('while staying, reloading keeps the version you have, though a newer one is up', await build() == 'A', await build())
        check('…and doesn’t offer to reload into the newer one', not await pg.evaluate("/new version of Anabasis is ready/.test($('#toast').textContent)"))
        keys = await pg.evaluate("caches.keys()")
        check('…its files are kept even after the new version’s worker takes over', f'anabasis-_app_-{V}' in keys and 'anabasis-_app_-3.9.0' in keys, keys)
        await pg.wait_for_timeout(4500)
        r = await pg.evaluate("() => ({ bar: !$('#updBar').classList.contains('hidden'), msg: $('#updMsg').textContent, btn: $('#updBar [data-ub=get]').textContent })")
        check('it says a newer version is out, with Update now', r['bar'] and 'Anabasis 3.9.0 is out' in r['msg'] and 'staying on' in r['msg'] and r['btn'] == 'Update now', r)
        await pg.click('#updBar [data-ub=get]'); await pg.wait_for_timeout(3000); await pg.wait_for_timeout(500)
        check('Update now brings the new version', await build() == 'B', await build())
        keys = await pg.evaluate("caches.keys()")
        check('…and lets go of the old one', f'anabasis-_app_-{V}' not in keys and 'anabasis-_app_-hold' not in keys, keys)

        # 3.0.1: on a weak signal the app opens from the copy kept here, at once
        SLOW['s'] = 8
        t0 = __import__('time').monotonic(); await pg.reload(); await pg.wait_for_function("() => typeof P !== 'undefined' && !!document.querySelector('#editor')", timeout=20000)
        dt = __import__('time').monotonic() - t0; SLOW['s'] = 0
        check('on a slow connection the installed app opens from its own copy, without waiting for the network', dt < 4 and await build() == 'B', round(dt, 1))
        # a new release: it opens as the new version next time, and the page says it's ready
        await pg.wait_for_timeout(1500)
        site(root, 'app', '3.10.0', 'C')
        await pg.reload()
        check('a new release doesn’t hold up opening: this time it’s still the version kept here', await build() == 'B', await build())
        try: await pg.wait_for_function("() => $('#toast').classList.contains('show') && /new version of Anabasis is ready/.test($('#toast').textContent)", timeout=30000, polling=100)
        except Exception: pass
        t = await pg.evaluate("$('#toast').classList.contains('show') ? $('#toast').textContent : ''")
        check('once the new release is fetched, Anabasis says it’s ready, with Reload', 'new version of Anabasis is ready' in t and 'Reload' in t, t)
        if t:
            async with pg.expect_navigation(timeout=30000): await pg.click('#toast .toast-act')
            await pg.wait_for_function("() => !!document.querySelector('meta[name=t-build]')", timeout=20000)
        await pg.wait_for_timeout(500)
        check('Reload opens the new version', await build() == 'C', await build())

        # an earlier version opening work the newer one saved
        await pg.evaluate("async () => { P.title = 'Saved by the newer one'; const r = JSON.parse(sessionRecord()); r.by = '9.9.9'; await idb.set(STORE_KEY, JSON.stringify(r)); lsSet(STORE_KEY, 'idb'); }")
        p3 = await ctx.new_page(); p3.on('pageerror', lambda e: errs.append(str(e)[:200]))
        await p3.goto(base + 'v/old/'); await p3.wait_for_timeout(2000)
        r = await p3.evaluate("() => ({ open: $('#askDlg').open, t: $('#askTitle').textContent, m: $('#askMsg').textContent, ok: $('#askOk').textContent })")
        check('an earlier version warns before opening work a newer version saved', r['open'] and r['t'] == 'A newer version saved this' and '9.9.9' in r['m'] and r['ok'] == 'Open the newest version', r)
        await p3.click('#askCancel'); await p3.wait_for_timeout(800)
        check('…and opens it anyway if you say so', await p3.evaluate("P.title") == 'Saved by the newer one')
        await b.close()
    srv.shutdown()

    # the website's earlier-versions page
    out = root / 'web'
    r = subprocess.run([sys.executable, str(ROOT / 'tools/site/build_web.py'), '--out', str(out), '--host', 'anabasis.zerohistory.net', '--earlier', '3.0.1,3.0.0,<img src=x>,../../x'], capture_output=True, text=True)
    pgh = (out / 'versions' / 'index.html').read_text() if r.returncode == 0 else ''
    check('the website lists earlier versions, each at /v/<version>/', 'href="v/3.0.1/"' in pgh and 'href="v/3.0.0/"' in pgh and '<base href="/">' in pgh, r.stderr[-300:])
    check('…only real version numbers', '<img' not in pgh and '../' not in pgh)
    check('…and says to save a project file before going back', 'Before you go back' in pgh and 'Save' in pgh)
    hd = (out / '_headers').read_text()
    check('earlier versions get the app’s headers and stay out of search', '/_anabasis/v/*' in hd and '/v/*' in hd and 'X-Robots-Tag: noindex' in hd)
    shutil.rmtree(root, ignore_errors=True)
    check('no page errors', not errs, errs[:3])
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
