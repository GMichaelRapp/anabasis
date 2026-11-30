"""Shared pieces for the stress tests (Part 6 of the 3.0 design): a local web server for the built app, a browser by
name (chromium, firefox or webkit), pages with the usual test preferences, a results file, and checks.

Each stress test is a script: python tests/stress/<name>.py [--browser chromium|firefox|webkit] [--quick].
--quick runs a smaller version, for trying a change; the numbers that count come from a full run.
Results go to tests/out/stress-<browser>.json as well as the console, one entry per test."""
import argparse, asyncio, functools, http.server, json, os, sys, threading, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(os.environ.get('ANABASIS_OUT', ROOT / 'tests' / 'out'))
DIST = ROOT / 'dist'
PREFS = "try { if (!localStorage.getItem('commonplace.prefs')) localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '99.0.0', movedSeen: true, installAsked: 9e15 })); } catch (e) {}"


def args(extra=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--browser', default=os.environ.get('STRESS_BROWSER', 'chromium'), choices=['chromium', 'firefox', 'webkit'])
    ap.add_argument('--quick', action='store_true', help='a smaller run, for trying a change')
    ap.add_argument('--port', type=int, default=int(os.environ.get('STRESS_PORT', 8840)))
    if extra: extra(ap)
    return ap.parse_args()


class Server:
    """the built app (dist/) over http://localhost, so every engine gets a real origin with IndexedDB"""
    def __init__(self, port, root=DIST):
        h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(root))
        http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
        self.srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), h)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.url = f'http://localhost:{port}/anabasis.html'
    def close(self): self.srv.shutdown()


class Report:
    def __init__(self, name, browser):
        self.name, self.browser, self.ok, self.rows, self.metrics, self.t0 = name, browser, True, [], {}, time.time()
    def check(self, what, cond, extra=''):
        print(('PASS ' if cond else 'FAIL ') + what, extra if not cond else '', flush=True)
        self.rows.append({'check': what, 'pass': bool(cond), 'detail': str(extra)[:500] if not cond else ''}); self.ok = self.ok and bool(cond)
    def metric(self, k, v, unit=''):
        self.metrics[k] = v; print(f'  {k}: {v}{unit}', flush=True)
    def save(self):
        OUT.mkdir(parents=True, exist_ok=True)
        f = OUT / f'stress-{self.browser}.json'
        data = json.loads(f.read_text()) if f.exists() else {}
        data[self.name] = {'pass': self.ok, 'seconds': round(time.time() - self.t0), 'checks': self.rows, 'metrics': self.metrics}
        f.write_text(json.dumps(data, indent=1))
        print(('ALL OK' if self.ok else 'SOME FAILED') + f'  ({self.name}, {self.browser}, {round(time.time() - self.t0)} s)', flush=True)
        return self.ok


async def launch(pw, browser):
    # Chromium reports memory only roughly unless asked; the memory checks need the real figure
    return await getattr(pw, browser).launch(**({'args': ['--enable-precise-memory-info', '--js-flags=--expose-gc']} if browser == 'chromium' else {}))


async def new_page(b, url, errs, viewport=None, prefs=PREFS, **ctx_kw):
    ctx = await b.new_context(viewport=viewport or {'width': 1440, 'height': 900}, **ctx_kw)
    await ctx.add_init_script(prefs)
    pg = await ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    await pg.goto(url)
    await pg.wait_for_function('() => typeof appReady !== "undefined" && appReady', timeout=90000)
    # every question answers itself yes in a stress test, so nothing waits on a person
    await pg.evaluate("() => { window.ask = async () => true; }")
    return ctx, pg


def run(main):
    sys.exit(0 if asyncio.run(main()) else 1)
