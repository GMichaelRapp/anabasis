"""3.0 alpha: merging copies with a CRDT (Yjs). A chapter with lists, quotations, nested formatting, footnotes,
citations, a figure, a table and emoji survives the merge record unchanged; then two copies of a project are edited
apart and merged: separate paragraphs, the same paragraph, both rewriting one sentence, one deleting what the other
edited, both adding at the end, new documents, notes and sources. Also: copies started separately are refused, the
record travels inside the .anabasis package, a merge from a real file works end to end, the Export menu command, the iPad pickers, and a big book is timed."""
import asyncio, base64, json, time
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from playwright.async_api import async_playwright

CHAPTER = ('<h2 id="h-1">The road north</h2>'
           '<p>The army marched <b>north</b> toward <i>the <b>sea</b> at</i> Trapezus.<span class="fn" contenteditable="false" data-text="Xenophon, Anabasis 4.7.">*</span> It took <a href="https://example.org/a">months</a>.</p>'
           '<p>A second paragraph with a citation <span class="cite" contenteditable="false" data-items="[{&quot;id&quot;:&quot;s1&quot;}]">[cite]</span> and a non breaking space, plus 🏛️ and “quotes”.</p>'
           '<ul><li>First item</li><li>Second <b>bold</b> item</li><li>Third item</li></ul>'
           '<blockquote><p>Thalatta! Thalatta!</p><p>The sea, the sea.</p></blockquote>'
           '<figure class="fig"><img data-asset="img-x" alt="A map"><figcaption>The route</figcaption></figure>'
           '<table><tbody><tr><td>Day</td><td>Miles</td></tr><tr><td>1</td><td>20</td></tr></tbody></table>'
           '<p>Third paragraph about the retreat of the ten thousand through the mountains.</p>'
           '<p>Fourth paragraph: the Kardouchoi harried the column from the heights.</p>'
           '<p>Fifth paragraph, where they finally reached the coast.</p>')


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        pg = await b.new_page(viewport={'width': 1440, 'height': 900}); pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        await pg.goto(URL); await pg.wait_for_timeout(1500)
        await pg.evaluate("window.CH = %s" % json.dumps(CHAPTER))
        # helpers in the page: a device is a CRDT state; edit = set the chapter's HTML and record it
        await pg.evaluate("""(() => {
          const Y = yReady();
          window.dev = s => { const y = new Y.Doc(); Y.applyUpdate(y, s); return y; };
          window.edit = (y, f) => { const html = f(crHTML(y)); crSync(y, html); return Y.encodeStateAsUpdate(y); };
          window.texts = html => blocksOf(html).map(e => e.textContent);
          const y0 = crNewDoc(Y); crSync(y0, CH); window.S0 = Y.encodeStateAsUpdate(y0);
        })()""")

        # ---- fidelity: the chapter comes back exactly
        r = await pg.evaluate("(() => { const y = dev(S0), back = crHTML(y), A = blocksOf(CH).map(blkKey), B = blocksOf(back).map(blkKey); return { same: A.length === B.length && A.every((k, i) => k === B[i]), a: A, b: B }; })()")
        check('a chapter with lists, quotations, nested formatting, footnotes, citations, a figure, a table and emoji survives the record exactly', r['same'],
              [x for x in zip(r['a'], r['b']) if x[0] != x[1]][:2])
        r = await pg.evaluate("(() => { const Y = yReady(), y = dev(S0); const before = Y.encodeStateAsUpdate(y).length; crSync(y, crHTML(y)); return Y.encodeStateAsUpdate(y).length === before; })()")
        check('recording an unchanged chapter changes nothing', r)

        # ---- 1. different paragraphs
        r = await pg.evaluate("""(() => {
          const a = edit(dev(S0), h => h.replace('through the mountains', 'through the snowy mountains'));
          const b = edit(dev(S0), h => h.replace('from the heights', 'from the high ground'));
          const m = crMergeDoc(a, b); return { t: texts(m.html), review: m.review, rescued: m.rescued };
        })()""")
        check('edits to different paragraphs both arrive, with nothing to review', 'snowy mountains' in ' '.join(r['t']) and 'high ground' in ' '.join(r['t']) and r['review'] == 0, r)

        # ---- 2. different words in one paragraph
        r = await pg.evaluate("""(() => {
          const a = edit(dev(S0), h => h.replace('The army marched', 'The Greek army marched'));
          const b = edit(dev(S0), h => h.replace('It took <a href="https://example.org/a">months</a>.', 'It took <a href="https://example.org/a">many months</a>.'));
          const m = crMergeDoc(a, b); return { p: blocksOf(m.html)[1].outerHTML, review: m.review };
        })()""")
        check('two people editing different words of one paragraph: both edits land in it', 'The Greek army marched' in r['p'] and 'many months' in r['p'] and 'contenteditable="false"' in r['p'], r)
        check('and that paragraph is marked for a read-through', r['review'] == 1)

        # ---- 3. both rewrite the same sentence
        r = await pg.evaluate("""(() => {
          const a = edit(dev(S0), h => h.replace('Fifth paragraph, where they finally reached the coast.', 'At last they reached the coast.'));
          const b = edit(dev(S0), h => h.replace('Fifth paragraph, where they finally reached the coast.', 'They came down to the sea.'));
          const m = crMergeDoc(a, b), bl = blocksOf(m.marked).slice(-2);
          return { t: bl.map(e => e.textContent), marked: bl.map(e => e.getAttribute('data-cp-merge')), review: m.review, split: m.split };
        })()""")
        check('both rewriting one sentence keeps both versions whole, yours first, instead of mixing letters', r['t'] == ['At last they reached the coast.', 'They came down to the sea.'], r)
        check('and outlines both to choose between', r['marked'] == ['check', 'check'] and r['split'] == 1, r)

        # ---- 4. one deletes a paragraph the other edited
        r = await pg.evaluate("""(() => {
          const a = edit(dev(S0), h => h.replace(/<p>Third paragraph[^<]*<\\/p>/, ''));
          const b = edit(dev(S0), h => h.replace('the ten thousand', 'the Ten Thousand'));
          const m = crMergeDoc(a, b); const t = texts(m.marked).join('|'); return { kept: t.includes('the Ten Thousand'), rescued: m.rescued, flagged: m.marked.includes('data-cp-merge') };
        })()""")
        check('a paragraph deleted in one copy but edited in the other comes back, outlined', r['kept'] and r['rescued'] == 1 and r['flagged'], r)

        # ---- 5. both add at the end; lists and quotations
        r = await pg.evaluate("""(() => {
          const a = edit(dev(S0), h => h + '<p>Mine: an epilogue.</p>');
          const b = edit(dev(S0), h => h.replace('<li>Third item</li>', '<li>Third item</li><li>Fourth item</li>').replace('The sea, the sea.', 'The sea, the sea!') + '<p>Theirs: a note on sources.</p>');
          const m = crMergeDoc(a, b); return { t: texts(m.html), review: m.review };
        })()""")
        t = ' '.join(r['t'])
        check('both adding paragraphs at the end keeps both, once each', t.count('Mine: an epilogue.') == 1 and t.count('Theirs: a note on sources.') == 1, r)
        check('a list item and an edit inside a quotation arrive intact', 'Fourth item' in t and 'The sea, the sea!' in t and r['review'] == 0, r)

        # ---- 6. merging is the same in either direction, and merging twice changes nothing
        r = await pg.evaluate("""(() => {
          const a = edit(dev(S0), h => h.replace('north', 'northward')), b = edit(dev(S0), h => h.replace('coast', 'shore'));
          const ab = crMergeDoc(a, b), ba = crMergeDoc(b, a), again = crMergeDoc(yReady().encodeStateAsUpdate(ab.y), b);
          return { same: ab.html === ba.html, idem: again.html === ab.html && again.review === 0 };
        })()""")
        check('merging A into B gives the same text as B into A', r['same'])
        check('merging the same copy twice changes nothing', r['idem'])

        # ---- 7. copies started separately are refused
        r = await pg.evaluate("(() => { const Y = yReady(), y1 = crNewDoc(Y), y2 = crNewDoc(Y); crSync(y1, CH); crSync(y2, CH); return !!crMergeDoc(Y.encodeStateAsUpdate(y1), Y.encodeStateAsUpdate(y2)).unrelated; })()")
        check('two copies started separately are refused, not doubled', r)

        # ---- 8. end to end: the record rides in the package, and Merge another copy works on a real file
        await pg.evaluate("""(async () => {
          P.docs[0].html = CH; P.docs[0].title = 'The road north'; openDoc(P.docs[0].id, true);
          window.PK0 = new Uint8Array(await projectPackage());
        })()""")
        has = await pg.evaluate("(async () => { const pk = await packageOpen(PK0); return !!(pk.crdt && pk.crdt.size === P.docs.length); })()")
        check('the merge record is saved inside the .anabasis package', has)
        # their copy: open the package in a second browser profile, edit, save
        ctx2 = await b.new_context(); pg2 = await ctx2.new_page(); pg2.on('pageerror', lambda e: errs.append(str(e)[:300]))
        await pg2.goto(URL); await pg2.wait_for_timeout(1500)
        pk0 = await pg.evaluate("bytesToB64(PK0)")
        theirs = await pg2.evaluate("""(async b => {
          const f = new File([b64ToBytes(b)], 'Copy.anabasis'); dirtyFile = false; await loadProjectFile(f);
          P.docs[0].html = P.docs[0].html.replace('Kardouchoi', 'Carduchians'); openDoc(P.docs[0].id, true);
          P.notes.push({ id: 'n-theirs', title: 'From the other laptop', html: '<p>Check the route.</p>', created: nowISO(), modified: nowISO() });
          markDirty(); return bytesToB64(new Uint8Array(await projectPackage()));
        })""", pk0)
        st = await pg.evaluate("""(async b => {
          P.docs[0].html = P.docs[0].html.replace('Fifth paragraph', 'The fifth paragraph'); openDoc(P.docs[0].id, true);
          const st = await Promise.race([mergeCopy(new File([b64ToBytes(b)], 'Theirs.anabasis')), new Promise(r => setTimeout(() => r('timeout'), 8000))]);
          return { st, html: P.docs[0].html, note: P.notes.some(n => n.id === 'n-theirs'), safety: (P.docs[0].snapshots || []).some(s => s.kind === 'safety') };
        })""", theirs)
        await pg.wait_for_timeout(300)
        r = await pg.evaluate("() => ({ open: $('#askDlg').open, t: $('#askTitle').textContent, cancel: !$('#askCancel').classList.contains('hidden') })")
        check('the merge says what came in, with OK alone (there’s nothing to cancel)', r == {'open': True, 't': 'Copies merged', 'cancel': False}, r)
        if await pg.locator('#askDlg[open], dialog[open]').count(): await pg.keyboard.press('Enter')
        await pg.wait_for_timeout(200)
        check('…and the next question has its Cancel back', await pg.evaluate("!$('#askCancel').classList.contains('hidden')"))
        check('Merge another copy brings in their edit and keeps yours', 'Carduchians' in st['html'] and 'The fifth paragraph' in st['html'], st.get('st'))
        check('their new note comes in too, and a safety copy is kept first', st['note'] and st['safety'], st)
        refused = await pg.evaluate("""(async () => { const keep = P.id; P.id = 'p-not-this'; let msg = ''; const orig = window.ask; window.ask = async (t, m) => { msg = m; return true; }; await mergeCopy(new File([PK0], 'Old.anabasis')); window.ask = orig; P.id = keep; return msg; })()""")
        check('a copy of a different project is refused with a reason', 'different project' in refused, refused)
        # the command lives in the Export menu (where people look for it), and picks a file where there's no file-system picker
        await pg.evaluate("() => { window.showOpenFilePicker = undefined; document.querySelectorAll('dialog[open]').forEach(d => d.close()); }")
        await pg.click('#btnExport')
        async with pg.expect_file_chooser(timeout=5000) as fc: await pg.click('#exportMenu [data-x=mergecopy]')
        ch = await fc.value
        acc = await ch.element.get_attribute('accept')
        check('Export has Merge another copy of this project…, and it asks for a project file', acc == '.anabasis', acc)
        await ch.set_files([])
        ipad = await b.new_context(user_agent='Mozilla/5.0 (iPad; CPU OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1')
        pgi = await ipad.new_page(); await pgi.goto(URL); await pgi.wait_for_timeout(800)
        r = await pgi.evaluate("() => ({ open: $('#fileOpen').accept, merge: pickAccept('.anabasis'), csv: pickAccept('.csv') })")
        check('on an iPad, the project pickers don’t name .anabasis (Safari would grey the file out); others still filter', r == {'open': '', 'merge': '', 'csv': '.csv'}, r)
        await ipad.close()

        # ---- 9. a big book: time and size
        r = await pg.evaluate("""(() => {
          const Y = yReady(), para = i => `<p>Paragraph ${i}: the column moved on through the valley, counting the miles, the losses and the days, while scouts went ahead to look for the passes and the villages where food might be found.</p>`;
          const chapter = n => Array.from({ length: n }, (_, i) => para(i)).join('');
          const ch = chapter(160); // about 5,000 words
          let t = performance.now(); const y = crNewDoc(Y); crSync(y, ch); const first = performance.now() - t;
          const st0 = Y.encodeStateAsUpdate(y).length;
          t = performance.now(); crSync(y, ch.replace('Paragraph 80:', 'Paragraph eighty:')); const oneEdit = performance.now() - t;
          // 60 chapters, about 300,000 words, as one book
          t = performance.now(); let total = 0; for (let c = 0; c < 60; c++) { const yc = crNewDoc(Y); crSync(yc, ch); total += Y.encodeStateAsUpdate(yc).length; } const book = performance.now() - t;
          // after a long session: 500 edits to one chapter
          for (let k = 0; k < 500; k++) crSync(y, ch.replace(`Paragraph ${k % 160}:`, `Paragraph ${k % 160} (rev ${k}):`));
          const after = Y.encodeStateAsUpdate(y).length;
          const a = Y.encodeStateAsUpdate(y), m = (() => { const t2 = performance.now(); const yb = new Y.Doc(); Y.applyUpdate(yb, a); crSync(yb, crHTML(yb).replace('Paragraph 5', 'Paragraph five')); const r = crMergeDoc(a, Y.encodeStateAsUpdate(yb)); return performance.now() - t2; })();
          return { first, oneEdit, st0, textBytes: ch.length, book, total, after, merge: m };
        })()""")
        print('     timings:', {k: (round(v) if isinstance(v, float) else v) for k, v in r.items()})
        check('recording one edit in a 5,000-word chapter takes under 50 ms', r['oneEdit'] < 50, round(r['oneEdit']))
        check('a 300,000-word book is recorded from scratch in under 15 s (once, on first save)', r['book'] < 15000, round(r['book']))
        check('the record of a chapter is within twice its text', r['st0'] < 2 * r['textBytes'], (r['st0'], r['textBytes']))
        check('after 500 edits the record stays within four times the text (old edits are compacted)', r['after'] < 4 * r['textBytes'], (r['after'], r['textBytes']))
        check('merging two copies of a 5,000-word chapter takes under a second', r['merge'] < 1000, round(r['merge']))
        await b.close()
    check('no page errors', not errs, errs[:3])
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
