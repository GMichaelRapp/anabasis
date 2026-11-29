"""3.0 alpha, research tools: note text before or after the citation (Chicago and OSINT, through exports), the key to
research abbreviations, the research station, and connections (the notes graph)."""
import asyncio, json, re, sys
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from playwright.async_api import async_playwright


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1440, 'height': 900})
        await ctx.add_init_script("localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '99.0.0', alphaSeen: '3.0.0-alpha.1' }))")
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        await pg.goto(URL); await pg.wait_for_timeout(1500)
        await pg.evaluate("""() => {
          const s = addSource({ type: 'book', title: 'Anabasis', author: [{ family: 'Xenophon' }], translator: [{ family: 'Dakyns', given: 'H. G.' }], publisher: 'Macmillan', issued: { 'date-parts': [[1897]] } });
          window.SID = s.id;
          addDoc(newDoc('Notes test', '<h1>Notes test</h1><p>The army saw the sea.</p><p>Later they reached Trapezus.</p>'));
          const d = curDoc(); d.style = 'chicago-notes-bibliography'; $('#docStyle').value = d.style;
          const p = editor.querySelector('p'); const r = document.createRange(); r.selectNodeContents(p); r.collapse(false);
          getSelection().removeAllRanges(); getSelection().addRange(r); saveSelectionNow(); }""")

        # ---- your words before the citation
        await pg.click('#btnCite'); await pg.wait_for_timeout(300)
        check('the citation dialog offers where your note text goes', await pg.evaluate("!$('#citeNotePos').classList.contains('hidden') && $('#citeNotePos').value === 'after'"))
        await pg.click('#citePick li[data-id]:has-text("Anabasis")'); await pg.fill('#citeCluster .loc', 'IV.7')
        await pg.fill('#citeNote', 'On the route to the sea, see'); await pg.select_option('#citeNotePos', 'before'); await pg.wait_for_timeout(400)
        prev = await pg.inner_text('#citePreview')
        check('the preview puts your words first', re.search(r'On the route to the sea, see Xenophon, Anabasis', prev) is not None, prev[:160])
        await pg.click('#citeOk'); await pg.wait_for_timeout(600)
        await pg.evaluate("""() => { const p = editor.querySelectorAll('p')[1]; p.insertAdjacentHTML('beforeend', citeHTML([{ id: SID, locator: 'V.1', label: 'page' }], 'Dakyns disagrees', 'before') + citeHTML([{ id: SID, locator: 'V.2', label: 'page' }], 'Bury agrees.')); syncEditor(); renderRefs(true); }""")
        await pg.wait_for_timeout(500)
        notes = await pg.evaluate("[...document.querySelectorAll('#refs .note')].map(p => p.innerText)")
        check('Chicago: “see” runs straight into the citation', notes and re.search(r'^1\. On the route to the sea, see Xenophon, Anabasis, trans\. H\. G\. Dakyns \(Macmillan, 1897\), IV\.7\.', notes[0]) is not None, notes[:1])
        check('…a sentence of your own ends with a period, then the citation', len(notes) >= 3 and re.search(r'^2\. Dakyns disagrees\. Xenophon, Anabasis, V\.1\.', notes[1]) is not None, notes[1:2])
        check('…and after the citation still works as before', len(notes) >= 3 and re.search(r'^3\. Xenophon, Anabasis, V\.2\. Bury agrees\.', notes[2]) is not None, notes[2:3])
        check('the choice is kept on the marker and remembered for next time', await pg.evaluate("editor.querySelector('.cite').dataset.cnpos === 'before' && PREFS.cnPos === 'before'"))
        md = await pg.evaluate("exportMarkdown(curDoc())")
        check('Markdown export keeps the order', 'On the route to the sea, see Xenophon' in md)
        await pg.evaluate("curDoc().style = 'osint'; $('#docStyle').value = 'osint'; renderRefs(true)"); await pg.wait_for_timeout(400)
        notes = await pg.evaluate("[...document.querySelectorAll('#refs .note')].map(p => p.innerText)")
        check('OSINT style: your words before the citation too', notes and notes[0].startswith('1. On the route to the sea, see '), notes[:1])
        await pg.evaluate("curDoc().style = 'chicago-notes-bibliography'; $('#docStyle').value = curDoc().style; renderRefs(true)")
        r = await pg.evaluate("withCommentary('Xenophon, <i>Anabasis</i>.', 'See also', 'before') + ' | ' + withCommentary('', 'Only words', 'before')")
        check('…with no citation text, only your words', r == 'See also Xenophon, <i>Anabasis</i>. | Only words', r)

        # ---- the key to research abbreviations
        await pg.evaluate("(() => { const p = editor.querySelectorAll('p')[1]; const r = document.createRange(); r.selectNodeContents(p); r.collapse(false); getSelection().removeAllRanges(); getSelection().addRange(r); })()")
        await pg.click('#researchPane #btnAbbrKey', force=True) if await pg.locator('#btnAbbrKey').is_visible() else await pg.evaluate("openAbbrKey()")
        await pg.wait_for_timeout(200)
        n = await pg.evaluate("$$('#akRows tr').length")
        check('the key lists forty abbreviations, each with what it means and how to use it', n >= 40, n)
        await pg.fill('#akQ', 'compare'); await pg.wait_for_timeout(100)
        r = await pg.evaluate("$$('#akRows th b').map(b => b.textContent)")
        check('searching by meaning finds cf.', r == ['cf.'], r)
        await pg.click('#akRows [data-ak]'); await pg.wait_for_timeout(300)
        check('Insert puts it in the text at the cursor', await pg.evaluate("editor.querySelectorAll('p')[1].textContent.trim().endsWith('cf.')"))
        await pg.evaluate("openAbbrKey()"); await pg.fill('#akQ', 'sic'); await pg.click('#akRows [data-ak]'); await pg.wait_for_timeout(200)
        check('sic goes in in brackets', await pg.evaluate("editor.textContent.includes('[sic]')"))

        # ---- the research station
        await pg.evaluate("openStation()"); await pg.wait_for_timeout(200)
        r = await pg.evaluate("({ stages: $$('#stFlow .st-h b').map(b => b.textContent), here: $('#stFlow .st-here .st-h b')?.textContent, next: $('#stFlow .st-here .st-next')?.textContent, sum: $('#stSum').textContent })")
        check('six stages, from question to draft', r['stages'] == ['Question', 'Find', 'Read', 'Note', 'Argue', 'Draft'], r)
        check('…with where you are and the next step', r['here'] and r['next'] and r['next'].startswith('Next:') and r['here'].lower() in r['sum'], r)
        r = await pg.evaluate("""(() => { closeStation();
          plNewItem('', null, { type: 'question', title: 'Why did the march succeed?' });
          for (let i = 0; i < 4; i++) addSource({ type: 'book', title: 'Book ' + i, author: [{ family: 'Writer' + i }] });
          P.sources.forEach(s => { s.read = 'read'; });
          P.sources.forEach(s => { const n = newNote(); n.title = 'On ' + s.csl.title; n.body = 'Notes.'; n.sourceId = s.id; P.notes.push(n); });
          const d = stationData(); return d.st.map(x => [x.t, x.gap]); })()""")
        gaps = {k: g for k, g in r}
        check('the station moves on as the work does', not gaps['Question'] and not gaps['Find'] and not gaps['Read'], r)
        await pg.evaluate("openStation()"); await pg.click('#stFlow [data-st="3"]'); await pg.wait_for_timeout(200)
        check('a stage’s button takes you there', await pg.evaluate("!$('#stationDlg').open && $('[data-pane=notes]').classList.contains('on')"))

        # ---- connections
        await pg.evaluate("""(() => {
          const mk = (t, b, sid, tags) => { const n = newNote(); n.title = t; n.body = b; if (sid) n.sourceId = sid; n.tags = tags || []; P.notes.push(n); return n; };
          mk('The sea', 'They saw it from Mount Theches. See [[The march north]].', SID, ['coast']);
          mk('The march north', 'Through the mountains. Compare [[The sea]] and [[Kardouchoi]].', '', ['route']);
          mk('Kardouchoi', 'The hill people who harried the column.', '', ['route']);
          mk('Alone', 'Connected to nothing.');
        })()""")
        await pg.evaluate("openGraph()"); await pg.wait_for_timeout(400)
        r = await pg.evaluate("({ n: $$('#grSvg .gr-n').length, src: $$('#grSvg .gr-src').length, e: $$('#grSvg .gr-e').length, sum: $('#grSum').textContent, top: $$('#grTop li button').map(b => b.textContent) })")
        check('notes linked by [[titles]] and by their sources appear, sources as squares', r['n'] >= 7 and r['src'] >= 1 and r['e'] >= 6, r)
        check('…and it says how many notes connect to nothing', 'connect to nothing' in r['sum'] or 'connects to nothing' in r['sum'], r['sum'])
        check('the most connected are listed in words too', 'The march north' in r['top'], r['top'])
        e0 = r['e']
        await pg.click('#grTags'); await pg.wait_for_timeout(300)
        check('shared tags add links when you ask', await pg.evaluate("$$('#grSvg .gr-e.gr-tag').length") >= 1)
        await pg.click('#grSrc'); await pg.wait_for_timeout(300)
        check('…and sources can be hidden', await pg.evaluate("$$('#grSvg .gr-src').length") == 0)
        pos = await pg.evaluate("(() => { const g = graphData({ sources: true }), es = g.edges; graphLayout(g.nodes, es, 900, 600); return g.nodes.every(x => x.x >= 20 && x.x <= 880 && x.y >= 20 && x.y <= 580 && isFinite(x.x)); })()")
        check('every node lands inside the picture', pos)
        await pg.evaluate("$$('#grSvg .gr-n').find(g => g.textContent.startsWith('The march north'))?.dispatchEvent(new MouseEvent('click', { bubbles: true }))"); await pg.wait_for_timeout(300)
        check('clicking a note opens it', await pg.evaluate("!$('#graphDlg').open && panelState && panelState.kind === 'note'"))
        r = await pg.evaluate("""(() => { const t = performance.now(); for (let i = 0; i < 300; i++) { const n = newNote(); n.title = 'N' + i; n.body = '[[N' + ((i * 7) % 300) + ']] [[N' + ((i * 13) % 300) + ']]'; P.notes.push(n); } openGraph(); const ms = performance.now() - t; $('#graphDlg').close(); return ms; })()""")
        print('     300-note graph:', round(r), 'ms')
        check('a graph of 300 notes draws in under 3 seconds', r < 3000, round(r))
        await b.close()
    check('no page errors', not errs, errs[:3])
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
