"""3.0 Projects: every project opened in this browser on one page (from Project home and the palette), with search
across all of them through a small index each project keeps; a locked project keeps no index and is never searched;
results open the right project and go to the document, note or source; removing a project from the list deletes its
index and leaves the file alone; titles and text from other projects are shown as text."""
import asyncio, json
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from playwright.async_api import async_playwright

OTHER = {'pid': 'pOther', 'title': 'The <img src=x onerror=window.__x=1> Harbor Book', 'kind': 'book', 'at': '2026-11-20T10:00:00Z', 'words': 41000, 'counts': [12, 80, 30],
         'docs': [{'id': 'dH1', 't': 'Chapter 3: The quay', 'x': 'The cranes stood idle while the dockers waited for the strike to end.'}],
         'notes': [{'id': 'nH1', 't': 'Interview with Sam Ortiz', 'x': 'He remembered the strike as a turning point.'}],
         'sources': [{'id': 'sH1', 't': 'Ortiz · 1998 · Strike at the Harbor'}]}


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1440, 'height': 900})
        await ctx.add_init_script("localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: true, toured: true, seenVersion: '9.9.9' }))")
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        await pg.goto(URL); await pg.wait_for_timeout(1500)
        await pg.evaluate("""o => (async () => {
          P.title = 'The Proxy Wars'; editor.insertAdjacentHTML('beforeend', '<p>The strike at the harbor changed the war.</p>'); onEdit();
          await idb.set('recent', [{ pid: o.pid, title: o.title, name: 'harbor.anabasis', kind: 'book', opened: '2026-11-20T10:00:00Z' }, { pid: 'pLocked', title: '🔒 Locked project', name: 'secret.anabasis', kind: '', opened: '2026-11-10T10:00:00Z' }]);
          await idb.set('pix:' + o.pid, o); await idb.set('pix:pLocked', null); })()""", OTHER)
        check('Project home has a Projects button', await pg.evaluate("!!$('#hmProjects')"))
        await pg.click('#hmProjects'); await pg.wait_for_timeout(600)
        r = await pg.evaluate("() => ({ open: $('#prjDlg').open, h: $('#prjDlg h3').textContent, cards: $$('#prjBody .prj-card').map(c => c.querySelector('b').textContent), cur: $('#prjBody .prj-card.cur b')?.textContent, note: $('#prjNote').textContent, x: window.__x || 0, imgs: $$('#prjBody img').length })")
        check('Your projects lists every project opened in this browser, this one marked', r['open'] and r['h'] == 'Your projects' and r['cur'] == 'The Proxy Wars' and len(r['cards']) == 3, r)
        check('…with a project’s words and counts from its index', await pg.evaluate("() => $$('#prjBody .prj-card').some(c => /41,000 words · 12 docs · 80 notes · 30 sources/.test(c.textContent))"))
        check('…titles from other projects shown as text', '<img src=x' in ' '.join(r['cards']) and not r['x'] and r['imgs'] == 0, r)
        check('…and says a locked project can’t be searched', 'can’t be searched' in r['note'] and 'locked projects keep nothing readable here' in r['note'], r['note'])

        await pg.fill('#prjQ', 'strike'); await pg.wait_for_timeout(500)
        r = await pg.evaluate("() => ({ sum: $('#prjBody p')?.textContent, groups: $$('#prjBody .prj-hits section h5').map(h => h.textContent), hits: $$('#prjBody .prj-hit').map(h => h.querySelector('.k').textContent + ':' + h.querySelector('b').textContent), marks: $$('#prjBody mark').length })")
        check('search finds words in every project', any('Harbor Book' in g for g in r['groups']) and any('The Proxy Wars' in g for g in r['groups']), r)
        check('…in documents, notes and sources', 'Document:Chapter 3: The quay' in r['hits'] and 'Note:Interview with Sam Ortiz' in r['hits'] and 'Source:Ortiz · 1998 · Strike at the Harbor' in r['hits'], r['hits'])
        check('…with the match marked', r['marks'] >= 3, r)
        await pg.fill('#prjQ', 'secretword'); await pg.wait_for_timeout(400)
        check('…and says when there’s nothing', 'Nothing found' in await pg.inner_text('#prjBody'))

        # opening a hit in another project
        await pg.evaluate("() => { window.__rec = []; openRecent = async i => { window.__rec.push(i); }; }")
        await pg.fill('#prjQ', 'cranes'); await pg.wait_for_timeout(400)
        await pg.click('#prjBody .prj-hit'); await pg.wait_for_timeout(300)
        check('a match in another project opens that project', await pg.evaluate("window.__rec") == [0])
        # a hit in this one goes to the document and finds the words
        await pg.evaluate("() => openProjects()"); await pg.fill('#prjQ', 'harbor changed'); await pg.wait_for_timeout(400)
        await pg.click('#prjBody .prj-hit'); await pg.wait_for_timeout(500)
        r = await pg.evaluate("() => ({ dlg: $('#prjDlg').open, home: homeOn, find: $('#findQ') ? $('#findQ').value : '' })")
        check('a match in this project goes to the document and finds the words', not r['dlg'] and not r['home'] and r['find'] == 'harbor changed', r)

        # a locked project keeps no index
        r = await pg.evaluate("""async () => { LOCK = await newLock('correct horse battery');
          await prjIndex(true); const ix = await idb.get('pix:' + P.id); LOCK = null; return ix; }""")
        check('locking a project deletes its index', r is None, r)
        await pg.evaluate("() => prjIndex(true)")

        # remove from the list
        await pg.evaluate("() => openProjects()"); await pg.wait_for_timeout(400)
        await pg.click('#prjBody .prj-card:not(.cur) .prj-x >> nth=0'); await pg.wait_for_timeout(200); await pg.click('#askOk'); await pg.wait_for_timeout(400)
        r = await pg.evaluate("async () => ({ rec: (await recentList()).map(r => r.pid), ix: await idb.get('pix:pOther'), cards: $$('#prjBody .prj-card').length })")
        check('Remove takes a project off the list and deletes its index', 'pOther' not in r['rec'] and r['ix'] is None and r['cards'] == 2, r)
        check('it’s in the command palette', await pg.evaluate("COMMANDS.some(c => /^Projects:/.test(c[0]))"))
        # 3.0.1: what's searched reads as the page does: no footnote numbers or citations run into the words around them
        r = await pg.evaluate("""(async () => { P.docs[0].html = '<h2>Living off the land</h2><p>The column carried it.<span class="fn" data-fn="f1">A note.</span> Then it ate.</p><h2>Who decided</h2><p>The generals.</p>'; openDoc(P.docs[0].id, true);
          await prjIndex(true); const ix = await idb.get(PIX(P.id)); return ix.docs.find(d => d.id === P.docs[0].id).x; })()""")
        check('a project’s searched text leaves out footnotes and keeps headings apart from the text', 'carried it. Then it ate.' in r and 'land The column' in r and 'A note' not in r, r)
        await b.close()
    check('no page errors', not errs, errs[:3])
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
