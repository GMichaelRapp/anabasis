"""Citations and sentence punctuation: author-date styles (APA, MLA, Chicago author-date) put the citation inside the
sentence, before its closing punctuation; note styles and footnotes put the number after it; switching style moves
them; abbreviations, citations mid-sentence and quoted questions are left alone; every export agrees."""
import asyncio, re, zipfile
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
        await ctx.add_init_script("localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '9.9.9' }))")
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        await pg.goto(URL); await pg.wait_for_timeout(1500)
        await pg.evaluate("""() => { const s = P.sources[0].id, c = () => citeHTML([{ id: s }]), f = '<span class="fn" contenteditable="false" data-text="A note.">*</span>';
          const d = newDoc('Punctuation', [
            `<p id="a">Proxy wars have run for decades. ${c()}</p>`,
            `<p id="b">Proxy wars have run for decades.${c()} Then a new one began.</p>`,
            `<p id="c">First, as argued, ${c()} the point stands.</p>`,
            `<p id="d">Smith et al. ${c()} show it, and so does the record.</p>`,
            `<p id="e">She called it “the long war.” ${c()}</p>`,
            `<p id="f">She asked, “Why now?” ${c()}</p>`,
            `<p id="g">It was already over${c()}.</p>`,
            `<p id="h">Two sources agree. ${c()} ${c()}</p>`,
            `<p id="i">A footnote stays outside.${f}</p>`,
            `<p id="j">She called it “the long ${c()}war.”</p>`,
            `<p id="k">He wrote “never again${c()}.”</p>`,
          ].join('')); addDoc(d); d.style = 'apa'; renderDocList(); openDoc(d.id); }""")
        await pg.wait_for_timeout(800)
        txt = lambda: pg.evaluate("() => Object.fromEntries($$('#editor p[id]').map(p => [p.id, p.textContent.replace(/\\s+/g, ' ').trim()]))")
        t = await txt()
        check('APA: the citation goes before the sentence’s period', t['a'].endswith('decades (Tuchman, 1962).'), t['a'])
        check('…in the middle of a paragraph too', 'decades (Tuchman, 1962). Then a new one began.' in t['b'], t['b'])
        check('…and before a comma', 'as argued (Tuchman, 1962), the point stands.' in t['c'], t['c'])
        check('a period ending an abbreviation stays where it is', t['d'].startswith('Smith et al. (Tuchman, 1962) show it'), t['d'])
        check('a closing quote stays with the quotation; the period follows the citation', t['e'].endswith('“the long war” (Tuchman, 1962).'), t['e'])
        check('a quoted question keeps its question mark', t['f'].endswith('“Why now?” (Tuchman, 1962)'), t['f'])
        check('a citation already inside is left alone', t['g'].endswith('over (Tuchman, 1962).'), t['g'])
        check('two citations side by side move as one', t['h'].endswith('agree (Tuchman, 1962) (Tuchman, 1962).') or t['h'].endswith('agree (Tuchman, 1962)(Tuchman, 1962).') or t['h'].count('.') == 1 and t['h'].endswith('.'), t['h'])
        check('a citation typed inside the quotation moves out: the quote closes, then the citation, then the period', t['k'].endswith('“never again” (Tuchman, 1962).'), t['k'])
        check('a footnote’s number still follows the period, even in APA', t['i'].endswith('outside.*') or t['i'].endswith('outside.1'), t['i'])

        # exports agree
        md = await pg.evaluate("() => { const x = buildExport(curDoc(), 'html'); return x.body; }")
        check('exports have the citation inside the sentence', 'decades (Tuchman, 1962).' in re.sub(r'<[^>]+>', '', md).replace('\u00a0', ' '), md[:300])
        async with pg.expect_download() as dl:
            await pg.evaluate("() => exportDocx(curDoc())")
        xml = zipfile.ZipFile(await (await dl.value).path()).read('word/document.xml').decode()
        plain = re.sub(r'<[^>]+>', '', xml)
        check('…and so does Word', 'decades (Tuchman, 1962).' in plain, plain[:300])

        # switching to a note style puts the number after the punctuation
        await pg.evaluate("() => { curDoc().style = 'chicago-notes-bibliography'; $('#docStyle').value = 'chicago-notes-bibliography'; $('#docStyle').dispatchEvent(new Event('change')); }")
        await pg.wait_for_timeout(800)
        t = await txt()
        check('Chicago notes: the note number follows the period', t['a'].endswith('decades.1'), t['a'])
        check('…and the comma', 'as argued,3 the point stands.' in t['c'] or 'as argued,' in t['c'] and not 'argued3,' in t['c'], t['c'])
        check('…and inside a closing quote, American style', '“the long war.”' in t['e'], t['e'])
        check('…and a number typed inside the quotation goes after it, the period inside', re.search(r'“never again\.”\d+$', t['k']) is not None, t['k'])
        check('…numbers already after the punctuation stay', t['g'].endswith('over.7') or t['g'].endswith('over.6') or 'over.' in t['g'], t['g'])
        # and back again
        await pg.evaluate("() => { curDoc().style = 'modern-language-association'; $('#docStyle').value = 'modern-language-association'; $('#docStyle').dispatchEvent(new Event('change')); }")
        await pg.wait_for_timeout(800)
        t = await txt()
        check('back to an author-date style (MLA), they move back inside', t['a'].endswith('decades (Tuchman).') or t['a'].endswith(').'), t['a'])
        check('…the text itself is untouched apart from the punctuation', await pg.evaluate("() => $('#editor p#a').textContent.includes('Proxy wars have run for decades')"))
        await b.close()
    check('no page errors', not errs, errs[:3])
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
