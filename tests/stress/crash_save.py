"""Stress: crash mid-save. A 200,000-word project is edited and saved, both to the browser's working copy and to
its project file, and the tab is killed at a random moment while that's happening, 100 times. Each time the
browser starts again from the same profile. Passes when it reopens every time with a whole project (every
chapter's words intact, the newest edit no older than the last one it reopened with) and the project file always
opens: the last good copy, never a half-written one.

The project file lives in the browser's private file system (the same kind of handle Save uses in Chrome and
Edge). Chromium's tab is crashed outright; Firefox and WebKit, which can't be crashed from a test, have their
window torn down without warning instead."""
import asyncio, random, re, shutil, tempfile
from pathlib import Path
from playwright.async_api import async_playwright
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from common import args, Server, Report, run, PREFS

A = args()
N = 12 if A.quick else 100

SETUP = """(() => {
  const words = 'the army marched north through the hills of Armenia in deep snow while the guides led them by night'.split(' ');
  const para = (c, i) => '<p>' + Array.from({ length: 110 }, (_, k) => words[(c * 7 + i * 3 + k) % words.length]).join(' ') + ` (${c}.${i}).</p>`;
  P.docs = []; for (let c = 1; c <= 30; c++) P.docs.push(Object.assign(newDoc('Chapter ' + c, Array.from({ length: 60 }, (_, i) => para(c, i)).join('')), { id: 'c' + c, order: c }));
  P.title = 'Crash test'; P.id = 'p-crash'; openDoc('c1', true); markDirty();
})"""

# the file Save writes to: a handle in the private file system, as a picked file would be
FILE = """(async () => { const root = await navigator.storage.getDirectory(); fileHandle = await root.getFileHandle('Crash test.anabasis', { create: true }); return !!fileHandle.createWritable; })()"""

EDIT = """(m => {
  const d = P.docs.find(x => x.id === 'c1'); d.html = d.html.replace(/<\\/p>$/, ' ' + m + '</p>'); d.modified = nowISO();
  openDoc('c1', true); markDirty();
  persistLocal(); if (window.__file) saveProject();
})"""

STATE = """(async () => {
  const txt = h => { const b = document.createElement('div'); b.innerHTML = h; return b.textContent; };
  let file = null;
  try {
    const root = await navigator.storage.getDirectory(), h = await root.getFileHandle('Crash test.anabasis'), f = await h.getFile();
    if (f.size) { const pk = await packageOpen(new Uint8Array(await f.arrayBuffer())); const o = JSON.parse(pk.text); file = { docs: o.docs.length, last: (txt(o.docs.find(d => d.id === 'c1').html).match(/k\\d+/g) || []).pop() || '', size: f.size, sums: o.docs.map(d => txt(d.html).length) }; }
    else file = { empty: true };
  } catch (e) { file = { error: String(e.message || e).slice(0, 200) }; }
  return { title: P.title, docs: P.docs.length, last: (txt(P.docs.find(d => d.id === 'c1')?.html || '').match(/k\\d+/g) || []).pop() || '',
           lens: P.docs.map(d => txt(d.html).length), file };
})()"""


async def main():
    rep = Report('crash_save', A.browser); srv = Server(A.port); rnd = random.Random(99)
    prof = Path(tempfile.mkdtemp(prefix='anabasis-crash-'))
    problems, kept_new, base, file_ok, opened, file_new = [], 0, None, 0, 0, 0
    use_file = A.browser != 'webkit'  # WebKit has no writable handles in the private file system
    async with async_playwright() as pw:
        bt = getattr(pw, A.browser)
        last = ''
        for i in range(N + 1):
            print('round', i, flush=True)
            ctx = await bt.launch_persistent_context(str(prof), viewport={'width': 1280, 'height': 860})
            await ctx.add_init_script(PREFS)
            pg = ctx.pages[0] if ctx.pages else await ctx.new_page()
            errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            await pg.goto(srv.url)
            try: await pg.wait_for_function('() => typeof appReady !== "undefined" && appReady && P', timeout=90000)
            except Exception as e: problems.append(f'{i}: didn’t start again ({str(e)[:100]})'); await ctx.close(); continue
            await pg.evaluate("() => { window.ask = async () => true; }")
            if i == 0:
                await pg.evaluate(SETUP); print('  set up', flush=True); await pg.wait_for_timeout(1500)
                await pg.evaluate("persistLocal()")
            else:
                opened += 1
                st = await pg.evaluate(STATE)
                if st['title'] != 'Crash test' or st['docs'] != 30: problems.append(f'{i}: reopened with {st["title"]!r}, {st["docs"]} chapters')
                elif base and st['lens'][1:] != base[1:]: problems.append(f'{i}: chapters 2–30 changed length')
                mk = int(st['last'][1:] or 0); was = int(last[1:] or 0)
                if mk < was: problems.append(f'{i}: reopened with k{mk}, older than k{was}, which it had already reopened with')
                kept_new += mk == i - 1
                last = st['last'] or last
                f = st['file']
                if use_file and i > 1:
                    if f.get('error') or f.get('empty'): problems.append(f'{i}: the project file didn’t open: {f}')
                    elif f['docs'] != 30 or f['sums'][1:] != base[1:]: problems.append(f'{i}: the project file was incomplete')
                    else: file_ok += 1; file_new += f['last'] == f'k{i - 1}'
            if base is None: base = (await pg.evaluate(STATE))['lens']
            if i == N: await ctx.close(); break
            if use_file:
                ok = await pg.evaluate(FILE)
                await pg.evaluate("window.__file = true")
                if i == 0: await pg.evaluate("saveProject()"); print('  first save', flush=True); await pg.wait_for_timeout(3000)
            # edit and save, then crash at a random moment while it's saving
            await pg.evaluate(EDIT, f'k{i}')
            await pg.wait_for_timeout(rnd.choice([0, 5, 20, 50, 100, 200, 400]))
            if A.browser == 'chromium':
                cdp = await ctx.new_cdp_session(pg)
                try: await asyncio.wait_for(cdp.send('Page.crash'), 3)
                except Exception: pass
            try: await asyncio.wait_for(ctx.close(), 20)
            except Exception: pass
            if errs: problems.append(f'{i}: page errors {errs[:2]}')
    srv.close(); shutil.rmtree(prof, ignore_errors=True)
    rep.metric('crashes', N); rep.metric('reopened with the edit made just before the crash', kept_new)
    if use_file: rep.metric('project file checked after a crash', file_ok); rep.metric('…holding the edit made just before the crash', file_new)
    rep.check(f'reopens every time with a whole project, never going backward ({opened} times)', not problems and opened == N, problems[:10])
    if use_file: rep.check('the project file is never half-written', file_ok == N - 1, file_ok)
    return rep.save()

run(main)
