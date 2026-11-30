"""3.0 alpha, the tester build: the Alpha button and what it says, Report a problem with storage and recent errors,
the warning before the browser's space runs out, version order with test builds, the update check finding the newest
test build, and the hosted alpha copy (its name, kept out of search, its own caches)."""
import asyncio, json, subprocess, sys, tempfile, urllib.parse
from pathlib import Path
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL, ROOT
import re as _re
REAL = _re.search(r"const APP_VERSION = '([^']+)'", (ROOT / 'src' / 'app.js').read_text(encoding='utf-8')).group(1)
# A test build of a later version, built into a scratch folder (build.py --version), so this suite runs on releases too.
VN = 1
V = '9.1.0-alpha.1'
NICE = '9.1 alpha 1'
TEST_PAGE = Path(tempfile.mkdtemp()) / 'anabasis.html'
subprocess.run([sys.executable, str(ROOT / 'build.py'), '--version', V, '--out', str(TEST_PAGE)], check=True, capture_output=True)
from playwright.async_api import async_playwright


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    NEXT, DRAFT = f'9.1.0-alpha.{VN + 1}', f'9.1.0-alpha.{VN + 2}'
    rels = [{'tag_name': 'v2.12.0'}, {'tag_name': 'v' + REAL}, {'tag_name': 'v' + DRAFT, 'draft': True}, {'tag_name': 'v' + NEXT, 'prerelease': True}, {'tag_name': 'v' + V, 'prerelease': True}]
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1440, 'height': 900})
        await ctx.add_init_script("localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '%s' }))" % V)
        async def gh(r): await r.fulfill(status=200, content_type='application/json', body=json.dumps(rels))
        await ctx.route('https://api.github.com/repos/gmichaelrapp/anabasis/releases*', gh)
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        await pg.goto(TEST_PAGE.as_uri()); await pg.wait_for_timeout(1500)

        # ---- the Alpha button
        r = await pg.evaluate("() => ({ alpha: IS_ALPHA, shown: !$('#alphaBadge').classList.contains('hidden'), dot: $('#alphaBadge').classList.contains('fresh'), dialogs: !!document.querySelector('dialog[open]') })")
        check('a test build shows the Alpha button, with a dot until you’ve looked', r['alpha'] and r['shown'] and r['dot'], r)
        check('…and opens nothing in your way', not r['dialogs'])
        await pg.click('#alphaBadge'); await pg.wait_for_timeout(300)
        r = await pg.evaluate("() => ({ open: $('#alphaDlg').open, h: $('#alphaDlg h3').textContent, steps: $$('#alphaDlg li').length, st: $('#alphaStorage').textContent, dot: $('#alphaBadge').classList.contains('fresh'), seen: PREFS.alphaSeen })")
        check('it says what this build is and what to try', r['open'] and NICE in r['h'] and r['steps'] == 4, r)
        check('…how much storage it’s using', 'using' in r['st'] or 'doesn’t report' in r['st'], r['st'])
        check('…and the dot goes once you’ve looked', not r['dot'] and r['seen'] == V, r)

        # ---- Report a problem
        await pg.evaluate("() => setTimeout(() => { throw new Error('test failure for the report'); }, 0)"); await pg.wait_for_timeout(200)
        errs[:] = [e for e in errs if 'test failure for the report' not in e]
        await pg.click('#alphaReport'); await pg.wait_for_timeout(300)
        env = await pg.inner_text('#fbEnv')
        check('Report a problem opens feedback set to a problem', await pg.evaluate("() => $('#fbDlg').open && $('#fbKind').value === 'bug'"))
        check('…with the storage and the recent error filled in, for you to see', 'storage ' in env and 'recent errors: test failure for the report' in env, env)
        await pg.fill('#fbMsg', 'Saving on my iPad froze')
        await pg.evaluate("() => { window.__opened = []; window.open = u => { window.__opened.push(u); }; }")
        await pg.click('#fbGitHub'); await pg.wait_for_timeout(100)
        u = (await pg.evaluate("() => window.__opened"))[0]; q = urllib.parse.parse_qs(urllib.parse.urlparse(u).query)
        check('the GitHub issue is marked as an alpha report', q['title'][0] == '[9.1 alpha] Problem: Saving on my iPad froze' and q['labels'][0] == 'bug,alpha', q)
        title = await pg.evaluate("() => P.title")
        check('…and carries nothing from the project', title not in u)

        # ---- storage running out
        r = await pg.evaluate("""async () => {
          const real = navigator.storage.estimate.bind(navigator.storage);
          navigator.storage.estimate = async () => ({ usage: 850e6, quota: 1000e6 });
          storageAt = 0; await storageWatch(); const t = $('#toast').textContent, shown = $('#toast').classList.contains('show');
          $('#toast').classList.remove('show'); storageAt = 0; await storageWatch(); const again = $('#toast').classList.contains('show');
          navigator.storage.estimate = real; return { t, shown, again, btn: !!$('#toast .toast-act') };
        }""")
        check('at four-fifths full, a warning with a Save now button', r['shown'] and 'nearly full (850.0 MB of 1000.0 MB)' in r['t'] and r['btn'], r)
        check('…once a session', not r['again'])
        r = await pg.evaluate("""async () => { navigator.storage.estimate = async () => ({ usage: 50e6, quota: 1000e6 }); storageWarned = false; storageAt = 0; $('#toast').classList.remove('show'); await storageWatch(); return $('#toast').classList.contains('show'); }""")
        check('…and not before', not r)

        # ---- versions and the update check
        r = await pg.evaluate("""() => { const v = ['3.0.0', '2.12.0', '3.0.0-beta.1', '3.0.0-alpha.10', '3.0.0-alpha.2', '2.9.1', '3.0.0-alpha.1']; return v.sort(vcmp); }""")
        check('test builds sort before their release, and alpha.10 after alpha.2', r == ['2.9.1', '2.12.0', '3.0.0-alpha.1', '3.0.0-alpha.2', '3.0.0-alpha.10', '3.0.0-beta.1', '3.0.0'], r)
        r = await pg.evaluate("async () => { const t = await updCheck(true); return { t, msg: $('#updMsg').textContent }; }")
        check('the update check finds the newest test build, skipping drafts and older releases', r['t'] == NEXT and f'{NEXT} is out' in r['msg'], r)
        await b.close()

    # ---- the hosted alpha copy
    out = Path(tempfile.mkdtemp()) / 'alpha'
    subprocess.run([sys.executable, str(ROOT / 'tools' / 'site' / 'build_site.py'), '--alpha', '--out', str(out)], check=True, capture_output=True)
    man = json.loads((out / 'manifest.webmanifest').read_text()); html = (out / 'index.html').read_text(encoding='utf-8'); sw = (out / 'sw.js').read_text()
    check('the hosted alpha installs as “Anabasis Alpha”', man['name'] == 'Anabasis Alpha' and man['scope'] == './', man['name'])
    check('…stays out of search results', '<meta name="robots" content="noindex, nofollow">' in html[:3000])
    check('…keeps its own offline caches, so it never clears another copy’s', "TAG = 'anabasis-alpha-' + SCOPE" in sw and "k.startsWith(TAG + '-')" in sw and "'anabasis-2" not in sw)
    check('…and offers the same single file to download', (out / 'anabasis.html').exists())
    plain = Path(tempfile.mkdtemp()) / 'site'
    subprocess.run([sys.executable, str(ROOT / 'tools' / 'site' / 'build_site.py'), '--out', str(plain)], check=True, capture_output=True)
    check('the regular hosted copy is unchanged', 'noindex' not in (plain / 'index.html').read_text(encoding='utf-8')[:3000] and json.loads((plain / 'manifest.webmanifest').read_text())['name'] == 'Anabasis')
    check('no page errors', not errs, errs[:3])
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
