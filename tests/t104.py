"""3.2 how a citation reads in an author-date style: in parentheses, in your sentence (narrative), the name only and the
page only, chosen in the citation dialog; APA, Chicago author-date and MLA forms; several sources in a sentence; APA's
named sections and "as cited in"; punctuation left alone for in-sentence citations and block quotations; footnote
styles unaffected but the choice kept; the reference list; saving, pasting, merging; Pandoc and LaTeX exports."""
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
        ctx = await b.new_context(viewport={'width': 1280, 'height': 900})
        await ctx.add_init_script("localStorage.setItem('commonplace.prefs',JSON.stringify({startHome:false,toured:true,seenVersion:'99.0.0'}))")
        pg = await ctx.new_page()
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
        await pg.goto(URL); await pg.wait_for_timeout(1500)
        ids = await pg.evaluate("""() => { const d = curDoc(); d.style = 'apa'; editor.innerHTML = '<p>Start here.</p>'; syncEditor(); renderRefs(true);
          const t = P.sources.find(s => /Tuchman/.test(JSON.stringify(s.csl.author))), m = P.sources.find(s => /Mumford/.test(JSON.stringify(s.csl.author))); return [t.id, m.id]; }""")
        T, M = ids

        async def insert(mode, sources, locs=None, at_end=True, label=None):
            await pg.evaluate("() => { const p = editor.lastElementChild; const r = document.createRange(); r.selectNodeContents(p); r.collapse(false); getSelection().removeAllRanges(); getSelection().addRange(r); editor.focus(); }")
            await pg.click('#btnCite'); await pg.wait_for_selector('#citeDlg[open]')
            for sid in sources: await pg.click(f'#citePick li[data-id="{sid}"]')
            for i, loc in enumerate(locs or []):
                if loc: await pg.locator('#citeCluster .loc').nth(i).fill(loc)
            if label: await pg.locator('#citeCluster select[data-k="label"]').nth(0).select_option(label)
            await pg.click(f'#citeModes input[value="{mode}"]', force=True); await pg.wait_for_timeout(250)
            prev = await pg.inner_text('#citePreview')
            await pg.click('#citeOk'); await pg.wait_for_timeout(500)
            return prev

        # ---- the dialog: four readings, with previews
        await pg.click('#btnCite'); await pg.wait_for_selector('#citeDlg[open]')
        r = await pg.evaluate("() => ({ shown: !$('#citeModes').classList.contains('hidden'), opts: $$('#citeModes label b').map(b => b.textContent), on: ($('#citeModes input:checked') || {}).value })")
        check('the citation dialog asks how the citation reads, starting in parentheses', r['shown'] and r['opts'] == ['In parentheses', 'In your sentence', 'Name only', 'Page only'] and r['on'] == '', r)
        await pg.click('#citeCancel')

        prev = await insert('', [T], ['45'])
        check('In parentheses: (Tuchman, 1962, p. 45)', prev.strip() == '(Tuchman, 1962, p. 45)', prev)
        prev = await insert('narrative', [T], [''])
        check('In your sentence: Tuchman (1962)', prev.strip() == 'Tuchman (1962)', prev)
        prev = await insert('loc', [T], ['45-47'])
        check('Page only: (pp. 45–47), plural and with an en dash', prev.strip() == '(pp. 45–47)', prev)
        prev = await insert('author', [T])
        check('Name only: Tuchman', prev.strip() == 'Tuchman', prev)
        prev = await insert('narrative', [M, T])
        check('two sources in a sentence read as prose: Mumford (2013) and Tuchman (1962)', prev.strip() == 'Mumford (2013) and Tuchman (1962)', prev)
        prev = await insert('loc', [T], ['5'], label='paragraph')
        check('Page only with a paragraph: (para. 5)', prev.strip() == '(para. 5)', prev)
        r = await pg.evaluate("() => { syncEditor(); renderRefs(true); return $$('#editor .cite').map(c => [c.dataset.mode || '', c.textContent.trim()]); }")
        check('in the document, each marker keeps its reading and shows it', r == [['', '(Tuchman, 1962, p. 45)'], ['narrative', 'Tuchman (1962)'], ['loc', '(pp. 45–47)'], ['author', 'Tuchman'], ['narrative', 'Mumford (2013) and Tuchman (1962)'], ['loc', '(para. 5)']], r)
        bib = await pg.inner_text('#refs')
        check('the reference list includes sources cited only in sentences', 'Tuchman, B. W. (1962)' in bib and 'Mumford, A. (2013)' in bib, bib[:300])

        # ---- editing a marker keeps and changes its reading
        await pg.evaluate("() => openCite($$('#editor .cite')[1])"); await pg.wait_for_selector('#citeDlg[open]')
        check('editing a citation opens on its reading', await pg.evaluate("() => $('#citeModes input:checked').value") == 'narrative')
        await pg.locator('#citeCluster .loc').nth(0).fill('12')
        await pg.click('#citeOk'); await pg.wait_for_timeout(400)
        check('…and a page added in the sentence form goes in its parentheses: Tuchman (1962, p. 12)', await pg.evaluate("() => $$('#editor .cite')[1].textContent.trim()") == 'Tuchman (1962, p. 12)')

        # ---- APA's named sections and secondary sources
        r = await pg.evaluate("""([t]) => [previewCluster('apa', [{ id: t, locator: 'Osteoarthritis', label: 'section' }]), previewCluster('apa', [{ id: t, locator: '3', label: 'section' }]),
          previewCluster('apa', [{ id: t, prefix: 'as cited in' }]), previewCluster('apa', [{ id: t, locator: 'Osteoarthritis', label: 'section' }], 'loc'), $$('#citePrefixes option').map(o => o.value).includes('as cited in')]""", [T])
        check('APA names a section: (Tuchman, 1962, Osteoarthritis section); a numbered one stays numbered', r[0] == '(Tuchman, 1962, Osteoarthritis section)' and 'Osteoarthritis' not in r[1] and '3' in r[1], r)
        check('“as cited in” is offered as a prefix and reads (as cited in Tuchman, 1962)', r[2] == '(as cited in Tuchman, 1962)' and r[4], r)
        check('…and Page only names the section too: (Osteoarthritis section)', r[3] == '(Osteoarthritis section)', r)

        # ---- other author-date styles
        r = await pg.evaluate("""([t, m]) => ['chicago-author-date', 'modern-language-association'].map(st => ['', 'narrative', 'author', 'loc'].map(md => previewCluster(st, [{ id: t, locator: '45', label: 'page' }], md)).concat([previewCluster(st, [{ id: m }], 'narrative')]))""", [T, M])
        check('Chicago author-date: (Tuchman 1962, 45) · Tuchman (1962, 45) · Tuchman · (45)', r[0][:4] == ['(Tuchman 1962, 45)', 'Tuchman (1962, 45)', 'Tuchman', '(45)'], r[0])
        check('MLA: (Tuchman 45) · the name alone in a sentence without a page · (45) with no “p.”', r[1][0] == '(Tuchman 45)' and r[1][3] == '(45)' and r[1][4] == 'Mumford' and 'ERROR' not in ' '.join(r[1]) and 'PRINTED' not in ' '.join(r[1]), r[1])

        # ---- punctuation
        r = await pg.evaluate("""([t]) => { const c = m => citeHTML([{ id: t }], '', '', m);
          editor.innerHTML = '<p>Hunger mattered. ' + c('narrative') + ' argued it shaped the route.</p><p>It shaped the route. ' + c('') + '</p><blockquote>Students often had difficulty using APA style. ' + c('loc').replace('data-items', 'data-x') + '</blockquote><blockquote>They failed to ask for help. ' + c('') + '</blockquote>';
          citePunct(editor, false); return [...editor.children].map(e => e.textContent); }""", [T])
        check('a citation in the sentence doesn’t pull the sentence’s full stop after it', r[0].startswith('Hunger mattered. [cite] argued'), r[0])
        check('a parenthetical still takes the full stop after it, as before', r[1].endswith('[cite].'), r[1])
        check('in a block quotation the citation stays after the last full stop (APA, MLA, Chicago)', r[3].endswith('help. [cite]'), r[3])

        # ---- footnote styles: not offered, but kept
        await pg.evaluate("""([t]) => { editor.innerHTML = '<p>As ' + citeHTML([{ id: t, locator: '45', label: 'page' }], '', '', 'narrative') + ' argued.</p>'; syncEditor(); const d = curDoc(); d.style = 'chicago-notes-bibliography'; renderRefs(true); }""", [T])
        await pg.evaluate("() => openCite($('#editor .cite'))"); await pg.wait_for_selector('#citeDlg[open]')
        r = await pg.evaluate("() => ({ hidden: $('#citeModes').classList.contains('hidden'), mark: $('#editor .cite').textContent.trim() })")
        check('a footnote style doesn’t offer the choice: the citation is a note', r['hidden'] and re.fullmatch(r'\d+', r['mark']), r)
        await pg.click('#citeOk'); await pg.wait_for_timeout(300)
        await pg.evaluate("() => { curDoc().style = 'apa'; renderRefs(true); }")
        check('…but keeps it, so switching back to APA reads in the sentence again', await pg.evaluate("() => [$('#editor .cite').dataset.mode, $('#editor .cite').textContent.trim()]") == ['narrative', 'Tuchman (1962, p. 45)'])

        # ---- pasting, saving, merging
        r = await pg.evaluate("""([t]) => { const h = sanitize('<p>See ' + citeHTML([{ id: t }], 'n', 'before', 'author') + ' and <span class="cite" data-items="[]" data-mode="evil">x</span></p>');
          const box = document.createElement('div'); box.innerHTML = h; const cs = box.querySelectorAll('.cite'); return [cs[0].dataset.mode, cs[0].dataset.cnpos, cs[1] && cs[1].dataset.mode]; }""", [T])
        check('pasting keeps a citation’s reading (and a note set before it); an unknown reading is dropped', r[0] == 'author' and r[1] == 'before' and r[2] is None, r)
        r = await pg.evaluate("""async () => { syncEditor(); const t = await projectFileText(); const o = JSON.parse(t); return o.docs.some(d => /data-mode="narrative"/.test(d.html)); }""")
        check('a saved project keeps the reading', r)
        r = await pg.evaluate("""() => { const o = JSON.parse(projectBareJSON()); const st = crSyncAll(o).get(curDoc().id); const m = crMergeDoc(st, st); return /data-mode="narrative"/.test(m.html || ''); }""")
        check('the merge record carries it, so merged copies keep it', r)

        # ---- an edit still waiting to be counted when you save (3.2.1): it goes into the file, not in as a change just after
        r = await pg.evaluate("""async () => { editor.lastElementChild.append(' Late words.'); onEdit(); const t = await projectFileData('x.json');
          dirtyFile = false; await new Promise(z => setTimeout(z, 700)); return [/Late words/.test(t), dirtyFile]; }""")
        check('saving right after typing writes the typing and leaves nothing marked unsaved', r == [True, False], r)

        # ---- exports
        r = await pg.evaluate("""([t, m]) => { const keys = new Map([[t, 'tuchman1962'], [m, 'mumford2013']]); const it = [{ id: t, locator: '45', label: 'page' }], two = [{ id: m }, { id: t }];
          return { pn: pandocCite({ items: it, mode: 'narrative' }, keys), pn2: pandocCite({ items: two, mode: 'narrative' }, keys), pa: pandocCite({ items: it, mode: 'author' }, keys), pl: pandocCite({ items: it, mode: 'loc' }, keys), pp: pandocCite({ items: it, mode: '' }, keys),
            ln: latexCite({ items: it, mode: 'narrative' }, keys), la: latexCite({ items: it, mode: 'author' }, keys), ll: latexCite({ items: it, mode: 'loc' }, keys), lp: latexCite({ items: it, mode: '' }, keys) }; }""", [T, M])
        check('Pandoc: @key [p. 45] in the sentence, the name and page as words, [@key, p. 45] in parentheses', r['pn'] == '@tuchman1962 [p. 45]' and r['pn2'] == '@mumford2013 and @tuchman1962' and r['pa'] == 'Tuchman' and r['pl'] == '(p. 45)' and r['pp'] == '[@tuchman1962, p. 45]', r)
        check('LaTeX: \\textcite, \\citeauthor, (p.~45) and \\autocite', r['ln'] == '\\textcite[45]{tuchman1962}' and r['la'] == '\\citeauthor{tuchman1962}' and r['ll'] == '(p.~45)' and r['lp'] == '\\autocite[45]{tuchman1962}', r)
        await ctx.close(); await b.close()
    print('ERRS', errs)
    return ok and not errs

if __name__ == '__main__':
    sys.exit(0 if asyncio.run(main()) else 1)
