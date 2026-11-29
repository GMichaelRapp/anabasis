#!/usr/bin/env python3
"""Run the storage probe in Chromium, Firefox and WebKit, opened from disk and from a local web server, twice each
(the second visit shows whether storage survived a reload). Prints one table; with --markdown, a Markdown table.

    python tools/probe/probe.py && python tools/probe/run.py [--markdown]

Playwright's WebKit is close to Safari but not the same: check real Safari on a Mac by hand as well.
"""
import argparse, asyncio, functools, http.server, pathlib, shutil, sys, tempfile, threading

ROOT = pathlib.Path(__file__).resolve().parents[2]
PAGE = ROOT / 'dist' / 'probe.html'


def serve(folder):
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(folder))
    h.log_message = lambda *a: None
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


async def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--markdown', action='store_true'); a = ap.parse_args()
    from playwright.async_api import async_playwright
    if not PAGE.exists(): sys.exit('build it first: python tools/probe/probe.py')
    srv = serve(PAGE.parent); http_url = f'http://localhost:{srv.server_address[1]}/probe.html'
    table = {}
    async with async_playwright() as pw:
        for name in [n for n in ('chromium', 'firefox', 'webkit') if pathlib.Path(getattr(pw, n).executable_path).exists()]:
            for where, url in (('from disk', PAGE.as_uri()), ('from a server', http_url)):
                prof = tempfile.mkdtemp(prefix='probe-')
                try:
                    ctx = await getattr(pw, name).launch_persistent_context(prof, headless=True)
                    for visit in (1, 2):
                        pg = await ctx.new_page()
                        await pg.goto(url)
                        for _ in range(120):  # polled from here: the page's policy forbids the eval wait_for_function needs
                            if (await pg.title()).endswith('done'): break
                            await pg.wait_for_timeout(500)
                        res = await pg.evaluate("window.__probe || []")
                        if not res: print(f'{name} {where} visit {visit}: no results ({await pg.title()})', file=sys.stderr)
                        await pg.close()
                        if visit == 2:
                            for r in res: table.setdefault(r['name'], {})[f'{name} {where}'] = r
                    await ctx.close()
                except Exception as e:
                    table.setdefault('(browser could not run)', {})[f'{name} {where}'] = {'ok': False, 'detail': str(e)[:120]}
                finally:
                    shutil.rmtree(prof, ignore_errors=True)
    srv.shutdown()
    cols = [f'{b} {w}' for b in ('chromium', 'firefox', 'webkit') for w in ('from disk', 'from a server')]
    mark = lambda r: '—' if r is None else ('pass' if r['ok'] is True else 'FAIL' if r['ok'] is False else 'note')
    if a.markdown:
        print('| Check | ' + ' | '.join(cols) + ' |'); print('|' + ' --- |' * (len(cols) + 1))
        for k, v in table.items(): print(f'| {k} | ' + ' | '.join(mark(v.get(c)) for c in cols) + ' |')
    else:
        for k, v in table.items():
            print(k)
            for c in cols:
                r = v.get(c)
                if r: print(f'    {c:24} {mark(r):5} {r["detail"][:90]}')


if __name__ == '__main__':
    asyncio.run(main())
