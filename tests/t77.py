"""3.0 About this copy and Check a copy: where a copy runs from (official addresses, a look-alike, a file, this
computer), the official-copy badge, and checking a file's fingerprint against the releases on GitHub (a match, a
changed file, an older release, GitHub unreachable or limiting, Work offline, and hostile answers)."""
import asyncio, hashlib, json, tempfile
from pathlib import Path
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from playwright.async_api import async_playwright


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs, asked = [], []
    tmp = Path(tempfile.mkdtemp())
    good, old, bad = tmp / 'anabasis.html', tmp / 'old.html', tmp / 'changed.html'
    good.write_text('<!doctype html><title>Anabasis</title>release 3', encoding='utf-8')
    old.write_text('<!doctype html><title>Anabasis</title>release 2', encoding='utf-8')
    bad.write_text('<!doctype html><title>Anabasis</title>release 3<script>steal()</script>', encoding='utf-8')
    dg = lambda f: 'sha256:' + hashlib.sha256(f.read_bytes()).hexdigest()
    state = {'mode': 'ok'}
    rels = [
        {'tag_name': 'v3.0.0', 'published_at': '2026-12-20T10:00:00Z', 'assets': [{'name': 'anabasis.html', 'digest': dg(good)}, {'name': 'SHA256SUMS.txt', 'digest': 'sha256:' + '0' * 64}]},
        {'tag_name': 'v2.12.0', 'published_at': '2026-11-27T10:00:00Z', 'assets': [{'name': 'anabasis.html', 'digest': dg(old)}]},
        {'tag_name': 'v9.9.9', 'draft': True, 'assets': [{'name': 'anabasis.html', 'digest': dg(bad)}]},
        {'tag_name': '<img src=x onerror=window.__x=1>', 'assets': [{'name': 'anabasis.html', 'digest': 'sha256:<b>'}, None, 'junk']},
        None, 'junk',
    ]
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1280, 'height': 860})
        await ctx.add_init_script("localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '9.9.9' }))")
        async def gh(r):
            asked.append(r.request.url)
            if state['mode'] == 'limit': await r.fulfill(status=403, body='{}'); return
            if state['mode'] == 'weird': await r.fulfill(status=200, content_type='application/json', body=json.dumps({'message': 'nope'})); return
            await r.fulfill(status=200, content_type='application/json', body=json.dumps(rels))
        await ctx.route('https://api.github.com/repos/gmichaelrapp/anabasis/releases*', gh)
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        await pg.goto(URL); await pg.wait_for_timeout(1500)

        # ---- where a copy runs from
        w = lambda href: pg.evaluate("h => { const u = new URL(h); return copyWhere(u); }", href)
        r = await w('https://anabasis.zerohistory.net/app/')
        check('the new address is an official copy', r['kind'] == 'ok' and r['head'] == 'Official copy' and r['text'].find('anabasis.zerohistory.net') >= 0, r)
        check('…as are the test-build address, the old address and GitHub Pages', all([(await w(u))['kind'] == 'ok' for u in ('https://alpha.zerohistory.net/', 'https://zerohistory.net/anabasis/app/', 'https://gmichaelrapp.github.io/anabasis/')]))
        for u in ('https://anabasis.zerohistory.net.evil.example/app/', 'https://anabasis-zerohistory.net/app/', 'http://anabasis.zerohistory.net/app/', 'https://gmichaelrapp.github.io/other/', 'https://zerohistory.net/somewhere/'):
            r = await w(u)
            check(f'…but not {u}', r['kind'] == 'warn' and r['head'] == 'Not an official address', r)
        check('a downloaded file says so, and how to check it', (await w('file:///Users/x/anabasis.html'))['kind'] == 'file')
        check('localhost is a copy on this computer', (await w('http://localhost:8765/'))['head'] == 'A copy on this computer')
        check('Help has About this copy (no badge for a file)', await pg.evaluate("() => $('#helpCopy').textContent === 'About this copy' && !$('#helpCopy').classList.contains('copy-badge')"))

        # ---- Check a copy
        await pg.evaluate("() => openCopyInfo()"); await pg.wait_for_timeout(200)
        r = await pg.evaluate("() => ({ open: $('#copyDlg').open, where: $('#copyWhere').textContent })")
        check('About this copy says what this copy is', r['open'] and 'A downloaded file' in r['where'] and 'Anabasis ' in r['where'], r)
        async def pick(f):
            async with pg.expect_file_chooser() as fc:
                await pg.click('#copyPick')
            await (await fc.value).set_files(str(f)); await pg.wait_for_timeout(500)
            return await pg.evaluate("() => ({ t: $('#copyResult').textContent, k: ($('#copyResult .copy-where') || {}).className || '', imgs: $$('#copyResult img').length })")
        r = await pick(good)
        check('a released file is recognized, byte for byte', 'Anabasis 3.0.0, exactly as released' in r['t'] and ' ok' in r['k'] and hashlib.sha256(good.read_bytes()).hexdigest() in r['t'], r)
        r = await pick(old)
        check('…an older release too, saying a newer one is in use', 'Anabasis 2.12.0, exactly as released' in r['t'] and 'newer version' in r['t'], r)
        r = await pick(bad)
        check('a changed file matches nothing, and the warning says what to do', 'Doesn’t match any release' in r['t'] and ' warn' in r['k'] and r['t'].find('anabasis.zerohistory.net') >= 0, r)
        check('…a draft release doesn’t count, and junk in GitHub’s answer is ignored and shown as text', r['imgs'] == 0 and not await pg.evaluate("window.__x || 0") and '2 releases' in r['t'], r['t'])
        check('only the release list was fetched (the file stayed here)', all(u.startswith('https://api.github.com/repos/gmichaelrapp/anabasis/releases?') for u in asked) and len(asked) == 3, asked)
        state['mode'] = 'limit'; r = await pick(good)
        check('when GitHub limits requests, it says so and still shows the fingerprint to compare by hand', 'Couldn’t reach GitHub' in r['t'] and 'limiting' in r['t'] and 'SHA256SUMS' in r['t'], r['t'])
        state['mode'] = 'weird'; r = await pick(good)
        check('…and an unexpected answer is handled the same way', 'Couldn’t reach GitHub' in r['t'], r['t'])
        state['mode'] = 'ok'; n = len(asked)
        await pg.evaluate("() => { PREFS.offline = true; }"); r = await pick(good)
        check('with Work offline, nothing is fetched', len(asked) == n and 'offline' in r['t'], r['t'])
        await pg.evaluate("() => { PREFS.offline = false; }")
        await b.close()
    check('no page errors', not errs, errs[:3])
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
