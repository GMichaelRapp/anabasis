"""3.0 alpha, co-author input: a co-author's Word comments and tracked changes, and their PDF highlights, notes and
strike-throughs, come back onto the original chapter: comments in the margin under each name, changes as
suggestions to accept or reject. A Word file Anabasis exported, edited the way Word would, round-trips; a crafted
.docx and a hand-built PDF test each kind of mark; damaged and hostile files are refused or kept as text."""
import asyncio, base64, io, re, sys, zipfile
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL, OUT
from playwright.async_api import async_playwright

L1 = 'The army marched north toward the sea at Trapezus.'
L2 = 'It took them months to cross the mountains of Armenia in the snow.'
L3 = 'The Kardouchoi harried the column from the heights.'
CHAPTER = f'<h1>The road north</h1><p>{L1}</p><p>{L2}</p><p>{L3}</p>'
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def crafted_docx(attack=''):
    run = lambda t: f'<w:r><w:t xml:space="preserve">{t}</w:t></w:r>'
    body = (f'<w:p>{run("The army marched ")}<w:del w:id="1" w:author="Dana Whitfield" w:date="2026-11-30T10:00:00Z"><w:r><w:delText>north</w:delText></w:r></w:del>'
            f'<w:ins w:id="2" w:author="Dana Whitfield" w:date="2026-11-30T10:00:00Z"><w:r><w:t>northward</w:t></w:r></w:ins>{run(" toward the sea at Trapezus.")}</w:p>'
            f'<w:p><w:commentRangeStart w:id="7"/>{run("It took them months")}<w:commentRangeEnd w:id="7"/><w:r><w:commentReference w:id="7"/></w:r>{run(" to cross the mountains of Armenia in the snow.")}</w:p>'
            f'<w:p>{run("The Kardouchoi harried the column")}<w:ins w:id="3" w:author="Lee Chen" w:date="2026-11-30T11:00:00Z"><w:r><w:t xml:space="preserve"> fiercely</w:t></w:r></w:ins>{run(" from the heights.")}</w:p>')
    comments = f'<w:comments {W}><w:comment w:id="7" w:author="Lee Chen" w:date="2026-11-30T11:05:00Z"><w:p><w:r><w:t>How many months? {attack}</w:t></w:r></w:p></w:comment></w:comments>'
    b = io.BytesIO(); z = zipfile.ZipFile(b, 'w')
    z.writestr('word/document.xml', f'<?xml version="1.0"?><w:document {W}><w:body>{body}</w:body></w:document>')
    z.writestr('word/comments.xml', '<?xml version="1.0"?>' + comments); z.close()
    return b.getvalue()


def pdf_with_annots():
    """One page in 12-point Courier (7.2 points a character), so where every word sits is known exactly."""
    lines = [(L1, 700), (L2, 680), (L3, 660)]
    content = ''.join(f'BT /F1 12 Tf 72 {y} Td ({t}) Tj ET\n' for t, y in lines).encode()
    def quad(line, word):
        t, y = line; i = t.index(word); x0, x1 = 72 + i * 7.2, 72 + (i + len(word)) * 7.2
        return f'[{x0:.1f} {y + 10} {x1:.1f} {y + 10} {x0:.1f} {y - 3} {x1:.1f} {y - 3}]', f'[{x0:.1f} {y - 3} {x1:.1f} {y + 10}]'
    q1, r1 = quad(lines[0], 'the sea at Trapezus'); q2, r2 = quad(lines[1], 'of Armenia')
    objs = ['<</Type/Catalog/Pages 2 0 R>>', '<</Type/Pages/Kids[3 0 R]/Count 1>>',
            '<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Resources<</Font<</F1 4 0 R>>>>/Contents 5 0 R/Annots[6 0 R 7 0 R 8 0 R]>>',
            '<</Type/Font/Subtype/Type1/BaseFont/Courier>>', None,
            f'<</Type/Annot/Subtype/Highlight/Rect{r1}/QuadPoints{q1}/Contents(Check the date of arrival.)/T(Lee Chen)/M(D:20261130100000Z)>>',
            f'<</Type/Annot/Subtype/StrikeOut/Rect{r2}/QuadPoints{q2}/T(Dana Whitfield)>>',
            '<</Type/Annot/Subtype/Text/Rect[560 652 580 668]/Contents(Name the sources for this.)/T(Lee Chen)>>']
    out = b'%PDF-1.4\n'; offs = []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += f'{i} 0 obj\n'.encode() + (b'<</Length %d>>\nstream\n' % len(content) + content + b'endstream' if o is None else o.encode()) + b'\nendobj\n'
    x = len(out)
    out += f'xref\n0 {len(objs) + 1}\n0000000000 65535 f \n'.encode() + ''.join(f'{o:010d} 00000 n \n' for o in offs).encode()
    out += f'trailer\n<</Size {len(objs) + 1}/Root 1 0 R>>\nstartxref\n{x}\n%%EOF\n'.encode()
    return out


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1440, 'height': 900}, accept_downloads=True)
        await ctx.add_init_script("delete window.showSaveFilePicker; delete window.showOpenFilePicker; localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '99.0.0', alphaSeen: '3.0.0-alpha.1' }))")
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        await pg.goto(URL); await pg.wait_for_timeout(1500)
        fresh = "(h => { addDoc(newDoc('The road north', h)); syncEditor(); })"
        state = """(() => ({
          comments: $$('#editor .cmt').map(c => { const m = curDoc().comments.find(x => x.id === c.dataset.cmt); return [m && m.author, m && m.text, c.textContent]; }),
          dels: $$('#editor del.sg').map(d => [d.dataset.by, d.textContent]), ins: $$('#editor ins.sg').map(d => [d.dataset.by, d.textContent]),
          drafts: (curDoc().snapshots || []).map(s => s.name) }))()"""
        async def feed(data, name):
            await pg.evaluate("([b, n]) => importFeedbackFile(new File([b64ToBytes(b)], n))", [base64.b64encode(data).decode(), name]); await pg.wait_for_timeout(500)
            if await pg.locator('dialog[open]').count(): await pg.evaluate("document.querySelector('dialog[open]').close()")
            return await pg.evaluate(state)

        # ---- a crafted Word file: a replacement, a comment on a range, an insertion, two reviewers
        await pg.evaluate(fresh, CHAPTER)
        r = await feed(crafted_docx(), 'Notes from Dana and Lee.docx')
        check('Word: a tracked replacement becomes a suggestion, under its author', ['Dana Whitfield', 'north'] in r['dels'] and ['Dana Whitfield', 'northward'] in r['ins'], r)
        check('Word: a comment lands on the words it was made on, under its author', ['Lee Chen', 'How many months?', 'It took them months'] in [[a, (t or '').strip(), w] for a, t, w in r['comments']], r['comments'])
        check('Word: an insertion goes in where it was made', ['Lee Chen', ' fiercely'] in r['ins'] and await pg.evaluate("editor.querySelectorAll('p')[2].textContent.includes('column fiercely from')"), r['ins'])
        check('a draft is saved first', any('Word document' in d for d in r['drafts']), r['drafts'])

        # ---- a real round trip: Anabasis's own Word export, changed the way Word changes it
        await pg.evaluate(fresh, CHAPTER)
        async with pg.expect_download() as d: await pg.evaluate("exportDocx(curDoc())")
        p = OUT + '/t69-out.docx'; await (await d.value).save_as(p)
        zin = zipfile.ZipFile(p); parts = {n: zin.read(n) for n in zin.namelist()}
        dx = parts['word/document.xml'].decode()
        dx2 = dx.replace('north toward', '</w:t></w:r><w:del w:id="91" w:author="Sam Ortiz" w:date="2026-12-01T09:00:00Z"><w:r><w:delText>north</w:delText></w:r></w:del>'
                         '<w:ins w:id="92" w:author="Sam Ortiz" w:date="2026-12-01T09:00:00Z"><w:r><w:t>northeast</w:t></w:r></w:ins><w:r><w:t xml:space="preserve"> toward', 1)
        dx2 = dx2.replace('mountains of Armenia', 'mountains of </w:t></w:r><w:commentRangeStart w:id="93"/><w:r><w:t xml:space="preserve">Armenia</w:t></w:r><w:commentRangeEnd w:id="93"/><w:r><w:commentReference w:id="93"/></w:r><w:r><w:t xml:space="preserve">', 1)
        check('(the export was edited as Word would)', dx2 != dx and dx2.count('w:del ') == 1)
        parts['word/document.xml'] = dx2.encode()
        parts['word/comments.xml'] = f'<?xml version="1.0"?><w:comments {W}><w:comment w:id="93" w:author="Sam Ortiz" w:date="2026-12-01T09:01:00Z"><w:p><w:r><w:t>Western Armenia, strictly.</w:t></w:r></w:p></w:comment></w:comments>'.encode()
        bo = io.BytesIO(); zo = zipfile.ZipFile(bo, 'w')
        for n, v in parts.items(): zo.writestr(n, v)
        zo.close()
        r = await feed(bo.getvalue(), 'Back from Sam.docx')
        check('a chapter exported to Word and edited there comes back with its change…', ['Sam Ortiz', 'north'] in r['dels'] and ['Sam Ortiz', 'northeast'] in r['ins'], r)
        check('…and its comment, on “Armenia”', any(a == 'Sam Ortiz' and w == 'Armenia' for a, t, w in r['comments']), r['comments'])

        # ---- an annotated PDF
        await pg.evaluate(fresh, CHAPTER)
        r = await feed(pdf_with_annots(), 'chapter - annotated.pdf')
        check('PDF: a highlight with a note becomes a comment on the highlighted words', ['Lee Chen', 'Check the date of arrival.', 'the sea at Trapezus'] in [[a, (t or '').strip(), w] for a, t, w in r['comments']], r['comments'])
        check('PDF: a strike-through becomes a suggested deletion', ['Dana Whitfield', 'of Armenia'] in r['dels'], r['dels'])
        check('PDF: a sticky note goes beside the line it sits next to', await pg.evaluate("(() => { const p = editor.querySelectorAll('p')[2], pt = p.querySelector('.cmt-pt, .cmt'); const m = pt && curDoc().comments.find(x => x.id === pt.dataset.cmt); return !!m && m.text === 'Name the sources for this.' && m.author === 'Lee Chen'; })()"))

        # ---- what can't be placed is listed, not lost
        await pg.evaluate(fresh, '<p>Something else entirely.</p>')
        await pg.evaluate("([b, n]) => importFeedbackFile(new File([b64ToBytes(b)], n))", [base64.b64encode(crafted_docx()).decode(), 'x.docx']); await pg.wait_for_timeout(500)
        r = await pg.evaluate("({ open: !!document.querySelector('dialog[open]'), text: document.querySelector('dialog[open]')?.textContent || '' })")
        check('notes whose words aren’t there are listed, so nothing is lost', r['open'] and 'couldn’t be placed' in r['text'] and 'How many months?' in r['text'] and 'northward' in r['text'], r['text'][:300])
        await pg.evaluate("document.querySelector('dialog[open]')?.close()")

        # ---- hostile and damaged files
        await pg.evaluate(fresh, CHAPTER)
        r = await feed(crafted_docx('<img src=x onerror=alert(1)>'.replace('<', '&lt;').replace('>', '&gt;')), 'evil.docx')
        html = await pg.evaluate("curDoc().html + JSON.stringify(curDoc().comments)")
        check('markup in a comment stays text', '<img' not in await pg.evaluate("editor.innerHTML") and 'onerror' in html, html[-300:])
        await pg.evaluate("toast('')")
        await pg.evaluate("([b, n]) => importFeedbackFile(new File([b64ToBytes(b)], n))", [base64.b64encode(b'PK\x03\x04garbage').decode(), 'broken.docx']); await pg.wait_for_timeout(300)
        check('a damaged Word file is refused with a reason', 'Word document' in await pg.inner_text('#toast'), await pg.inner_text('#toast'))
        await pg.evaluate("([b, n]) => importFeedbackFile(new File([b64ToBytes(b)], n))", [base64.b64encode(b'%PDF-1.4 broken').decode(), 'broken.pdf']); await pg.wait_for_timeout(800)
        check('…and so is a damaged PDF', 'PDF' in await pg.inner_text('#toast'), await pg.inner_text('#toast'))
        check('a JSON review still goes the old way', await pg.evaluate("importFeedbackFile(new File(['{}'], 'r.json'))") is False)
        r = await pg.evaluate("$('#rviFile').accept")
        check('Import a review accepts Word and PDF files too', '.docx' in r and '.pdf' in r, r)
        await b.close()
    check('no page errors', not errs, errs[:3])
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
