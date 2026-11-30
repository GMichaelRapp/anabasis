"""3.0 website: the release ledger and Check your copy. Built from a list of releases with hostile entries mixed in;
the ledger shows only real versions, dates and fingerprints, newest first; the check page names a published copy
(newest, older, test build), catches a changed copy, an unknown version and a file that isn't Anabasis, makes no
connections, runs only its own pinned script under Trusted Types, and both pages build without a list."""
import asyncio, functools, hashlib, http.server, json, shutil, subprocess, sys, tempfile, threading
from pathlib import Path
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import ROOT
from playwright.async_api import async_playwright

PORT = 8797


def fake(v, extra=''):
    return f"<!doctype html><title>Anabasis</title><script>const APP_VERSION = '{v}';{extra}</script>".encode()


def rel(tag, data, date='2026-12-01T10:00:00Z', pre=False, **kw):
    return dict({'tag_name': tag, 'published_at': date, 'prerelease': pre, 'draft': False,
                 'assets': [{'name': 'SHA256SUMS.txt', 'digest': 'sha256:' + '0' * 64},
                            {'name': 'anabasis.html', 'digest': 'sha256:' + hashlib.sha256(data).hexdigest()}]}, **kw)


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    root = Path(tempfile.mkdtemp())
    files = {'new': fake('9.1.0'), 'old': fake('9.0.0'), 'test': fake('9.2.0-alpha.1')}
    files['changed'] = files['old'].replace(b'Anabasis', b'Anabasls')
    files['unknown'] = fake('9.3.0')
    files['other'] = b'<p>A holiday letter</p>'
    for k, v in files.items(): (root / f'{k}.html').write_bytes(v)
    ledger = [rel('v9.0.0', files['old'], '2026-11-02T10:00:00Z'), rel('v9.2.0-alpha.1', files['test'], '2026-12-03T10:00:00Z', True),
              rel('v9.1.0', files['new'], '2026-12-01T10:00:00Z'),
              rel('v9.9.9', b'draft', draft=True),
              rel('v<img src=x onerror=alert(1)>', b'x'), rel('v9.4.0', b'x', date='"><script>alert(1)</script>'),
              dict(rel('v9.5.0', b'x'), assets=[{'name': 'anabasis.html', 'digest': 'sha256:"><b>'}]),
              dict(rel('v9.6.0', b'x'), assets=[{'name': 'anabasis.html', 'digest': 'md5:abc'}]),
              rel('v9.0.0', b'a second 9.0.0'), rel('v9.7.0', b'x', date='2026-13-45T10:00:00Z'), 'not a release', None]
    # GitHub's pages written one after another, as the site build may save them
    (root / 'rel.json').write_text(json.dumps(ledger[:3]) + '\n' + json.dumps(ledger[3:]), encoding='utf-8')

    out = root / 'site'
    r = subprocess.run([sys.executable, str(ROOT / 'tools/site/build_web.py'), '--out', str(out), '--host', 'anabasis.zerohistory.net', '--ledger', str(root / 'rel.json')], capture_output=True, text=True)
    check('the site builds with the release ledger', r.returncode == 0 and 'the release ledger (3 releases)' in r.stdout, (r.stdout + r.stderr)[-400:])
    if r.returncode: print('SOME FAILED'); return False
    led = json.loads((out / 'releases' / 'ledger.json').read_text())
    check('only real releases go in, newest first, the duplicate and the draft left out', [x['version'] for x in led['releases']] == ['9.2.0-alpha.1', '9.1.0', '9.0.0'] and led['latest'] == '9.1.0', led)
    rp = (out / 'releases' / 'index.html').read_text()
    check('the ledger page lists each with its date and full fingerprint', all(hashlib.sha256(files[k]).hexdigest() in rp for k in ('new', 'old', 'test')) and '1 December 2026' in rp and 'test build' in rp, rp[:300])
    check('…and nothing hostile reaches it', '<img' not in rp and '<script' not in rp and 'onerror' not in rp and 'sha256:' not in rp and '9.5.0' not in rp and '9.4.0' not in rp and '9.7.0' not in rp)
    check('…with how to check by hand and the build attestation', 'shasum -a 256 anabasis.html' in rp and 'Get-FileHash' in rp and 'gh attestation verify' in rp)
    cp = (out / 'check' / 'index.html').read_text()
    check('the check page carries the list in the page, inert', cp.count('<script') == 3 and 'type="application/json" id="ledger"' in cp and '<img' not in cp)
    hd = (out / '_headers').read_text()
    blocks = {b.split('\n', 1)[0].strip(): b for b in hd.strip().split('\n\n')}
    check('the check page’s policy allows only its own script and no connections', all(k in blocks and "script-src 'sha256-" in blocks[k] and "default-src 'none'" in blocks[k] and "frame-ancestors 'none'" in blocks[k] and 'connect-src' not in blocks[k] and "require-trusted-types-for 'script'" in blocks[k] for k in ('/check/', '/_anabasis/check/')), list(blocks))
    check('…and the ledger page runs no script at all', 'script-src' not in blocks['/releases/'] and "default-src 'none'" in blocks['/releases/'])
    front = (out / 'index.html').read_text(); vp = (out / 'versions' / 'index.html').read_text()
    check('the front page and the earlier-versions page link to both', 'href="releases/"' in front and 'href="check/"' in front and 'href="releases/"' in vp and 'href="check/"' in vp)

    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(out))
    http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), h); threading.Thread(target=srv.serve_forever, daemon=True).start()
    errs, csp, net = [], [], []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for width in (1280, 390):
            pg = await b.new_page(viewport={'width': width, 'height': 860})
            pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            pg.on('console', lambda m: m.type == 'error' and csp.append(m.text[:200]))
            pg.on('request', lambda q: net.append(q.url))
            await pg.goto(f'http://localhost:{PORT}/check/'); await pg.wait_for_load_state('networkidle'); net.clear()

            async def verdict(name):
                await pg.set_input_files('#file', str(root / f'{name}.html'))
                await pg.wait_for_function("() => document.querySelector('#result .verdict')", timeout=5000)
                return await pg.evaluate("() => { const v = document.querySelector('#result .verdict'); const r = { kind: v.className.replace('verdict ', ''), head: v.querySelector('h2').textContent, text: v.textContent, focus: document.activeElement.id }; document.querySelector('#result').replaceChildren(); return r; }")
            if width == 1280:
                v = await verdict('new')
                check('the newest release: exactly as published, the newest', v['kind'] == 'ok' and v['head'] == 'This is Anabasis 9.1.0, exactly as published.' and 'It’s the newest version.' in v['text'] and '1 December 2026' in v['text'], v)
                check('…the answer is announced and focused, its fingerprint shown', v['focus'] == 'result' and hashlib.sha256(files['new']).hexdigest() in v['text'])
                v = await verdict('old')
                check('an older release: genuine, and the newer one is offered', v['kind'] == 'ok' and '9.0.0' in v['head'] and 'A newer version, 9.1.0, is out.' in v['text'], v)
                v = await verdict('test')
                check('a test build says so', v['kind'] == 'ok' and '9.2.0-alpha.1' in v['head'] and 'test build' in v['text'], v)
                v = await verdict('changed')
                check('a changed copy of a release is caught', v['kind'] == 'bad' and v['head'] == 'This file has been changed.' and 'It says it’s Anabasis 9.0.0' in v['text'] and 'Don’t open your projects in it.' in v['text'], v)
                v = await verdict('unknown')
                check('a version not in the list sends you to the in-app check', v['kind'] == 'warn' and '9.3.0' in v['text'] and 'Help → About this copy' in v['text'], v)
                v = await verdict('other')
                check('a file that isn’t Anabasis says so', v['kind'] == 'bad' and v['head'] == 'This isn’t a copy of Anabasis.', v)
                check('checking makes no connections at all', not net, net[:5])
                before = len(csp)
                hostile = await pg.evaluate("() => { try { document.body.innerHTML = '<b>x</b>'; return 'written'; } catch (e) { return e.name; } }")
                check('…and Trusted Types refuses any markup written into the page', hostile == 'TypeError', hostile)
                del csp[before:]  # that refusal's own console message
            else:
                v = await verdict('new')
                over = await pg.evaluate("() => document.documentElement.scrollWidth > innerWidth")
                check('on a phone it works and nothing runs off the side', v['kind'] == 'ok' and not over, over)
                await pg.goto(f'http://localhost:{PORT}/releases/'); await pg.wait_for_load_state('networkidle')
                over = await pg.evaluate("() => document.documentElement.scrollWidth > innerWidth")
                check('…the ledger too', not over)
            await pg.close()
        axe = Path(ROOT / 'tests' / 'vendor' / 'axe.min.js').read_text(encoding='utf-8')
        for scheme in ('light', 'dark'):
            for path in ('releases/', 'check/'):
                pg = await b.new_page(color_scheme=scheme, bypass_csp=True)  # only so axe can be added
                await pg.goto(f'http://localhost:{PORT}/{path}')
                if path == 'check/':
                    await pg.set_input_files('#file', str(root / 'changed.html')); await pg.wait_for_selector('.verdict')
                await pg.add_script_tag(content=axe)
                v = await pg.evaluate("async () => (await axe.run()).violations.map(v => v.id + ' ×' + v.nodes.length)")
                check(f'no accessibility problems on {path} ({scheme})', not v, v)
                await pg.close()
        await b.close()
    srv.shutdown()
    check('no page errors', not errs, errs[:3])
    check('no policy violations', not [c for c in csp if 'Content Security Policy' in c or 'TrustedHTML' in c], csp[:3])

    # without a list the pages still build, and say where to look instead
    out2 = root / 'bare'
    r = subprocess.run([sys.executable, str(ROOT / 'tools/site/build_web.py'), '--out', str(out2), '--host', 'anabasis.zerohistory.net', '--ledger', ''], capture_output=True, text=True, env={**_os.environ, 'ANABASIS_LEDGER': ''})
    cp2 = (out2 / 'check' / 'index.html').read_text() if r.returncode == 0 else ''
    check('without a list both pages build and point to GitHub', r.returncode == 0 and 'built without the list' in cp2 and '<script' not in cp2 and 'built without the list' in (out2 / 'releases' / 'index.html').read_text(), r.stderr[-300:])
    (root / 'bad.json').write_text('{"message": "API rate limit exceeded"}')
    r = subprocess.run([sys.executable, str(ROOT / 'tools/site/build_web.py'), '--out', str(out2), '--host', 'anabasis.zerohistory.net', '--ledger', str(root / 'bad.json')], capture_output=True, text=True)
    check('…and so does an answer from GitHub that isn’t a list', r.returncode == 0 and 'no release ledger' in r.stdout, r.stdout[-300:] + r.stderr[-300:])
    shutil.rmtree(root, ignore_errors=True)
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
