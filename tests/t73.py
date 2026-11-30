"""3.0 at its own address: the website built for anabasis.zerohistory.net (front page at /, its links unprefixed,
headers for the address and the folder behind it, redirects that name the host and a catch-all that comes last),
the older path build unchanged, and the one-time notice for people whose projects are at the old address."""
import asyncio, subprocess, sys, tempfile
from pathlib import Path
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL, ROOT
from playwright.async_api import async_playwright


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)

    # ---- the website, at its own address
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / '_anabasis'
        r = subprocess.run([sys.executable, str(ROOT / 'tools/site/build_web.py'), '--out', str(out), '--host', 'anabasis.zerohistory.net', '--dir', '/_anabasis/'], capture_output=True, text=True)
        check('the site builds for anabasis.zerohistory.net', r.returncode == 0, r.stderr[-400:])
        page = (out / 'index.html').read_text(encoding='utf-8')
        check('…the front page links from / (no <base> sending them into the folder)', '<base' not in page and 'href="app/"' in page, page[:200])
        check('…and its sharing links name the new address', 'og:url" content="https://anabasis.zerohistory.net/"' in page)
        check('…the app, the download and the story are there', (out / 'app' / 'index.html').exists() and (out / 'app' / 'sw.js').exists() and (out / 'anabasis.html').exists() and (out / 'story' / 'index.html').exists())
        rd = (out / '_redirects').read_text().strip().split('\n')
        check('the short addresses name the host', all(l.startswith('https://anabasis.zerohistory.net/') for l in rd), rd)
        check('…the download goes to the file at the new address', 'https://anabasis.zerohistory.net/download  /anabasis.html  302' in rd, rd)
        check('…and everything else at that address is served from the folder, as the last rule', rd[-1] == 'https://anabasis.zerohistory.net/*  /_anabasis/:splat  200!', rd[-1])
        hd = (out / '_headers').read_text()
        blocks = {b.split('\n', 1)[0].strip(): b for b in hd.strip().split('\n\n')}
        check('headers cover the folder behind the address', all(k in blocks for k in ('/_anabasis/', '/_anabasis/app/*', '/_anabasis/app/sw.js', '/_anabasis/anabasis.html')), list(blocks))
        check('…and the address people see', all(k in blocks for k in ('/app/*', '/app/sw.js', '/anabasis.html', '/story/')), list(blocks))
        check('…but leave the shared site’s own home page alone', '/' not in blocks and '/index.html' not in blocks, list(blocks))
        check('…and the download still comes as a file', 'attachment' in blocks['/anabasis.html'] and 'attachment' in blocks['/_anabasis/anabasis.html'])
        out2 = Path(tmp) / 'path'
        r = subprocess.run([sys.executable, str(ROOT / 'tools/site/build_web.py'), '--out', str(out2), '--base', '/anabasis/'], capture_output=True, text=True)
        rd2 = (out2 / '_redirects').read_text()
        check('the path build (2.x, under /anabasis/) is unchanged', r.returncode == 0 and '<base href="/anabasis/">' in (out2 / 'index.html').read_text() and rd2.startswith('/anabasis/download') and 'https://' not in rd2.split()[0], rd2[:200])
        r = subprocess.run([sys.executable, str(ROOT / 'tools/site/build_web.py'), '--out', str(out2), '--base', '/anabasis/', '--host', 'x.example'], capture_output=True, text=True)
        check('…and the two can’t be mixed', r.returncode != 0)

    # ---- the notice for people arriving from the old address
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1280, 'height': 860})
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        await pg.goto(URL); await pg.wait_for_timeout(1500)
        r = await pg.evaluate("() => ({ tour: !$('#tour').classList.contains('hidden'), ask: $('#askDlg').open, seen: !!PREFS.movedSeen })")
        check('a first visit anywhere else goes straight to the tour, with no notice', r['tour'] and not r['ask'] and not r['seen'], r)
        await pg.evaluate("() => endTour()")
        await pg.evaluate("() => { window.__opened = []; window.open = (u, ...a) => { window.__opened.push([u, ...a]); }; window.__done = movedNotice('anabasis.zerohistory.net'); }")
        await pg.wait_for_timeout(200)
        r = await pg.evaluate("() => ({ open: $('#askDlg').open, t: $('#askTitle').textContent, m: $('#askMsg').textContent, ok: $('#askOk').textContent })")
        check('at anabasis.zerohistory.net, a first visit says where older projects are', r['open'] and r['t'] == 'Used Anabasis before?' and 'zerohistory.net/anabasis/app' in r['m'] and 'choose Save' in r['m'] and 'choose Open' in r['m'], r)
        await pg.click('#askOk'); await pg.evaluate("() => window.__done")
        r = await pg.evaluate("() => window.__opened")
        check('…and opens the old address in a new tab', r == [['https://zerohistory.net/anabasis/app/', '_blank', 'noopener']], r)
        await pg.evaluate("() => { window.__done = movedNotice('anabasis.zerohistory.net'); }"); await pg.wait_for_timeout(200)
        check('…only once', not await pg.evaluate("$('#askDlg').open") and await pg.evaluate("PREFS.movedSeen === true"))
        await b.close()
    check('no page errors', not errs, errs[:3])
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
