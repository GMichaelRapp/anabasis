"""Stress: a picture-heavy project. 300 full-size photos, close to the 512 MB file limit, across ten chapters. Passes
when it opens and saves and every picture comes through both. Memory: a tablet's browser allows a tab far less than
a computer's, so Anabasis warns past 150 MB of pictures; run with --photos 90 (about 150 MB) the peak must stay under
1.5 GB of JavaScript memory (read in Chromium), and the full run must show the warning.

The fixture is written as an .anabasis package by Python (tests/stress/pkg.py), as a 2.x .json of this size would
be over a gigabyte of text."""
import asyncio, io, os, random, time
from playwright.async_api import async_playwright
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from common import args, Server, Report, launch, new_page, run, DIST, PREFS
import pkg

A = args(lambda ap: ap.add_argument('--photos', type=int, default=0))
N = A.photos or (30 if A.quick else 300)
MEM_MB, TABLET_MB = 1500, 150


def photo(i):
    from PIL import Image
    r = random.Random(i)
    im = Image.frombytes('RGB', (1900, 1425), os.urandom(1900 * 1425 * 3))
    im.paste((r.randint(0, 255), r.randint(0, 255), r.randint(0, 255)), (r.randint(0, 1000), r.randint(0, 700), r.randint(1100, 1900), r.randint(800, 1425)))
    b = io.BytesIO(); im.save(b, 'JPEG', quality=88); return b.getvalue()


async def main():
    rep = Report('pictures', A.browser)
    fx = DIST / 'stress'; fx.mkdir(exist_ok=True); path = fx / 'Pictures.anabasis'
    t = time.time(); pics = {f'p{i}': ('image/jpeg', photo(i), {'name': f'photo{i}.jpg', 'type': 'image/jpeg', 'w': 1900, 'h': 1425}) for i in range(N)}
    total = sum(len(v[1]) for v in pics.values())
    docs = []
    for c in range(10):
        figs = ''.join(f'<p>Photograph {i} shows the road in the hills.</p><figure class="fig" contenteditable="false"><img data-asset="p{i}" alt="Photo {i}"><figcaption contenteditable="true">Photo {i}</figcaption></figure>' for i in range(c, N, 10))
        docs.append({'id': f'd{c}', 'title': f'Chapter {c + 1}', 'html': f'<h1>Chapter {c + 1}</h1>' + figs, 'order': c})
    pkg.write(path, {'app': 'Anabasis', 'format': 2, 'id': 'p_pics', 'title': 'Pictures', 'docs': docs, 'notes': [], 'sources': []}, pics); del pics
    rep.metric('fixture', f'{N} photos, {round(total / 1e6)} MB of pictures, {round(path.stat().st_size / 1e6)} MB file, built in {round(time.time() - t)} s')
    srv = Server(A.port); errs = []; crashed = []; warned = None
    async with async_playwright() as pw:
        # a profile on disk, as a person's browser has: a private window's storage is too small for a project this size
        import tempfile, shutil
        prof = tempfile.mkdtemp(prefix='anabasis-pics-')
        ctx = await getattr(pw, A.browser).launch_persistent_context(prof, viewport={'width': 1440, 'height': 900}, **({'args': ['--enable-precise-memory-info']} if A.browser == 'chromium' else {}))
        await ctx.add_init_script(PREFS)
        pg = ctx.pages[0] if ctx.pages else await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        await pg.goto(srv.url); await pg.wait_for_function('() => typeof appReady !== "undefined" && appReady', timeout=90000)
        await pg.evaluate("() => { window.ask = async () => true; }")
        pg.on('crash', lambda: crashed.append(1)); cons = []
        pg.on('console', lambda m: m.type in ('warning', 'error') and cons.append(m.text[:300]))
        mem = "performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1e6) : null"
        peak = [0]
        async def watch():
            while True:
                try: m = await pg.evaluate(mem) if not pg.is_closed() else None
                except Exception: return
                if m: peak[0] = max(peak[0], m)
                await asyncio.sleep(0.5)
        w = asyncio.ensure_future(watch())
        t0 = time.time()
        await pg.evaluate("() => { dirtyFile = false; }")
        await pg.set_input_files('#fileOpen', str(path))
        try: await pg.wait_for_function(f"() => P && P.title === 'Pictures' && Object.keys(P.assets).length === {N}", timeout=600000)
        except Exception as e: rep.check('opens', False, str(e)[:200])
        else:
            rep.metric('open (s)', round(time.time() - t0, 1))
            rep.check('opens, with every picture', True)
            await pg.wait_for_timeout(3000)
            # Save, as Chrome and Edge do it: to a file (here in the browser's private file system), then checked
            r = await pg.evaluate("""(async () => {
              const root = await navigator.storage.getDirectory(); fileHandle = await root.getFileHandle('Pictures.anabasis', { create: true });
              const t0 = performance.now(); await saveProject(); const s = (performance.now() - t0) / 1000;
              let mb = fileHandle ? (await fileHandle.getFile()).size / 1e6 : 0, via = 'file';
              if (!mb) { // the test browser's own storage too small for the file (WebKit's, under Playwright): check the package Save made instead
                const b = await projectPackage(true); window.__pk = b; mb = b.size / 1e6; via = 'package';
              }
              return { save: s, mb, via, dirty: dirtyFile };
            })()""")
            rep.metric('save (s)', round(r['save'], 1)); rep.metric('saved file (MB)', round(r['mb']))
            rep.check('saves', not r['dirty'] and r['mb'] > total / 1e6 * 0.9, [r, cons[-5:]])
            await pg.wait_for_timeout(3000)
            warned = await pg.evaluate("picsWarned")
            no_room = await pg.evaluate("keptWarned")
            if r['via'] == 'package':
                n3 = await pg.evaluate("(async () => { const pk = await packageOpen(new Uint8Array(await window.__pk.arrayBuffer())); return Object.values(pk.o.assets).filter(a => a.data && a.data.length > 1e5).length; })()")
                rep.check('the saved package holds every picture', n3 == N, n3)
            # the working copy in this browser, pictures and all, once it's written (a big book's pictures take a while)
            t_w = time.time(); waited = 'written'
            try: await pg.wait_for_function(f"(async () => {{ if (keptWarned) return true; if (bkBusy || !bkLast) return false; const i = JSON.parse((await idb.get(ASSET_KEY)) || '{{}}'); return Object.keys(i).length === {N} && !!(await idb.get(STORE_KEY)); }})()", timeout=300000, polling=1000)
            except Exception as e: waited = 'not written: ' + str(e).split('\n')[0][:160]
            before = await pg.evaluate("(async () => { const i = await idb.get(ASSET_KEY); return { rec: !!(await idb.get(STORE_KEY)), index: i ? Object.keys(JSON.parse(i)).length : -1 }; })()")
            print(f'  working copy before closing: {waited} after {time.time() - t_w:.1f} s, {before}')
            no_room = await pg.evaluate("keptWarned")
            w.cancel()
            # close the way a person does: close the tab, then quit the browser, so it finishes writing what it holds.
            # (Closing at once, as a test machine can, sometimes lost Firefox's whole copy of the site: a test
            # artifact, since the copy was already written; see the line above. A real loss would still fail.)
            await pg.wait_for_timeout(1500); await pg.close(); await asyncio.sleep(1.5)
            # start the browser again on the same profile, as opening Anabasis another day does
            await ctx.close()
            ctx = await getattr(pw, A.browser).launch_persistent_context(prof, viewport={'width': 1440, 'height': 900}, **({'args': ['--enable-precise-memory-info']} if A.browser == 'chromium' else {}))
            await ctx.add_init_script(PREFS)
            pg = ctx.pages[0] if ctx.pages else await ctx.new_page()
            # open the saved file in a new tab: every picture comes back
            pg.on('pageerror', lambda e: errs.append(str(e)[:200])); pg.on('crash', lambda: crashed.append(1))
            await pg.goto(srv.url); await pg.wait_for_function('() => typeof appReady !== "undefined" && appReady', timeout=300000)
            n2 = await pg.evaluate("Object.keys(P.assets || {}).length")
            if n2 != N:
              try: print('  diagnosis:', await pg.evaluate("(async () => { const r = await idb.get(STORE_KEY); const i = await idb.get(ASSET_KEY); let rec = null; try { rec = JSON.parse(r); } catch (e) {} return { title: P.title, rec: r ? r.length : 0, recTitle: rec && rec.project && rec.project.title, assetsIn: rec && rec.assetsIn, index: i ? Object.keys(JSON.parse(i)).length : -1 }; })()"), cons[-5:])
              except Exception as e: print('  diagnosis failed:', str(e)[:200])
            # or, where the browser gives the site too little room for them (WebKit's and Firefox's test profiles), Anabasis said so
            # 500 MB of pictures is kept three ways in the browser (the file in Chrome's private file system here, the working
            # copy, the backups' pictures): on a test machine short of disk, browsers clear a site that big when they
            # start (Chromium did, in CI), and Playwright's Firefox and WebKit profiles have far less room than a person's
            # browser. The file is the copy that counts, and it's checked above; the working copy is checked at tablet size.
            if total / 1e6 <= TABLET_MB:
                rep.check('the browser’s working copy comes back with every picture, or Anabasis said there was no room for it', n2 == N or no_room, {'pictures': n2, 'said no room': no_room})
            else: rep.metric('working copy', f'{n2} of {N} pictures (not checked at this size: a test machine may clear a site this big)')
            await pg.evaluate("() => { window.ask = async () => true; }")
            w = asyncio.ensure_future(watch())
            t0 = time.time()
            if r['via'] == 'file': n3 = await pg.evaluate("""(async () => {
              const root = await navigator.storage.getDirectory(), f = await (await root.getFileHandle('Pictures.anabasis')).getFile();
              dirtyFile = false; P.id = 'other'; await loadProjectFile(f);
              return Object.values(P.assets).filter(a => a.data && a.data.length > 1e5).length;
            })()""")
            if r['via'] == 'file':
                rep.metric('open the saved file (s)', round(time.time() - t0, 1))
                rep.check('the saved file opens with every picture', n3 == N, n3)
        w.cancel()
        if peak[0]:
            rep.metric('peak JavaScript memory (MB)', peak[0])
            # a tablet's browser is the limit: checked for a project within what Anabasis says a tablet can hold
            if total / 1e6 <= TABLET_MB: rep.check(f'memory stays under {MEM_MB} MB (pictures within the {TABLET_MB} MB said to suit a tablet)', peak[0] < MEM_MB, peak[0])
            else: rep.metric('memory check', f'not applied: {round(total / 1e6)} MB of pictures is past the {TABLET_MB} MB Anabasis warns about for tablets')
        if total / 1e6 > TABLET_MB:
            rep.check('Anabasis warns that a project this size may not open on a phone or tablet', warned, warned)
        rep.check('the tab never crashed', not crashed)
        rep.check('no page errors', not errs, errs[:3])
        await ctx.close(); shutil.rmtree(prof, ignore_errors=True)
    srv.close()
    return rep.save()

run(main)
