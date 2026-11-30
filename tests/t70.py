"""3.0 alpha, the research journal's Known and unknown: what you know (and how), what you only think, what you don't
know yet, and what turned out wrong; changes dated, logged and counted for the week; a document of it; a crafted
project file kept in bounds."""
import asyncio, json, sys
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
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:300])); pg.on('console', lambda m: errs.append('console: ' + m.text[:200]) if m.type == 'error' else None)
        await pg.goto(URL); await pg.wait_for_timeout(1500)
        await pg.evaluate("openJournal('known')"); await pg.wait_for_timeout(300)
        r = await pg.evaluate("({ nav: $$('#deskBody .j-side [role=tab] .t').map(x => x.textContent), cols: $$('#deskBody .k-col .k-h').map(h => h.childNodes[0].textContent.trim()) })")
        check('the journal has a Known and unknown section, next to Hypotheses', 'Known and unknown' in r['nav'] and r['nav'].index('Known and unknown') == r['nav'].index('Hypotheses') + 1, r['nav'])
        check('…with columns for what you know, think and don’t know yet', r['cols'] == ['I know', 'I think so', 'I don’t know yet'], r['cols'])
        # quick add, in each state
        for text, st in [('Where the army crossed the Kentrites', 'unknown'), ('The march took about a year', 'think'), ('Xenophon led the retreat after Cunaxa', 'know')]:
            await pg.fill('#kQuick', text); await pg.select_option('#kQuickSt', st); await pg.click('#kQuickGo'); await pg.wait_for_timeout(150)
        r = await pg.evaluate("jr().known.map(k => [k.state, k.text])")
        check('a line goes in under the state you pick', r == [['unknown', 'Where the army crossed the Kentrites'], ['think', 'The march took about a year'], ['know', 'Xenophon led the retreat after Cunaxa']], r)
        check('…and the field is ready for the next', await pg.evaluate("document.activeElement && document.activeElement.id === 'kQuick'"))
        # learning something: unknown → know, with how
        async def move(i, to, note):
            await pg.evaluate("([i, to]) => { const k = jr().known[i]; const r = $(`#deskBody .k-card[data-k='${k.id}'] .h-st input[value=${to}]`); r.checked = true; r.dispatchEvent(new Event('change', { bubbles: true })); }", [i, to])
            await pg.wait_for_timeout(200)
            await pg.fill('#askDlg input, #askDlg textarea', note) if await pg.locator('#askDlg input, #askDlg textarea').count() else None
            await pg.keyboard.press('Enter'); await pg.wait_for_timeout(250)
        await move(0, 'know', 'Anabasis 4.3, and the river survey')
        await move(1, 'wrong', 'It took about two years, counting the return')
        r = await pg.evaluate("({ k: jr().known.map(k => [k.state, k.how, k.history.length]), log: jr().log.filter(e => e.kind === 'auto').map(e => e.text), wk: kSince(7) })")
        check('learning something dates it and keeps how you know', r['k'][0] == ['know', 'Anabasis 4.3, and the river survey', 1], r['k'])
        check('…and the log says what you learned', any(t.startswith('Learned: “Where the army crossed the Kentrites”') for t in r['log']), r['log'])
        check('a belief that turned out wrong is kept, and logged', r['k'][1][0] == 'wrong' and any(t.startswith('Turned out wrong') for t in r['log']), r)
        check('the week counts what you learned and what turned out wrong', r['wk'] == {'learned': 1, 'confirmed': 0, 'wrong': 1}, r['wk'])
        summ = await pg.inner_text('#deskBody .j-main > p.small')
        check('…and the section says so', 'This week: learned 1, 1 turned out wrong' in summ, summ)
        check('a turned-out-wrong column appears once there is one', await pg.evaluate("$$('#deskBody .k-col .k-h').length") == 4)
        hist = await pg.evaluate("(() => { const c = $$('#deskBody .k-card')[0]; return c && c.querySelector('.h-hist') ? c.querySelector('.h-hist').textContent : ''; })()")
        check('each item shows how it changed', 'I don’t know yet → I know' in hist, hist)
        # the document
        await pg.click('#deskBody .j-head button'); await pg.wait_for_timeout(400)
        r = await pg.evaluate("({ t: curDoc().title, h: $$('#editor h2').map(h => h.textContent), txt: editor.textContent })")
        check('As a document: what we know, and what turned out wrong', r['t'] == 'What we know, and what we don’t' and 'What we know' in r['h'] and 'What turned out to be wrong' in r['h'] and 'Anabasis 4.3' in r['txt'], r)
        # survives saving, and a crafted file stays in bounds
        r = await pg.evaluate("""(() => { const o = JSON.parse(projectJSON()); o.journal.known.push({ id: 'x', text: 'y'.repeat(9000), state: '__proto__', history: [{ from: 'evil', to: 'know' }] }, 'not an object');
          const n = normalize(o), k = n.journal.known; return { n: k.length, last: [k[k.length - 1].state, k[k.length - 1].text.length, k[k.length - 1].history[0].from], first: k[0].state }; })()""")
        check('saved with the project; a crafted entry is kept in bounds', r == {'n': 4, 'last': ['unknown', 4000, 'unknown'], 'first': 'know'}, r)
        old = await pg.evaluate("(() => { const o = JSON.parse(projectJSON()); delete o.journal.known; return normalize(o).journal.known; })()")
        check('a project from before has an empty list', old == [], old)
        await b.close()
    check('no page errors', not errs, errs[:3])
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
