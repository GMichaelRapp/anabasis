"""3.0 script tools: a screenplay's scenes with their length and cast, jumping to a scene, scene numbers on the page and
in exports, a clean copy for the cast, sides for one character or all dialogue, a shot list; for video and podcast
scripts a rundown with each cue's time; the interview rundown and short video templates; hostile text stays text."""
import asyncio, zipfile
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from playwright.async_api import async_playwright

SCRIPT = ('<p class="sp-trans">FADE IN:</p>'
          '<p class="sp-scene">INT. ARCHIVE - NIGHT</p><p class="sp-action">Dust. A single lamp. DANA WHITFIELD reads a ledger<span class="flag" data-kind="tk" data-note="which ledger?">TK</span>.</p>'
          '<p class="sp-char">DANA</p><p class="sp-paren">quietly</p><p class="sp-dial">This was never <ins class="sg" data-sg="s1">meant</ins><del class="sg" data-sg="s1">supposed</del> to be found.</p>'
          '<p class="sp-char">LEE (V.O.)</p><p class="sp-dial">Then why keep it?</p>'
          '<p class="sp-scene">EXT. HARBOR - DAWN</p><p class="sp-shot">WIDE ON the cranes</p><p class="sp-action">Lee waits by the water with <b>&lt;img src=x onerror=window.__x=1&gt;</b>.</p>'
          '<p class="sp-char">LEE</p><p class="sp-dial">You found it.</p><p class="sp-char">DANA</p><p class="sp-dial">I found all of it.</p>'
          '<p class="sp-scene">INT. CAR - MOVING</p><p class="sp-action">' + 'They drive in silence past the shuttered warehouses and the empty quay. ' * 12 + '</p>')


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
        await pg.evaluate("h => { const d = newScreenplay('The Ledger'); d.html = h; addDoc(d); renderDocList(); openDoc(d.id); }", SCRIPT); await pg.wait_for_timeout(300)
        check('a screenplay shows a Scenes button', await pg.evaluate("!$('#spTools').classList.contains('hidden')"))
        await pg.click('#spTools'); await pg.wait_for_timeout(200)
        r = await pg.evaluate("() => ({ sum: $('#scrBody p').textContent, rows: [...$$('#scrBody .scr-row')].map(x => [x.querySelector('.scr-n').textContent, x.querySelector('.scr-h').textContent, x.querySelector('.scr-c').textContent, x.querySelector('.scr-t').textContent]) })")
        check('Script tools lists the scenes, numbered', [x[1] for x in r['rows'] if x[0]] == ['INT. ARCHIVE - NIGHT', 'EXT. HARBOR - DAWN', 'INT. CAR - MOVING'], r)
        check('…with who’s in each (voice-over and extensions folded in)', r['rows'][0][2] == 'DANA, LEE' and r['rows'][1][2] == 'LEE, DANA' and r['rows'][2][2] == '', r['rows'])
        check('…and each scene’s length, the long one longest', all('pp' in x[3] for x in r['rows']) and float(r['rows'][-1][3].split()[0]) > float(r['rows'][1][3].split()[0]), r['rows'])
        check('…and the total at a page a minute', '3 scenes, about' in r['sum'] and 'on screen' in r['sum'], r['sum'])
        await pg.click('#scrBody .scr-row:nth-child(2)'); await pg.wait_for_timeout(200)
        check('choosing a scene goes to it', await pg.evaluate("() => { const s = getSelection(); return !$('#scrDlg').open && s.anchorNode && (s.anchorNode.nodeType === 3 ? s.anchorNode.parentElement : s.anchorNode).closest('p').textContent === 'EXT. HARBOR - DAWN'; }"))

        # scene numbers
        await pg.click('#spTools'); await pg.click('#scrNums'); await pg.evaluate("() => $('#scrDlg').close()")
        r = await pg.evaluate("() => ({ on: curDoc().layout.sceneNums, cls: $('#page').classList.contains('scene-nums'), before: getComputedStyle(editor.querySelectorAll('p.sp-scene')[1], '::before').content })")
        check('Number the scenes numbers them on the page', r['on'] and r['cls'] and 'counter(spscene)' in r['before'], r)
        md = await pg.evaluate("() => buildExport(curDoc(), 'md').md || ''")
        html = await pg.evaluate("() => { const x = buildExport(curDoc(), 'html'); return x.body || x.html || ''; }")
        check('…and in exports, both sides as scripts number them', '2.  EXT. HARBOR - DAWN  2.' in html, html[:400])

        # copies
        n0 = await pg.evaluate("P.docs.length")
        await pg.click('#spTools'); await pg.click('#scrBody [data-mk=clean]'); await pg.wait_for_timeout(300)
        r = await pg.evaluate("() => { const d = curDoc(); return { t: d.title, form: d.form, h: d.html, x: window.__x || 0 }; }")
        check('Clean copy for the cast is a new screenplay document', r['t'] == 'The Ledger (clean copy)' and r['form'] == 'screenplay', r['t'])
        check('…with no flags, and suggestions accepted', 'class="flag"' not in r['h'] and 'TK' not in r['h'] and 'meant to be found' in r['h'] and 'supposed' not in r['h'] and '<ins' not in r['h'], r['h'][:600])
        check('…and hostile text still just text', '&lt;img' in r['h'] and not r['x'], r['h'])
        await pg.evaluate("() => openDoc(P.docs.find(d => d.title === 'The Ledger').id)")
        await pg.click('#spTools'); await pg.select_option('#scrWho', 'LEE'); await pg.click('#scrBody [data-mk=sides]'); await pg.wait_for_timeout(300)
        r = await pg.evaluate("() => ({ t: curDoc().title, ps: [...editor.querySelectorAll('p')].map(p => p.className.replace(/.*sp-/, '') + ':' + p.textContent) })")
        check('Sides for one character: their lines, with the scene and the cue before each', r['t'] == 'The Ledger: sides for LEE' and 'char:LEE (V.O.)' in r['ps'] and 'dial:Then why keep it?' in r['ps'] and 'dial:You found it.' in r['ps'] and 'scene:INT. ARCHIVE - NIGHT' in r['ps'] and 'dial:I found all of it.' not in r['ps'] and 'dial:This was never meant to be found.' in r['ps'], r['ps'])
        await pg.evaluate("() => openDoc(P.docs.find(d => d.title === 'The Ledger').id)")
        await pg.click('#spTools'); await pg.click('#scrBody [data-mk=shots]'); await pg.wait_for_timeout(300)
        r = await pg.evaluate("() => ({ t: curDoc().title, form: curDoc().form || '', h2: [...editor.querySelectorAll('h2')].map(h => h.textContent), rows: [...editor.querySelectorAll('tr')].map(r => r.cells[0].textContent + '|' + r.cells[1].textContent.slice(0, 20)) })")
        check('Shot list: scene by scene, a row for each shot and action', r['t'] == 'The Ledger: shot list' and r['form'] != 'screenplay' and r['h2'] == ['1. INT. ARCHIVE - NIGHT', '2. EXT. HARBOR - DAWN', '3. INT. CAR - MOVING'] and '2A|WIDE ON the cranes' in r['rows'] and '2B|Lee waits by the wat' in r['rows'], r)
        check('…and the copies were added as documents', await pg.evaluate("P.docs.length") == n0 + 3)

        # video script: rundown
        await pg.evaluate("""() => { const d = newDoc('Explainer', '<h2>Cold open</h2><p><b>HOOK:</b> One ship changed everything.</p><p><b>VO:</b> ' + 'word '.repeat(150) + '</p><p><b>GFX:</b> Map of the strait.</p><p>Plain narration with no cue.</p>'); addDoc(d); d.layout.script = { on: true, wpm: 150 }; renderDocList(); openDoc(d.id); }""")
        await pg.wait_for_timeout(300)
        check('a script in script mode has Rundown and copies', await pg.evaluate("!$('#scriptBar').classList.contains('hidden')"))
        await pg.click('#scTools'); await pg.wait_for_timeout(200)
        check('…which gives its running time', '1:' in await pg.inner_text('#scrBody p'))
        await pg.click('#scrBody [data-mk=rundown]'); await pg.wait_for_timeout(300)
        r = await pg.evaluate("() => ({ t: curDoc().title, rows: [...editor.querySelectorAll('tr')].slice(1).map(r => [...r.cells].map(c => c.textContent.slice(0, 24))) })")
        check('Rundown: every cue with its start time', r['t'] == 'Explainer: rundown' and [x[1] for x in r['rows']] == ['SECTION', 'HOOK', 'VO', 'GFX', ''] and r['rows'][1][2] == 'One ship changed everyth' and r['rows'][0][0] == '0:00' and r['rows'][3][0] == '1:03', r['rows'])

        # templates
        names = await pg.evaluate("() => { openTemplates(); return [...$$('#tplList .tpl b')].map(b => b.textContent); }")
        check('Templates has an interview rundown and a 60-second video script', 'Interview rundown' in names and 'Short video (60 seconds)' in names, names)
        await pg.evaluate("() => $('#tplDlg').close()")
        await b.close()
    check('no page errors', not errs, errs[:3])
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
