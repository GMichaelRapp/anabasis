"""3.0 matter, second round: an annotated bibliography in place of the plain one (Page setup), kept current as annotations
change and carried into Word with each annotation as its own paragraph; the half title, copyright page, note on usage,
pull quote, section break and colophon templates, filled from the project and safe with hostile titles."""
import asyncio, io, zipfile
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
        ctx = await b.new_context(viewport={'width': 1440, 'height': 900}, accept_downloads=True)
        await ctx.add_init_script("localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '9.9.9', myName: 'Dana Whitfield' }))")
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        await pg.goto(URL); await pg.wait_for_timeout(1500)

        # ---- annotated bibliography
        r = await pg.evaluate("""async () => {
          const d = curDoc(); d.style = 'chicago-notes-bibliography'; d.layout.bib = 'all';
          const c = JSON.parse(JSON.stringify(P.sources[0])); c.id = 'sx3'; c.csl = Object.assign({}, c.csl, { id: 'sx3', title: 'A Third Book Nobody Annotated' }); P.sources.push(c); srcVersion++;
          P.sources.forEach((s, i) => { s.annotation = i === 0 ? 'Argues <b>proxy</b> war is older than we think & uses archives.' : ''; });
          const s1 = P.sources[1]; if (s1) P.notes.push(Object.assign(JSON.parse(JSON.stringify(P.notes[0])), { id: 'nsum', kind: 'summary', sourceId: s1.id, body: 'A *summary* note about the second source.' }));
          openDoc(d.id); await new Promise(r => setTimeout(r, 300));
          $('#btnPageSetup').click(); await new Promise(r => setTimeout(r, 200));
          const box = $('#suBibAnnot'); const had = !!box; box.checked = true; $('#suSave') ? $('#suSave').click() : null;
          return { had, setupOpen: $('#suDlg') ? $('#suDlg').open : null };
        }""")
        check('Page setup has an Annotated option for the bibliography', r['had'], r)
        await pg.evaluate("() => { const d = curDoc(); d.layout.bibAnnot = true; $$('dialog[open]').forEach(x => x.close()); renderRefs(true); }")
        await pg.wait_for_timeout(400)
        r = await pg.evaluate("() => { const b = document.querySelector('.end-sec.bib'); return b ? { h: b.querySelector('.end-h').textContent, ann: [...b.querySelectorAll('.bib-annot')].map(x => x.textContent), tags: b.querySelectorAll('.bib-annot b').length, entries: b.querySelectorAll('.csl-entry:not(.bib-annot)').length } : null; }")
        check('the bibliography becomes an Annotated Bibliography', r and r['h'] == 'Annotated Bibliography', r)
        check('…each source followed by its annotation, as text', r and 'Argues <b>proxy</b> war is older than we think & uses archives.' in r['ann'] and r['tags'] == 0, r)
        check('…or, without one, its summary notes', r and 'A summary note about the second source.' in r['ann'], r)
        check('…and sources with neither are listed plainly', r and r['entries'] >= len(r['ann']) + 1, r)
        await pg.evaluate("() => { P.sources[0].annotation = 'Changed annotation.'; renderRefs(true); }"); await pg.wait_for_timeout(300)
        t = await pg.evaluate("() => [...document.querySelectorAll('.bib-annot')].map(x => x.textContent)")
        check('changing an annotation updates it at once', 'Changed annotation.' in t, t)
        await pg.evaluate("() => { curDoc().layout.bibSplit = true; P.sources[0].stype = 'primary'; P.sources.slice(1).forEach(s => s.stype = 'secondary'); renderRefs(true); }"); await pg.wait_for_timeout(300)
        r = await pg.evaluate("() => [...document.querySelectorAll('.end-sec.bib .csl-entry')].map(x => x.className.includes('bib-sub') ? 'H' : x.className.includes('bib-annot') ? 'a' : 'e').join('')")
        check('grouping by source type keeps each annotation with its entry', r.startswith('Hea') and 'H' in r[1:], r)
        await pg.evaluate("() => { curDoc().layout.bibSplit = false; renderRefs(true); }")
        async with pg.expect_download() as dl:
            await pg.evaluate("() => exportDocx(curDoc())")
        data = await (await dl.value).path()
        xml = zipfile.ZipFile(data).read('word/document.xml').decode()
        check('Word has the Annotated Bibliography heading', 'Annotated Bibliography' in xml)
        i = xml.find('Changed annotation.')
        para = xml[xml.rfind('<w:p>', 0, i) if xml.rfind('<w:p>', 0, i) > xml.rfind('<w:p ', 0, i) else xml.rfind('<w:p ', 0, i):i]
        check('…each annotation as its own indented paragraph', i > 0 and 'w:ind w:left="720"' in para and 'hanging' not in para, para[:300])
        await pg.evaluate("() => { curDoc().layout.bibAnnot = false; renderRefs(true); }"); await pg.wait_for_timeout(300)
        r = await pg.evaluate("() => ({ h: document.querySelector('.end-sec.bib .end-h').textContent, n: document.querySelectorAll('.bib-annot').length })")
        check('turned off, it’s the plain bibliography again', r == {'h': 'Bibliography', 'n': 0}, r)

        # ---- templates
        await pg.evaluate("() => { P.title = 'A <img src=x onerror=window.__x=1> History'; curDoc().meta.author = ''; }")
        names = await pg.evaluate("() => { openTemplates(); return [...$$('#tplList .tpl b')].map(b => b.textContent); }")
        for n in ['Half title', 'Copyright page', 'A Note on Usage', 'Pull quote', 'Section break', 'Colophon']:
            check(f'Templates offers {n}', n in names, names)
        await pg.click('#tplList [data-t="half-title"]'); await pg.wait_for_timeout(200)
        r = await pg.evaluate("() => { const d = P.docs.find(x => x.template === 'half-title'); return d && { role: d.role, html: d.html, x: window.__x || 0 }; }")
        check('the half title is front matter, with the project’s title as text', r and r['role'] == 'front' and '&lt;img' in r['html'] and '<img' not in r['html'] and not r['x'], r)
        await pg.evaluate("() => openTemplates()"); await pg.click('#tplList [data-t="copyright"]'); await pg.wait_for_timeout(200)
        r = await pg.evaluate("() => P.docs.find(x => x.template === 'copyright').html")
        import datetime
        check('the copyright page has this year and your name', f'Copyright © {datetime.date.today().year} Dana Whitfield' in r and 'First edition' in r and 'ISBN' in r, r[:200])
        await pg.evaluate("() => { openDoc(P.docs.find(d => !d.role || d.role === 'body').id); }")
        await pg.evaluate("() => { editor.focus(); const s = getSelection(); s.selectAllChildren(editor); s.collapseToEnd(); saveSelectionNow(); openTemplates(); }")
        await pg.click('#tplList [data-t="pull-quote"]'); await pg.wait_for_timeout(200)
        await pg.evaluate("() => { const s = getSelection(); s.selectAllChildren(editor); s.collapseToEnd(); saveSelectionNow(); openTemplates(); }")
        await pg.click('#tplList [data-t="section-break"]'); await pg.wait_for_timeout(200)
        r = await pg.evaluate("() => ({ pull: !!editor.querySelector('blockquote.pull'), brk: !!editor.querySelector('p.sec-break'), fs: getComputedStyle(editor.querySelector('blockquote.pull')).textAlign })")
        check('a pull quote and a section break go in at the cursor, styled', r['pull'] and r['brk'] and r['fs'] == 'center', r)
        await pg.evaluate("() => openTemplates()"); await pg.click('#tplList [data-t="colophon"]'); await pg.wait_for_timeout(200)
        check('the colophon is back matter', await pg.evaluate("P.docs.find(x => x.template === 'colophon').role === 'back'"))
        await b.close()
    check('no page errors', not errs, errs[:3])
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
