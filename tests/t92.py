"""3.0 structure tools: the manuscript map (sections by chapter with their counts; moving a section within a chapter
or to another, margin comments going with it, a safety draft first; moving a chapter; opening a section), the mind map
(keys, buttons, turning it into the plan; a hostile map from a file), the question grid (notes and plan questions), and
from WordStar: blocks (mark, move, copy, delete, undo), place markers across documents, going back, and the optional
Ctrl+K / Ctrl+Q keys."""
import asyncio
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from playwright.async_api import async_playwright

PREFS = "localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '9.9.9', autoBackup: false, instNever: true }))"
SETUP = """() => { const d1 = curDoc(); d1.title = 'Chapter 1'; d1.comments = [{ id: 'c_one', text: 'Check the date', author: 'Lee Chen', date: nowISO() }];
  editor.innerHTML = '<p>Cyrus gathered his army.</p><h2>Sardis</h2><p>The muster took months. TK numbers.</p><h3>The Greeks</h3><p>Ten thousand <span class="cmt" data-cmt="c_one">hoplites</span> came.</p><h2>Cunaxa</h2><p>The battle was won and lost in an afternoon.</p><h2>Aftermath</h2><p>The Persians offered terms.</p>';
  onEdit(); syncEditor(); const d2 = newDoc('Chapter 2', '<h2>The generals seized</h2><p>Tissaphernes invited them to a parley.</p>'); addDoc(d2); const d3 = newDoc('Chapter 3', '<h2>The sea</h2><p>Thalatta!</p>'); addDoc(d3);
  openDoc(d1.id); window.__d = [d1.id, d2.id, d3.id]; }"""
HEADS = "id => { const d = P.docs.find(x => x.id === id); if (d.id === curDocId) syncEditor(); const t = document.createElement('template'); t.innerHTML = d.html; return [...t.content.querySelectorAll('h2')].map(h => h.textContent); }"


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1360, 'height': 860}); await ctx.add_init_script(PREFS)
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200])); await pg.goto(URL); await pg.wait_for_timeout(1000)
        await pg.evaluate(SETUP)

        # ---- the manuscript map
        await pg.click('#tabOutline' if await pg.is_visible('#tabOutline') else '[data-tab=outline]'); await pg.click('#olMap'); await pg.wait_for_timeout(400)
        r = await pg.evaluate("""() => [...document.querySelectorAll('.cm-col')].map(c => ({ ch: c.querySelector('.cm-ch b').textContent, cards: [...c.querySelectorAll('.cm-card')].map(k => [k.querySelector('.cm-h b').textContent, k.classList.contains('pinned'), [...k.querySelectorAll('.cm-chip')].map(x => x.textContent).join('|'), [...k.querySelectorAll('.cm-subs li')].map(x => x.textContent).join('|')]) }))""")
        check('the manuscript map shows each chapter, its opening pinned, and a card per section', [c['ch'] for c in r] == ['Chapter 1', 'Chapter 2', 'Chapter 3'] and [k[0] for k in r[0]['cards']] == ['Opening', 'Sardis', 'Cunaxa', 'Aftermath'] and r[0]['cards'][0][1], r[0])
        check('…with words, citations, flags and claims, and the subheads inside', '1 flag' in r[0]['cards'][1][2] and 'words' in r[0]['cards'][1][2] and r[0]['cards'][1][3] == 'The Greeks', r[0]['cards'][1])
        snaps = await pg.evaluate("() => P.docs.find(d => d.id === window.__d[0]).snapshots.length")
        await pg.evaluate("() => { const c = [...document.querySelectorAll('.cm-col')][0].querySelectorAll('.cm-card')[2]; c.querySelector('[data-cm=up]').click(); }"); await pg.wait_for_timeout(300)
        r = await pg.evaluate(HEADS, await pg.evaluate("window.__d[0]"))
        check('↑ moves a section up within its chapter, with a safety draft first', r == ['Cunaxa', 'Sardis', 'Aftermath'] and await pg.evaluate("() => P.docs.find(d => d.id === window.__d[0]).snapshots.length") == snaps + 1, r)
        # move Sardis (with its subhead and margin comment) to Chapter 2
        await pg.evaluate("""() => { const c = [...document.querySelectorAll('.cm-col')][0].querySelectorAll('.cm-card')[2]; const s = c.querySelector('select[data-cm=to]'); s.value = window.__d[1]; s.dispatchEvent(new Event('change', { bubbles: true })); }"""); await pg.wait_for_timeout(300)
        r = await pg.evaluate("""() => { const [a, b2] = window.__d.map(id => P.docs.find(d => d.id === id)); syncEditor(); return { a: a.html.includes('Sardis'), b: b2.html.includes('<h3>The Greeks</h3>') && b2.html.includes('data-cmt="c_one"'), ca: a.comments.map(c => c.id), cb: (b2.comments || []).map(c => c.id), editor: editor.innerHTML.includes('Sardis') }; }""")
        check('Move to sends a section, subheads and all, to the end of another chapter', not r['a'] and r['b'] and not r['editor'], r)
        m = await pg.evaluate("() => ({ plan: planOn, view: PREFS.planView, cols: [...document.querySelectorAll('.cm-col')].map(c => c.querySelectorAll('.cm-card').length) })")
        check('…and the map stays open, showing the change', m == {'plan': True, 'view': 'map', 'cols': [3, 2, 1]}, m)
        check('…its margin comment goes with it', r['ca'] == [] and r['cb'] == ['c_one'], r)
        # drag a section (mouse) to before another in a third chapter
        await pg.evaluate("""() => { const cols = [...document.querySelectorAll('.cm-col')], from = cols[0].querySelectorAll('.cm-card')[1], to = cols[2].querySelectorAll('.cm-card')[0], dt = new DataTransfer();
            from.dispatchEvent(new DragEvent('dragstart', { bubbles: true, dataTransfer: dt })); to.dispatchEvent(new DragEvent('dragover', { bubbles: true, cancelable: true, dataTransfer: dt })); to.dispatchEvent(new DragEvent('drop', { bubbles: true, cancelable: true, dataTransfer: dt })); }"""); await pg.wait_for_timeout(300)
        r = await pg.evaluate(HEADS, await pg.evaluate("window.__d[2]"))
        check('dragging a card drops the section before another, in another chapter', r == ['Cunaxa', 'The sea'], r)
        await pg.evaluate("""() => { const cols = [...document.querySelectorAll('.cm-col')], dt = new DataTransfer(); cols[2].querySelector('.cm-ch').dispatchEvent(new DragEvent('dragstart', { bubbles: true, dataTransfer: dt }));
            cols[0].dispatchEvent(new DragEvent('dragover', { bubbles: true, cancelable: true, dataTransfer: dt })); cols[0].dispatchEvent(new DragEvent('drop', { bubbles: true, cancelable: true, dataTransfer: dt })); }"""); await pg.wait_for_timeout(300)
        r = await pg.evaluate("() => binderOrder().map(d => d.title)")
        check('dragging a chapter’s title moves the chapter in the book', r == ['Chapter 3', 'Chapter 1', 'Chapter 2'], r)
        await pg.evaluate("() => { const c = [...document.querySelectorAll('.cm-col')][2].querySelectorAll('.cm-card')[1]; c.click(); }"); await pg.wait_for_timeout(400)
        r = await pg.evaluate("() => ({ plan: planOn, doc: curDoc().title, at: getSelection().anchorNode && (getSelection().anchorNode.nodeType === 1 ? getSelection().anchorNode : getSelection().anchorNode.parentElement).closest('h2')?.textContent })")
        check('clicking a section opens its chapter at that heading', not r['plan'] and r['doc'] == 'Chapter 2' and r['at'] == 'Sardis', r)

        # ---- the mind map
        await pg.evaluate("() => openPlanView('mind')"); await pg.wait_for_timeout(300)
        await pg.click('#plArea .mm-n.d0'); await pg.keyboard.press('Control+A'); await pg.keyboard.type('The retreat')
        await pg.keyboard.press('Tab'); await pg.keyboard.type('Who led it')
        await pg.keyboard.press('Enter'); await pg.keyboard.type('The route north')
        await pg.keyboard.press('Tab'); await pg.keyboard.type('Armenian snow')
        await pg.keyboard.press('Enter'); await pg.keyboard.press('Backspace')  # an empty idea removed
        await pg.keyboard.press('Shift+Tab')  # Armenian snow out a level, beside The route north
        r = await pg.evaluate("() => { const N = MIND().nodes, by = id => N.find(n => n.id === id); return N.map(n => [n.text, n.parent ? by(n.parent).text : '']); }")
        check('the mind map: Tab grows an idea from one, Enter adds one beside, Backspace removes an empty one, Shift+Tab moves out', sorted(r) == sorted([['The retreat', ''], ['Who led it', 'The retreat'], ['The route north', 'The retreat'], ['Armenian snow', 'The retreat']]), r)
        r = await pg.evaluate("() => ({ lines: document.querySelectorAll('.mm-lines path').length, w: getComputedStyle(document.querySelector('.mm-lines')).width })")
        check('…drawn with a line from each idea to the one it grew from', r['lines'] == 3 and r['w'] != '16px', r)
        await pg.click('#plArea [data-mm-id] >> nth=1'); await pg.click('[data-mm=child]'); await pg.keyboard.type('Xenophon')
        await pg.click('[data-mm=outline]'); await pg.wait_for_timeout(300)
        r = await pg.evaluate("() => { const walk = (pid, d) => plKids(pid).flatMap(i => [[d, i.title, i.type], ...walk(i.id, d + 1)]); return { items: walk(plRoot(), 0), view: PREFS.planView }; }")
        check('…its buttons add ideas, and Make the outline turns it into plan items, nested the same way', r['view'] == 'outline' and [x[:2] for x in r['items']] == [[0, 'The retreat'], [1, 'Who led it'], [2, 'Xenophon'], [1, 'The route north'], [1, 'Armenian snow']], r)
        r = await pg.evaluate("""() => { P.mind = { nodes: [{ id: 'ok1', parent: '', text: 'Fine' }, { id: '"><img src=x onerror=alert(1)>', parent: '', text: 'x' }, { id: 'ok2', parent: 'ok1', text: { evil: 1 } }, null, { id: 'ok3', parent: 'bad"', text: 'y' }] }; openPlanView('mind');
            return { ids: MIND().nodes.map(n => n.id), text: MIND().nodes.map(n => n.text), img: !!document.querySelector('#plArea img') }; }""")
        check('a mind map from a file is read as untrusted: odd ids dropped, text kept as text', r['ids'] == ['ok1', 'ok2'] and r['text'] == ['Fine', '[object Object]'] and not r['img'], r)

        # ---- the question grid
        await pg.click('#olGrid'); await pg.wait_for_timeout(300)
        await pg.fill('#qgTopic', 'The retreat'); await pg.fill('#qg-who', 'Xenophon and the generals.'); await pg.fill('#qg-why', 'Cyrus died at Cunaxa.')
        n0 = await pg.evaluate("P.notes.length")
        await pg.click('[data-qgo=notes]'); await pg.click('[data-qgo=plan]'); await pg.wait_for_timeout(200)
        r = await pg.evaluate("() => ({ notes: P.notes.filter(n => (n.tags || []).includes('question grid')).map(n => n.title), qs: PLI().filter(i => i.type === 'question').map(i => i.title), kept: P.qgrid.a.who })")
        check('the question grid’s answers become notes and research questions, and stay in the grid', r['notes'] == ['Why: The retreat', 'Who: The retreat'] and r['qs'] == ['Who? Xenophon and the generals.', 'Why? Cyrus died at Cunaxa.'] and r['kept'] == 'Xenophon and the generals.', r)

        # ---- WordStar: blocks
        await pg.evaluate("() => { closePlan(); openDoc(window.__d[0]); editor.innerHTML = '<p>Alpha beta gamma.</p><p>Delta epsilon.</p><p>Zeta eta theta.</p>'; onEdit(); syncEditor(); }")
        at = "([p, o]) => { const t = editor.querySelectorAll('p')[p].firstChild, r = document.createRange(); r.setStart(t, o); r.collapse(true); const s = getSelection(); s.removeAllRanges(); s.addRange(r); editor.focus(); }"
        await pg.evaluate(at, [0, 6]); await pg.evaluate("() => wsMark(false)"); await pg.evaluate(at, [0, 17]); await pg.evaluate("() => wsMark(true)")
        r = await pg.evaluate("() => ({ chip: $('#wsChip').textContent, hl: CSS.highlights.has('ws-block'), text: wsBlock().toString() })")
        check('WordStar blocks: a start and an end mark a block, highlighted, its words counted', r['text'] == 'beta gamma.' and r['hl'] and r['chip'] == 'Block: 2 words', r)
        await pg.evaluate(at, [2, 15]); await pg.evaluate("() => wsCopy(false)")
        r = await pg.evaluate("() => [...editor.querySelectorAll('p')].map(p => p.textContent)")
        check('…Copy block puts a copy at the cursor', r == ['Alpha beta gamma.', 'Delta epsilon.', 'Zeta eta theta.beta gamma.'], r)
        await pg.evaluate("() => { editor.innerHTML = '<p>Alpha beta gamma.</p><p>Delta epsilon.</p><p>Zeta eta theta.</p>'; onEdit(); }")
        await pg.evaluate(at, [0, 6]); await pg.evaluate("() => wsMark(false)"); await pg.evaluate(at, [0, 17]); await pg.evaluate("() => wsMark(true)")
        await pg.evaluate(at, [1, 0]); await pg.evaluate("() => wsCopy(true)")
        r = await pg.evaluate("() => [...editor.querySelectorAll('p')].map(p => p.textContent)")
        check('…Move block takes it from where it was to the cursor', r[0].strip() == 'Alpha' and r[1].startswith('beta gamma.') and 'Delta epsilon.' in r[1], r)
        await pg.evaluate(at, [2, 0]); await pg.evaluate("() => wsMark(false)"); await pg.evaluate(at, [2, 5]); await pg.evaluate("() => wsMark(true)"); await pg.evaluate("() => wsDelete()")
        r1 = await pg.evaluate("() => editor.querySelectorAll('p')[2].textContent")
        await pg.evaluate("() => { editor.focus(); document.execCommand('undo'); }")
        r2 = await pg.evaluate("() => editor.querySelectorAll('p')[2].textContent")
        check('…Delete block removes it, and Undo brings it back', r1 == 'eta theta.' and r2 == 'Zeta eta theta.', (r1, r2))
        r = await pg.evaluate("() => { wsHide(); editor.innerHTML = '<p>One two.</p>'; onEdit(); const s = getSelection(); s.removeAllRanges(); return { chip: $('#wsChip').classList.contains('hidden'), hl: CSS.highlights.has('ws-block') }; }")
        check('…Unmark clears it', r['chip'] and not r['hl'], r)

        # ---- markers across documents, and going back
        await pg.evaluate("() => { editor.innerHTML = '<p>The first chapter, where a marker goes.</p>'; onEdit(); syncEditor(); }")
        await pg.evaluate(at, [0, 10]); await pg.evaluate("() => wsSetMark('3')")
        await pg.evaluate("() => openDoc(window.__d[2])"); await pg.wait_for_timeout(200); await pg.evaluate(at, [0, 2]); was = await pg.evaluate("() => wsOffset(wsCaret())"); await pg.evaluate("() => wsGoMark('3')"); await pg.wait_for_timeout(200)
        r = await pg.evaluate("() => ({ doc: curDoc().title, off: wsOffset(wsCaret()) })")
        await pg.evaluate("() => wsGoBack()"); await pg.wait_for_timeout(200)
        r2 = await pg.evaluate("() => ({ doc: curDoc().title, off: wsOffset(wsCaret()) })")
        check('place markers: going to one opens its chapter at the spot; Go back returns', r == {'doc': 'Chapter 1', 'off': 10} and r2 == {'doc': 'Chapter 3', 'off': was}, (r, r2))

        # ---- the keys: off by default (Ctrl+K is the command search); on, Ctrl+K and Ctrl+Q are WordStar's prefixes
        await pg.evaluate("() => openDoc(window.__d[0])"); await pg.evaluate(at, [0, 4]); await pg.keyboard.press('Control+k'); await pg.wait_for_timeout(200)
        pal = await pg.evaluate("$('#palDlg').open"); await pg.keyboard.press('Escape')
        await pg.evaluate("() => { openSettings(); }"); await pg.check('#stWsKeys'); await pg.click('#stOk')
        await pg.evaluate(at, [0, 4]); await pg.keyboard.press('Control+k'); await pg.keyboard.press('b'); await pg.evaluate(at, [0, 9]); await pg.keyboard.press('Control+k'); await pg.keyboard.press('k')
        blk = await pg.evaluate("() => wsBlock() && wsBlock().toString()")
        await pg.evaluate(at, [0, 20]); await pg.keyboard.press('Control+k'); await pg.keyboard.press('5'); await pg.evaluate(at, [0, 1]); await pg.keyboard.press('Control+q'); await pg.keyboard.press('5'); await pg.wait_for_timeout(100)
        mk = await pg.evaluate("() => wsOffset(wsCaret())")
        await pg.keyboard.press('Control+k'); await pg.keyboard.press('/'); await pg.wait_for_timeout(200)
        pal2 = await pg.evaluate("$('#palDlg').open"); await pg.keyboard.press('Escape')
        check('WordStar keys are off until chosen: Ctrl+K opens the command search', pal)
        check('…on, Ctrl+K B and K mark a block, Ctrl+K 5 sets a marker, Ctrl+Q 5 goes to it, Ctrl+K / opens the search', blk == 'first' and mk == 20 and pal2, (blk, mk, pal2))
        r = await pg.evaluate("() => settingsExport().areas.writing.wsKeys")
        check('…and the choice travels with your writing settings', r is True, r)
        # 3.0.1: a chapter's words on the map are counted as the document list counts them
        r = await pg.evaluate("() => P.docs.map(d => ({ list: docWords(d), map: cmSections(cmBox(d)).reduce((n, x) => n + cmStats(x.nodes).words, 0) }))")
        check('the map counts a chapter’s words as the document list does', all(x['list'] == x['map'] for x in r), r)
        await b.close()
    check('no page errors', not errs, errs)
    print('ALL PASS' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    raise SystemExit(0 if asyncio.run(main()) else 1)
