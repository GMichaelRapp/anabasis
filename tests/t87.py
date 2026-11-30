"""3.0 phones and tablets: on a touch screen, a held card is picked up and moved while a swipe scrolls the board;
the plan's outline can be indented and reordered with buttons (no Tab key on a phone keyboard); what a mouse finds by
hovering is always there; bars and typewriter scrolling keep above the on-screen keyboard; Connections and Project
home fit a phone."""
import asyncio
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from playwright.async_api import async_playwright

PREFS = "localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '9.9.9', autoBackup: false, instNever: true }))"


async def touch(cdp, kind, x, y):
    await cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [] if kind == 'touchEnd' else [{'x': x, 'y': y}]})


async def drag(pg, cdp, x0, y0, x1, y1, hold=0, steps=12):
    await touch(cdp, 'touchStart', x0, y0)
    if hold: await pg.wait_for_timeout(hold)
    for i in range(1, steps + 1):
        await touch(cdp, 'touchMove', x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps); await pg.wait_for_timeout(16)
    await touch(cdp, 'touchEnd', x1, y1); await pg.wait_for_timeout(300)


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
        await ctx.add_init_script(PREFS)
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        await pg.goto(URL); await pg.wait_for_timeout(1000)
        cdp = await ctx.new_cdp_session(pg)

        # ---- the board: a swipe that starts on a card scrolls; a held card moves
        await pg.evaluate("""() => { for (let i = 0; i < 14; i++) P.notes.push(Object.assign(newNote(), { title: 'Card ' + i, body: 'Body text for card ' + i + ' that runs a line or two.' }));
          P.piles.push({ id: 'pl_keep', name: 'Keep' }); P.notes.find(n => n.title === 'Card 0').pile = 'pl_keep'; openBoard(); }""")
        await pg.wait_for_timeout(500)
        r = await pg.evaluate("() => { const c = document.querySelector('#bdArea .bd-col .card'), r = c.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2, ta: getComputedStyle(c).touchAction, colact: getComputedStyle(document.querySelector('.bd-col .col-act')).display }; }")
        check('cards let a finger scroll the board (touch-action manipulation), and column actions show without hovering', r['ta'] == 'manipulation' and r['colact'] == 'flex', r)
        before = await pg.evaluate("() => ({ top: document.querySelector('.bd-cards').scrollTop, piles: P.notes.map(n => n.pile).join(',') })")
        await drag(pg, cdp, r['x'], r['y'] + 200, r['x'], r['y'] - 150)
        after = await pg.evaluate("() => ({ top: document.querySelector('.bd-cards').scrollTop, piles: P.notes.map(n => n.pile).join(','), ghost: !!document.querySelector('.ghost-card'), open: document.querySelector('#bdArea .card.open') !== null })")
        check('a quick swipe starting on a card scrolls the column and moves nothing', after['top'] > before['top'] + 50 and after['piles'] == before['piles'] and not after['ghost'], (before, after))
        await pg.wait_for_timeout(1500)  # let the swipe's momentum run out
        r = await pg.evaluate("""() => { const sc = document.querySelector('.bd-cards'); sc.scrollTop = 0; const c = [...document.querySelectorAll('#bdArea .card')].find(x => /Card 3\\b/.test(x.textContent)), r = c.getBoundingClientRect();
          const keep = [...document.querySelectorAll('#bdArea .bd-col')].find(x => x.dataset.key === 'pl_keep'); keep.scrollIntoView({ inline: 'center' }); const k = keep.getBoundingClientRect(); c.scrollIntoView({ block: 'center' });
          const r2 = c.getBoundingClientRect(); return { x: r2.left + r2.width / 2, y: r2.top + r2.height / 2, kx: k.left + k.width / 2, ky: k.top + 80, id: c.dataset.id }; }""")
        # the Keep column is beside Unsorted; on a 390-wide screen move the card to its visible part
        r = await pg.evaluate("""id => { const area = document.querySelector('#bdArea'); area.scrollLeft = 0; const c = document.querySelector(`#bdArea .card[data-id="${id}"]`), rc = c.getBoundingClientRect();
          const keep = [...document.querySelectorAll('#bdArea .bd-col')].find(x => x.dataset.key === 'pl_keep').getBoundingClientRect();
          return { x: rc.left + rc.width / 2, y: rc.top + rc.height / 2, kx: Math.min(keep.left + 30, innerWidth - 10), ky: keep.top + 60, id }; }""", r['id'])
        await drag(pg, cdp, r['x'], r['y'], r['kx'], r['ky'], hold=450, steps=16)
        moved = await pg.evaluate("id => P.notes.find(n => n.id === id).pile", r['id'])
        check('holding a card for a moment picks it up, and it moves to another pile', moved == 'pl_keep', (moved, r))
        await pg.evaluate("() => closeBoard && closeBoard()")

        # ---- the plan's outline: buttons for Tab, Shift+Tab and Alt+↑/↓
        await pg.evaluate("""() => { P.plan = { hoist: '', items: [] }; const root = plRoot(); const a = plNewItem(root), b2 = plNewItem(root, a.id), c = plNewItem(root, b2.id); a.title = 'Alpha'; b2.title = 'Beta'; c.title = 'Gamma';
          PREFS.planView = 'outline'; openPlan(); plSelect(b2.id); window.__ids = [a.id, b2.id, c.id]; }""")
        await pg.wait_for_timeout(400)
        vis = await pg.evaluate("() => { const row = document.querySelector('#plArea .pl-row.sel'); return { acts: getComputedStyle(row.querySelector('.pl-tacts')).display, grip: getComputedStyle(row.querySelector('.pl-grip')).visibility, others: [...document.querySelectorAll('#plArea .pl-row:not(.sel) .pl-tacts')].every(x => getComputedStyle(x).display === 'none') }; }")
        check('the selected outline item shows ⇤ ⇥ ↑ ↓, and the drag grip shows without hovering', vis['acts'] in ('flex', 'inline-flex') and vis['grip'] == 'visible' and vis['others'], vis)
        tree = "() => { const [a, b2, c] = window.__ids.map(plItem); return [b2.parent === a.id, plKids(plRoot()).map(x => x.title).join(',')]; }"
        await pg.tap('#plArea .pl-row.sel [data-plt=in]'); await pg.wait_for_timeout(200)
        r1 = await pg.evaluate(tree)
        await pg.tap('#plArea .pl-row.sel [data-plt=out]'); await pg.wait_for_timeout(200)
        r2 = await pg.evaluate(tree)
        await pg.tap('#plArea .pl-row.sel [data-plt=up]'); await pg.wait_for_timeout(200)
        r3 = await pg.evaluate(tree)
        await pg.tap('#plArea .pl-row.sel [data-plt=down]'); await pg.wait_for_timeout(200); await pg.tap('#plArea .pl-row.sel [data-plt=down]'); await pg.wait_for_timeout(200)
        r4 = await pg.evaluate(tree)
        shut = await pg.evaluate("() => !document.querySelector('#panel') || document.querySelector('#panel').classList.contains('hidden') || getComputedStyle(document.querySelector('#panel')).display === 'none' || panelState?.kind !== 'plan'")
        await pg.tap('#plArea .pl-row.sel [data-plt=info]'); await pg.wait_for_timeout(300)
        info = await pg.evaluate("() => panelState?.kind === 'plan' && panelState.id === window.__ids[1]")
        check('on a phone, choosing an item doesn’t cover the outline with its details; ⓘ opens them', shut and info, (shut, info))
        check('⇥ puts it inside the item above, ⇤ takes it back out', r1 == [True, 'Alpha,Gamma'] and r2[0] is False and r2[1] == 'Alpha,Beta,Gamma', (r1, r2))
        check('↑ and ↓ move it among its neighbors', r3[1] == 'Beta,Alpha,Gamma' and r4[1] == 'Alpha,Gamma,Beta', (r3, r4))
        await pg.evaluate("() => closePlan && closePlan()")

        # ---- the on-screen keyboard
        r = await pg.evaluate("""async () => { const real = window.visualViewport; Object.defineProperty(window, 'visualViewport', { configurable: true, value: { height: innerHeight - 330, offsetTop: 0, width: innerWidth, addEventListener() {} } });
          kbTrack(); toast('Over the keyboard'); await new Promise(r => setTimeout(r, 400)); const t = document.querySelector('#toast'); const out = { kb: getComputedStyle(document.documentElement).getPropertyValue('--kb').trim(), up: document.body.classList.contains('kb-up'),
            toast: Math.round(innerHeight - t.getBoundingClientRect().bottom), pad: getComputedStyle(document.querySelector('#scroller')).paddingBottom };
          Object.defineProperty(window, 'visualViewport', { configurable: true, value: { height: innerHeight, offsetTop: 0, width: innerWidth, addEventListener() {} } }); kbTrack();
          out.down = [getComputedStyle(document.documentElement).getPropertyValue('--kb').trim(), document.body.classList.contains('kb-up')];
          Object.defineProperty(window, 'visualViewport', { configurable: true, value: real }); return out; }""")
        check('with the keyboard up, Anabasis knows how much it covers', r['kb'] == '330px' and r['up'] and r['down'] == ['0px', False], r)
        check('…messages sit above it, and the page can scroll its last lines clear of it', r['toast'] >= 330 and int(float(r['pad'][:-2])) >= 370, r)
        r = await pg.evaluate("""async () => { PREFS.typewriter = true; PREFS.twAlways = true; applyWritingView(); editor.innerHTML = Array.from({ length: 60 }, (_, i) => `<p>Line ${i} of a long draft, enough words to fill a phone screen line.</p>`).join(''); onEdit();
          const real = window.visualViewport; Object.defineProperty(window, 'visualViewport', { configurable: true, value: { height: innerHeight - 330, offsetTop: 0, width: innerWidth, addEventListener() {} } }); kbTrack();
          const p = editor.querySelectorAll('p')[40], rg = document.createRange(); rg.setStart(p.firstChild, 3); rg.collapse(true); getSelection().removeAllRanges(); getSelection().addRange(rg);
          focusTrack(); await new Promise(r => setTimeout(r, 700)); const y = p.getBoundingClientRect().top, seen = innerHeight - 330;
          Object.defineProperty(window, 'visualViewport', { configurable: true, value: real }); kbTrack(); PREFS.twAlways = false; applyWritingView(); return { y: Math.round(y), seen }; }""")
        check('typewriter scrolling keeps the line you’re on in the part of the page above the keyboard', 0 < r['y'] < r['seen'] - 40, r)

        # ---- Connections and Project home on a phone
        await pg.evaluate("() => { P.notes[0].body += ' [[' + P.notes[1].title + ']]'; openGraph(); }"); await pg.wait_for_timeout(500)
        r = await pg.evaluate("() => ({ vb: $('#grSvg').getAttribute('viewBox'), cols: getComputedStyle($('#grTop')).columnCount, scale: $('#grSvg').getBoundingClientRect().width / 420 })")
        check('Connections draws a tall graph on a phone, so names stay readable, and lists the most connected in one column', r['vb'] == '0 0 420 620' and r['cols'] in ('1', 'auto') and r['scale'] > 0.75, r)
        await pg.evaluate("() => { $('#graphDlg').close(); openHome(); }"); await pg.wait_for_timeout(600)
        r = await pg.evaluate("() => { const ids = ['hmBack', 'hmProjects', 'hmOpen', 'hmNew'], rs = ids.map(i => $('#' + i).getBoundingClientRect()); return { tops: rs.map(x => Math.round(x.top)), right: Math.round(Math.max(...rs.map(x => x.right))), w: innerWidth, open: $('#hmOpen').textContent }; }")
        check('Project home’s buttons fit on one row on a phone', len(set(r['tops'])) == 1 and r['right'] <= r['w'], r)
        await ctx.close()

        # ---- a computer: unchanged
        ctx = await b.new_context(viewport={'width': 1280, 'height': 860}); await ctx.add_init_script(PREFS)
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200])); await pg.goto(URL); await pg.wait_for_timeout(900)
        await pg.evaluate("""() => { P.plan = { hoist: '', items: [] }; const root = plRoot(); const a = plNewItem(root), b2 = plNewItem(root, a.id); a.title = 'Alpha'; b2.title = 'Beta'; PREFS.planView = 'outline'; openPlan(); plSelect(b2.id); plFocus(b2.id); window.__b = b2.id; }""")
        await pg.wait_for_timeout(300)
        r = await pg.evaluate("() => ({ acts: getComputedStyle(document.querySelector('#plArea .pl-row.sel .pl-tacts')).display, grip: getComputedStyle(document.querySelector('#plArea .pl-row.sel .pl-grip')).visibility })")
        await pg.keyboard.press('Tab'); await pg.wait_for_timeout(200)
        nested = await pg.evaluate("() => plItem(window.__b).parent !== plRoot()")
        check('with a mouse, the outline buttons and grip stay out of the way, and Tab still indents', r == {'acts': 'none', 'grip': 'hidden'} and nested, (r, nested))
        r = await pg.evaluate("() => { openGraph(); return $('#grSvg').getAttribute('viewBox'); }")
        check('…and Connections keeps its wide drawing', r == '0 0 900 600', r)
        await b.close()
    check('no page errors', not errs, errs)
    print('ALL PASS' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    raise SystemExit(0 if asyncio.run(main()) else 1)
