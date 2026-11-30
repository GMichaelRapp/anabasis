"""3.0 long books and big pictures (from the stress tests): the working copy keeps each chapter's words and each
picture apart, writes only what changed, and comes back whole in a new tab; locking removes those plain pieces;
backups keep each picture once; a package holds its pictures as files (read by Python too); a picture damaged in the
file is reported; readable copies are kept per chapter until it changes; lookups give up with a plain message; a
failed check keeps what the last one found."""
import asyncio, base64, io, json, sys, tempfile, zipfile
from pathlib import Path
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import HTTP, ROOT
from playwright.async_api import async_playwright
sys.path.insert(0, str(ROOT / 'tests')); from projfile import load_project

PNG = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAYAAABytg0kAAAAFElEQVR4nGP8z8DwnwEJMDGgAQAqnwID4i3m2gAAAABJRU5ErkJggg=='


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    url = HTTP + 'anabasis.html'
    import shutil; shutil.copy(ROOT / 'dist' / 'anabasis.html', Path(_os.environ.get('ANABASIS_OUT', ROOT / 'tests' / 'out')) / 'anabasis.html')
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1300, 'height': 860})
        await ctx.add_init_script("try { if (!localStorage.getItem('commonplace.prefs')) localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '99.0.0', movedSeen: true })); } catch (e) {}")
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        await pg.goto(url); await pg.wait_for_function('() => typeof appReady !== "undefined" && appReady', timeout=60000)
        await pg.evaluate("() => { window.ask = async () => true; }")

        # ---- the working copy, in pieces
        r = await pg.evaluate(f"""(async () => {{
          P.docs = [Object.assign(newDoc('One', '<p>First chapter.</p><figure class="fig" contenteditable="false"><img data-asset="ia" alt="A"><figcaption>A</figcaption></figure>'), {{ id: 'da' }}), Object.assign(newDoc('Two', '<p>Second chapter.</p>'), {{ id: 'db' }})];
          P.assets = {{ ia: {{ name: 'a.png', type: 'image/png', data: '{PNG}', w: 2, h: 2 }} }}; openDoc('da', true); markDirty(); await persistLocal();
          const rec = JSON.parse(await idb.get(STORE_KEY)), w = [];
          const orig = idb.set; idb.set = async (k, v) => {{ w.push(k); return orig(k, v); }};
          P.docs[1].html = '<p>Second chapter, changed.</p>'; markDirty(); await persistLocal(); idb.set = orig;
          return {{ inRec: JSON.stringify(rec).includes('First chapter') || JSON.stringify(rec).includes('iVBOR'), htmlIn: rec.htmlIn, assetsIn: rec.assetsIn, wrote: w }};
        }})()""")
        check('the working copy record holds neither the words nor the pictures', not r['inRec'] and r['htmlIn'] and r['assetsIn'], r)
        mine = [k for k in r['wrote'] if not k.startswith(('bk:', 'bkl:', 'bka:', 'pix:'))]  # the session's first backup may come along
        check('…and a change writes only that chapter and the record', sorted(mine) == sorted(['commonplace.project.v1', 'commonplace.project.v1:doc:db']), r['wrote'])
        pg2 = await ctx.new_page(); await pg.close(); pg = pg2; pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        await pg.goto(url); await pg.wait_for_function('() => typeof appReady !== "undefined" && appReady', timeout=60000)
        await pg.evaluate("() => { window.ask = async () => true; }")
        r = await pg.evaluate("({ two: (P.docs.find(d => d.id === 'db') || {}).html, pic: (P.assets.ia || {}).data })")
        check('a new tab puts the working copy back together, words and pictures', r['two'] == '<p>Second chapter, changed.</p>' and r['pic'] == PNG, r)
        r = await pg.evaluate("""(async () => { LOCK = await newLock('correct horse battery'); markDirty(); await persistLocal();
          const doc = await idb.get(DOC_KEY + ':da'), pic = await idb.get(ASSET_KEY + ':ia'), rec = await idb.get(STORE_KEY);
          const out = { doc, pic, sealed: rec.includes('"encrypted"') && !rec.includes('First chapter') }; LOCK = null; return out; })()""")
        check('locking removes the plain pieces: the working copy is one sealed record', not r['doc'] and not r['pic'] and r['sealed'], r)
        await pg.evaluate("(async () => { markDirty(); await persistLocal(); })()")

        # ---- backups keep each picture once
        r = await pg.evaluate("""(async () => { await bkTake(); await bkTake(); const l = await bkList(); const t = await idb.get(BKD(l[0].id));
          const back = await bkText(l[0].id); return { n: l.length, keys: l.map(x => x.assets), inline: t.includes('iVBOR'), restored: back.includes('iVBOR') }; })()""")
        check('a backup names its pictures, kept once for every backup that has them', r['n'] >= 2 and r['keys'][0] == r['keys'][1] and len(r['keys'][0]) == 1 and not r['inline'], r)
        check('…and a restored backup has them back', r['restored'], r)

        # ---- the package: pictures as files, read by Python too; a damaged one reported
        b64 = await pg.evaluate("(async () => bytesToB64(new Uint8Array(await projectPackage())))()")
        raw = base64.b64decode(b64)
        with tempfile.NamedTemporaryFile(suffix='.anabasis', delete=False) as f: f.write(raw); path = f.name
        o = load_project(path)
        check('Python reads the package, its picture from its own file', o['assets']['ia']['data'] == PNG and o['docs'][1]['html'] == '<p>Second chapter, changed.</p>', o['assets'].get('ia', {}).get('data', '')[:40])
        z = zipfile.ZipFile(io.BytesIO(raw)); out = io.BytesIO()
        with zipfile.ZipFile(out, 'w') as z2:
            for n in z.namelist(): z2.writestr(n, z.read(n)[:-3] + b'xyz' if n.startswith('pictures/') else z.read(n))
        r = await pg.evaluate("""(async b => { dirtyFile = false; P.id = 'x'; await loadProjectFile(new File([b64ToBytes(b)], 'Damaged.anabasis')); await new Promise(r => setTimeout(r, 2700));
          return { pic: !!(P.assets.ia && P.assets.ia.data), toast: $('#toast').textContent, words: P.docs.map(d => d.html).join('') }; })""", base64.b64encode(out.getvalue()).decode())
        check('a picture damaged in the file is left out and said so; the words still open', not r['pic'] and 'damaged' in r['toast'] and 'changed' in r['words'], r)

        # ---- readable copies: made once, kept until the chapter changes
        r = await pg.evaluate("""(async () => { let n = 0; const ex = exportMarkdown; exportMarkdown = d => { n++; return ex(d); };
          await projectPackage(); const a = n; await projectPackage(); const b = n; P.docs[0].html += '<p>More.</p>'; await projectPackage(); const c = n; exportMarkdown = ex; return [a, b, c]; })()""")
        check('readable copies are made once and kept until their chapter changes', r[1] == r[0] and r[2] == r[1] + 1, r)

        # ---- lookups and checks when the network won't answer
        await ctx.route('https://api.crossref.org/**', lambda rt: None)
        r = await pg.evaluate("(async () => { const t = performance.now(); try { await netFetch('https://api.crossref.org/works/10.1/x', { wait: 1500 }); return 'ok'; } catch (e) { return [e.message, Math.round(performance.now() - t)]; } })()")
        check('a lookup with no answer gives up with a plain message', r != 'ok' and 'No answer from api.crossref.org' in r[0] and r[1] < 4000, r)
        await ctx.unroute('https://api.crossref.org/**')
        await ctx.route('https://api.crossref.org/**', lambda rt: rt.abort())
        r = await pg.evaluate("""(async () => { P.sources = [{ id: 'sr', created: nowISO(), csl: { type: 'article-journal', title: 'T', DOI: '10.1/x' }, rc: { at: '2026-01-01', notices: [{ type: 'retraction', doi: '10.1/r', date: '2025' }] } }];
          openRetractions(); $('#rcRun').click(); await new Promise(r => { const t = setInterval(() => { if (!rcBusy) { clearInterval(t); r(); } }, 100); }); $('#rcDlg').close();
          return { kept: rcWorst(P.sources[0]), err: P.sources[0].rc.err }; })()""")
        check('a retraction check that can’t get through keeps the retraction found before', r['kept'] == 'retraction' and r['err'] == 1, r)
        check('no page errors', not errs, errs[:3])
        await b.close()
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
