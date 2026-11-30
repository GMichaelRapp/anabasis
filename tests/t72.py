"""3.0 alpha, ease of use (part 2): tables (column alignment, merging and splitting cells, sorting, looks, a note under
the table) and captions (labels with their own numbers, above or below, numbering by chapter) in the editor,
cross-references, lists of figures and Word; and writing patterns (hours, sessions, pace) recorded and shown."""
import asyncio, json, re, sys, zipfile
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL, OUT
from playwright.async_api import async_playwright

TABLE = ('<h1>Fleet</h1><p>Intro.</p>'
         '<figure class="tbl"><figcaption>Ships in service</figcaption><table><thead><tr><th>Navy</th><th>Ships</th><th>Change</th></tr></thead>'
         '<tbody><tr><td>Delta</td><td>1,200</td><td>3%</td></tr><tr><td>Alpha</td><td>95</td><td>-2%</td></tr><tr><td>Charlie</td><td>310</td><td>(4%)</td></tr><tr><td>Bravo</td><td>8</td><td>0%</td></tr></tbody></table></figure>'
         '<figure class="fig"><img alt="a"><figcaption>The route north</figcaption></figure>'
         '<figure class="fig" data-label="Map"><img alt="b"><figcaption>Armenia</figcaption></figure>'
         '<figure class="fig"><img alt="c"><figcaption>The ridge</figcaption></figure>'
         '<p>See <span class="xref" contenteditable="false" data-ref="" data-form="full">Figure 2</span>.</p>')


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1440, 'height': 900}, accept_downloads=True)
        await ctx.add_init_script("delete window.showSaveFilePicker; localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '99.0.0', alphaSeen: '3.0.0-alpha.1' }))")
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:300])); pg.on('console', lambda m: errs.append('console: ' + m.text[:200]) if m.type == 'error' else None)
        await pg.goto(URL); await pg.wait_for_timeout(1500)
        await pg.evaluate("h => { addDoc(newDoc('Fleet', h)); prepFigureDom(editor); renumberFigures(); syncEditor(); }", TABLE)
        cell = "((r, c) => { const t = editor.querySelector('table'), cell = t.rows[r].cells[c]; const rg = document.createRange(); rg.selectNodeContents(cell); rg.collapse(true); getSelection().removeAllRanges(); getSelection().addRange(rg); return cell; })"
        async def more(r, c, m, v=None):
            await pg.evaluate(f"([r, c, m, v]) => {{ const x = {cell}(r, c); tblDo(x, m, v); }}", [r, c, m, v]); await pg.wait_for_timeout(80)
        rows = "[...editor.querySelector('table').rows].map(tr => [...tr.cells].map(c => c.textContent))"

        # ---- the More menu
        await pg.evaluate(f"{cell}(1, 1)"); await pg.wait_for_timeout(150)
        await pg.click('#tblBar [data-t=more]'); await pg.wait_for_timeout(150)
        r = await pg.evaluate("$$('.tbl-more [data-m]').map(b => b.dataset.m + (b.dataset.v ? ':' + b.dataset.v : ''))")
        check('the table bar’s More menu: align, sort, merge, looks, note, caption, label, numbering', all(x in r for x in ['align:right', 'sort:asc', 'mright', 'mdown', 'style:tb-lines', 'note', 'capos', 'lab:Exhibit', 'bych']), r)
        await pg.evaluate("closePop()")

        # ---- sorting: numbers as numbers, the header stays
        await more(1, 1, 'sort', 'desc')
        check('sorting a column of numbers sorts by value, header kept', await pg.evaluate(rows) == [['Navy', 'Ships', 'Change'], ['Delta', '1,200', '3%'], ['Charlie', '310', '(4%)'], ['Alpha', '95', '-2%'], ['Bravo', '8', '0%']], await pg.evaluate(rows))
        await more(1, 2, 'sort', 'asc')
        check('…percentages and (negatives) too', [x[2] for x in (await pg.evaluate(rows))[1:]] == ['(4%)', '-2%', '0%', '3%'], await pg.evaluate(rows))
        await more(1, 0, 'sort', 'asc')
        check('…and names alphabetically', [x[0] for x in (await pg.evaluate(rows))[1:]] == ['Alpha', 'Bravo', 'Charlie', 'Delta'])

        # ---- alignment
        await more(2, 1, 'align', 'right')
        r = await pg.evaluate("[...editor.querySelector('table').rows].map(tr => tr.cells[1].style.textAlign)")
        check('aligning a column sets every cell in it, header included', r == ['right'] * 5, r)

        # ---- merge and split
        await more(1, 1, 'mright')
        r = await pg.evaluate("(() => { const c = editor.querySelector('table').rows[1].cells[1]; return { span: c.colSpan, n: editor.querySelector('table').rows[1].cells.length, t: c.innerText }; })()")
        check('merge right joins two cells and their text', r['span'] == 2 and r['n'] == 2 and '95' in r['t'] and '-2%' in r['t'], r)
        await pg.evaluate(f"{cell}(2, 0)"); await pg.evaluate("tableOp('col')"); await pg.wait_for_timeout(100)
        check('adding a column to a table with merged cells asks you to split first', 'Split them first' in await pg.inner_text('#toast'))
        await more(2, 0, 'mdown')
        r = await pg.evaluate("(() => { const t = editor.querySelector('table'); return { span: t.rows[2].cells[0].rowSpan, row3: t.rows[3].cells.length }; })()")
        check('merge down spans two rows', r == {'span': 2, 'row3': 2}, r)
        await more(1, 1, 'split'); await more(2, 0, 'split')
        r = await pg.evaluate("(() => { const t = editor.querySelector('table'); return { cells: [...t.rows].map(tr => tr.cells.length), spans: [...t.querySelectorAll('td,th')].filter(c => c.colSpan > 1 || c.rowSpan > 1).length }; })()")
        check('splitting gives every row its cells back', r == {'cells': [3, 3, 3, 3, 3], 'spans': 0}, r)

        # ---- looks and the note
        await more(1, 0, 'style', 'tb-lines')
        r = await pg.evaluate("(() => { const t = editor.querySelector('table'), td = t.rows[1].cells[0]; return { cls: t.className, border: getComputedStyle(td).borderLeftStyle, top: getComputedStyle(t).borderTopStyle }; })()")
        check('the Lines look: rules above and below, no grid', r == {'cls': 'tb-lines', 'border': 'none', 'top': 'solid'}, r)
        await more(1, 0, 'note')
        await pg.keyboard.type('Figures for 2025. Source: annual reports.'); await pg.wait_for_timeout(100)
        check('a note goes under the table, inside its figure', await pg.evaluate("(() => { const n = editor.querySelector('figure.tbl > p.tbl-note'); return !!n && n.textContent.startsWith('Note.') && n.textContent.includes('annual reports'); })()"))

        # ---- captions: labels, their own numbers, above or below
        r = await pg.evaluate("$$('#editor figcaption').map(c => c.getAttribute('data-cp-n'))")
        check('a Map is numbered on its own: Figure 1, Map 1, Figure 2', r == ['Table 1.', 'Figure 1.', 'Map 1.', 'Figure 2.'], r)
        await pg.evaluate("(() => { const f = editor.querySelector('figure.tbl'); f.setAttribute('data-label', 'Exhibit'); const g = $$('#editor figure.fig')[0]; g.setAttribute('data-label', 'Exhibit'); renumberFigures(); })()")
        r = await pg.evaluate("$$('#editor figcaption').map(c => c.getAttribute('data-cp-n'))")
        check('Exhibit is one sequence for tables and figures alike', r == ['Exhibit 1.', 'Exhibit 2.', 'Map 1.', 'Figure 1.'], r)
        await pg.evaluate("(() => { const f = editor.querySelector('figure.tbl'); f.removeAttribute('data-label'); const g = $$('#editor figure.fig')[0]; g.removeAttribute('data-label'); renumberFigures(); })()")
        await pg.evaluate("figCapMove(editor.querySelector('figure.tbl'))")
        check('a table’s caption can go below it', await pg.evaluate("editor.querySelector('figure.tbl').lastElementChild.nodeName === 'FIGCAPTION'"))
        # cross-reference to the last figure
        await pg.evaluate("""(() => { const g = $$('#editor figure.fig')[2]; g.setAttribute('data-xid', 'x-ridge'); editor.querySelector('.xref').setAttribute('data-ref', 'x-ridge'); syncEditor(); refreshXrefs(); })()""")
        check('a cross-reference names the figure by its label and number', await pg.evaluate("editor.querySelector('.xref').textContent") == 'Figure 2')
        # by chapter
        await pg.evaluate("figByChapter(true)"); await pg.wait_for_timeout(100)
        ch = await pg.evaluate("xrChapterNo(curDocId)")
        r = await pg.evaluate("({ caps: $$('#editor figcaption').map(c => c.getAttribute('data-cp-n')), xref: editor.querySelector('.xref').textContent })")
        check('numbering by chapter: Figure 2.2, everywhere at once', r['caps'] == [f'Table {ch}.1.', f'Figure {ch}.1.', f'Map {ch}.1.', f'Figure {ch}.2.'] and r['xref'] == f'Figure {ch}.2', (ch, r))
        lof = await pg.evaluate("navEntries(editor, 'fig').map(e => e.label)")
        check('…in the list of figures too', lof == [f'Figure {ch}.1.', f'Map {ch}.1.', f'Figure {ch}.2.'], lof)
        x = await pg.evaluate("buildExport(curDoc(), 'html').body")
        check('…and in exports', f'<span class="fig-n">Map {ch}.1.</span>' in x and f'<span class="fig-n">Table {ch}.1.</span>' in x, re.findall(r'<span class="fig-n">[^<]*</span>', x))
        # Word
        async with pg.expect_download() as d: await pg.evaluate("exportDocx(curDoc())")
        p = OUT + '/t72.docx'; await (await d.value).save_as(p)
        dx = zipfile.ZipFile(p).read('word/document.xml').decode()
        tbl_i, cap_i, note_i = dx.find('<w:tbl>'), dx.find(f'Table {ch}.1.'), dx.find('annual reports')
        check('Word: the table note follows the table, then the caption below it', 0 < tbl_i < note_i < cap_i, (tbl_i, note_i, cap_i))
        check('Word: the Lines look has no grid inside, and alignment comes along', 'w:insideV w:val="none"' in dx and 'w:jc w:val="right"' in dx)
        await pg.evaluate("figByChapter(false)")
        r = await pg.evaluate("(() => { const o = JSON.parse(projectJSON()); o.figByChapter = 'yes'; return 'figByChapter' in normalize(o); })()")
        check('a crafted file can’t set numbering to anything but on', not r)

        # ---- writing patterns
        r = await pg.evaluate("""(() => {
          P.stats.hours = {}; P.stats.sess = []; const k = todayKey();
          trackPattern(k, 120); const s = P.stats.sess[0]; s.s = new Date(Date.now() - 25 * 60000).toISOString();
          trackPattern(k, 80);
          return { h: P.stats.hours[k].reduce((a, b) => a + b, 0), n: P.stats.sess.length, w: P.stats.sess[0].w };
        })()""")
        check('words are counted by the hour, and a burst of writing is one session', r == {'h': 200, 'n': 1, 'w': 200}, r)
        r = await pg.evaluate("""(() => { const S = P.stats.sess; S[0].e = new Date(Date.now() - 20 * 60000).toISOString(); trackPattern(todayKey(), 50); return S.length; })()""")
        check('…ten quiet minutes start a new one', r == 2, r)
        await pg.evaluate("""(() => { const H = P.stats.hours, k = todayKey(); H[k] = Array(24).fill(0); H[k][6] = 400; H[k][7] = 300; H[k][20] = 100;
          P.goal = { kind: 'book', target: 9000, deadline: '', started: '' }; const d = new Date(); for (let i = 0; i < 14; i++) { const x = new Date(d); x.setDate(d.getDate() - i); P.stats.days[todayKey(x)] = { a: 100, n: 100 }; } openRecord(); })()""")
        await pg.wait_for_timeout(200)
        t = await pg.inner_text('#recPattern')
        check('the record says when you write most', 'between 6 a.m. and 8 a.m.: 88%' in t, t[:300])
        check('…how long a session runs and your pace when typing', re.search(r'2 writing sessions in 30 days; a typical one lasts \d+ minutes', t) is not None and 'words an hour' in t, t[:400])
        check('…and when you’d reach the project’s target at this pace', 'At 100 words a day (your last two weeks), you’d reach 9,000 words around' in t, t)
        check('two charts: by hour and by day of the week', await pg.evaluate("$$('#recPattern svg').length") == 2 and await pg.evaluate("$$('#recPattern svg')[0].querySelectorAll('rect.hi').length") == 2)
        await pg.evaluate("$('#recDlg').close()")
        r = await pg.evaluate("""(() => { const o = JSON.parse(projectJSON()); o.stats.hours = { 'bad': [1], '2026-01-01': ['<x>', 5, -3] }; o.stats.sess = [{ s: 'never', e: 'x', w: 5 }, { s: '2026-01-01T10:00:00Z', e: '2026-01-01T10:30:00Z', w: '9', m: 2, junk: '<script>' }];
          const n = normalize(o).stats; return { h: Object.keys(n.hours), v: n.hours['2026-01-01'].slice(0, 3), s: n.sess }; })()""")
        check('crafted patterns in a file are kept to dates and numbers', r['h'] == ['2026-01-01'] and r['v'] == [0, 5, 0] and r['s'] == [{'s': '2026-01-01T10:00:00.000Z', 'e': '2026-01-01T10:30:00.000Z', 'w': 9, 'm': 2}], r)
        await b.close()
    check('no page errors', not errs, errs[:3])
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
