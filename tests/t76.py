"""3.0 Explain it plainly (the Feynman test) in the journal: the plain-language check (specialists' words, abbreviations,
long words and sentences, a reading grade), turning where you got stuck into an unknown, dated attempts, the document,
kept with the project, and hostile values from a file."""
import asyncio, json
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from playwright.async_api import async_playwright

JARGON = ('The hegemonic paradigm operationalizes deterrence through a multifaceted nexus of exogenous constraints that '
          'stakeholders leverage asymmetrically within the NATO framework to instantiate a robust escalatory ladder.')
PLAIN = 'Countries try to stop each other from attacking. They do it by making sure an attack would cost more than it gains. Friends promise to help each other.'


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1440, 'height': 900})
        await ctx.add_init_script("localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '9.9.9' }))")
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        await pg.goto(URL); await pg.wait_for_timeout(1500)

        await pg.evaluate("() => openJournal('plain')"); await pg.wait_for_timeout(300)
        r = await pg.evaluate("() => ({ nav: [...$$('.j-side [role=tab]')].some(t => /Explain it plainly/.test(t.textContent)), empty: !!$('#deskBody .desk-empty'), h: $('#deskBody .j-head h5').textContent })")
        check('the journal has an Explain it plainly section', r['nav'] and r['h'] == 'Explain it plainly' and r['empty'], r)
        await pg.fill('#fxQuick', 'Deterrence'); await pg.click('#fxQuickGo'); await pg.wait_for_timeout(200)
        check('Start adds an idea to explain, ready to write', await pg.evaluate("() => jr().plain.length === 1 && jr().plain[0].idea === 'Deterrence' && document.activeElement.dataset.ff === 'text'"))
        await pg.fill('#deskBody [data-ff=text]', JARGON); await pg.wait_for_timeout(400)
        r = await pg.evaluate("() => ({ sum: $('#deskBody .fx-sum').textContent, flags: [...$$('#deskBody .fx-flags li')].flatMap(l => [...l.querySelectorAll('b')].map(b => [l.className, b.textContent])) })")
        kinds = {k: [w for c, w in r['flags'] if c == 'fx-' + k] for k in ('jargon', 'acronym', 'long', 'sentence')}
        check('the check flags specialists’ words as you type', all(w in kinds['jargon'] for w in ('hegemonic', 'paradigm', 'nexus', 'stakeholders')), kinds)
        check('…abbreviations', 'NATO' in kinds['acronym'], kinds)
        check('…and long sentences', len(kinds['sentence']) == 1, kinds)
        check('…with a reading grade that says it’s hard going', 'hard going' in r['sum'], r['sum'])
        await pg.click('#deskBody [data-fxa=try]'); await pg.wait_for_timeout(200)
        await pg.fill('#deskBody [data-ff=text]', PLAIN); await pg.wait_for_timeout(400)
        r = await pg.evaluate("() => ({ sum: $('#deskBody .fx-sum').textContent, n: $$('#deskBody .fx-flags b').length, tries: jr().plain[0].tries })")
        check('a plain version is easy for a twelve-year-old, with nothing flagged', 'easy for a twelve-year-old' in r['sum'] and 'nothing flagged' in r['sum'] and r['n'] == 0, r['sum'])
        check('Save this attempt kept the first try, dated, with its grade', len(r['tries']) == 1 and r['tries'][0]['grade'] > 13 and r['tries'][0]['flags'] >= 6, r['tries'])
        check('…shown under Earlier attempts', await pg.evaluate("() => /Earlier attempts \\(1\\)/.test($('#deskBody .h-hist summary').textContent)"))

        # where you got stuck becomes an unknown
        await pg.click('#deskBody [data-fxa=gap]'); await pg.wait_for_timeout(200)
        check('Make the gap an unknown asks for the gap first', await pg.evaluate("() => document.activeElement.dataset.ff === 'stuck' && !(jr().known || []).length"))
        await pg.fill('#deskBody [data-ff=stuck]', 'why a promise to help is believed'); await pg.dispatch_event('#deskBody [data-ff=stuck]', 'change')
        await pg.click('#deskBody [data-fxa=gap]'); await pg.wait_for_timeout(200)
        r = await pg.evaluate("() => ({ k: jr().known.map(k => [k.state, k.text]), stuck: jr().plain[0].stuck, log: jr().log.filter(e => /Gap found/.test(e.text)).length })")
        check('…then adds it to Known and unknown as something you don’t know yet', r['k'] == [['unknown', 'Deterrence: why a promise to help is believed']] and r['stuck'] == '' and r['log'] == 1, r)

        # the document, and it's kept with the project
        await pg.evaluate("() => openJournal('plain')"); await pg.wait_for_timeout(200)
        await pg.click('#deskBody .j-head button'); await pg.wait_for_timeout(300)
        r = await pg.evaluate("() => { const d = curDoc(); return { t: d.title, h: d.html }; }")
        check('As a document makes “In plain words” with each idea', r['t'] == 'In plain words' and '<h2>Deterrence</h2>' in r['h'] and 'Countries try to stop' in r['h'], r)
        r = await pg.evaluate("() => { const o = normalize(JSON.parse(projectJSON())); return o.journal.plain.map(x => [x.idea, x.tries.length]); }")
        check('it’s saved with the project', r == [['Deterrence', 1]], r)

        # hostile file
        r = await pg.evaluate("""() => { const o = JSON.parse(projectJSON());
          o.journal.plain = [{ id: '<x>', idea: '<img src=x onerror=window.__x=1>', text: '<script>window.__x=2</script>', stuck: 5, tries: [{ at: 'never', text: {}, grade: 9e9, flags: -3 }, 'junk'] }, null, 'x'];
          P = normalize(o); openJournal('plain'); return { n: P.journal.plain.length, t: P.journal.plain[0].tries, x: window.__x || 0, imgs: $$('#deskBody img').length }; }""")
        await pg.wait_for_timeout(300)
        check('crafted entries in a file are cleaned and shown as text', r['n'] == 1 and r['t'][0]['grade'] == 30 and r['t'][0]['flags'] == 0 and r['t'][0]['text'] == '' and r['imgs'] == 0, r)
        check('…and nothing in them runs', await pg.evaluate("() => !window.__x"))
        await b.close()
    check('no page errors', not errs, errs[:3])
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
