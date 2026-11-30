"""3.0 QA pass. Every command in the command search is run on a phone in the dark theme, with an example project open,
and after each one the page is checked: no errors, nothing thrown, no dialog larger than the screen, no sideways
scrolling, nothing poking past the right edge, no button or field without a name. Every sidebar tab, research-desk
view and main screen is checked the same way on a phone, an upright tablet and a desktop, in both themes; the top bar
fits at every width with a long project title; and the page has no duplicate ids, broken label or ARIA references,
pictures without alt text or nameless dialogs."""
import asyncio, json
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from playwright.async_api import async_playwright

PREFS = "try { localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '9.9.9', autoBackup: false, instNever: true })); %s } catch (e) {}"
CHECK = r"""() => {
  const out = [], vw = innerWidth, vh = innerHeight;
  const se = document.scrollingElement; if (se.scrollWidth > vw + 2) out.push('page scrolls sideways: ' + se.scrollWidth + ' > ' + vw);
  document.querySelectorAll('dialog[open]').forEach(d => { const r = d.getBoundingClientRect();
    if (r.width > vw + 1 || r.left < -1 || r.right > vw + 1) out.push('#' + d.id + ' wider than the screen: ' + Math.round(r.left) + '..' + Math.round(r.right));
    if (r.height > vh + 1 || r.top < -1 || r.bottom > vh + 1) out.push('#' + d.id + ' taller than the screen: ' + Math.round(r.top) + '..' + Math.round(r.bottom));
    d.querySelectorAll('.body, .dlg, form, section').forEach(b => { if (b.scrollWidth > b.clientWidth + 4 && getComputedStyle(b).overflowX !== 'auto' && getComputedStyle(b).overflowX !== 'scroll') out.push('#' + d.id + ' ' + (b.className || b.nodeName) + ' content wider than its box: ' + b.scrollWidth + ' > ' + b.clientWidth); });
  });
  const vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden'; };
  const named = e => (e.getAttribute('aria-label') || e.getAttribute('title') || e.getAttribute('aria-labelledby') || (e.textContent || '').trim() || e.getAttribute('placeholder') || (e.id && document.querySelector('label[for="' + e.id + '"]')) || e.closest('label') || (e.querySelector && e.querySelector('img[alt]')) || '');
  const scope = document.querySelectorAll('dialog[open]').length ? [...document.querySelectorAll('dialog[open]')] : [document.body];
  scope.forEach(s => s.querySelectorAll('button, input:not([type=hidden]):not([type=file]), select, textarea, [role=button]').forEach(e => { if (vis(e) && !named(e)) out.push('unnamed ' + e.nodeName.toLowerCase() + (e.id ? '#' + e.id : '') + (e.className ? '.' + String(e.className).split(' ')[0] : '') + ' in ' + ((e.closest('[id]') || {}).id || '')); }));
  // anything visible poking past the right edge, unless something it sits in scrolls or clips it
  const clipped = e => { for (let a = e.parentElement; a && a !== document.body; a = a.parentElement) { const o = getComputedStyle(a).overflowX; if (o === 'auto' || o === 'scroll' || o === 'hidden' || o === 'clip') return true; } return false; };
  let pokes = 0; for (const e of document.querySelectorAll('body *')) { if (pokes > 3) break; if (!e.offsetWidth || !e.offsetHeight) continue; const r = e.getBoundingClientRect(); if (r.right > vw + 2 && r.left < vw && getComputedStyle(e).position !== 'fixed' && !clipped(e)) { const st = getComputedStyle(e); if (st.visibility === 'hidden' || st.opacity === '0') continue; out.push('past the right edge: ' + e.nodeName.toLowerCase() + (e.id ? '#' + e.id : '') + (e.className && typeof e.className === 'string' ? '.' + e.className.split(' ')[0] : '') + ' ' + Math.round(r.left) + '..' + Math.round(r.right) + ' in ' + ((e.closest('[id]') || {}).id || '')); pokes++; } }
  return [...new Set(out)].slice(0, 8);
}"""
RESET = r"""() => { document.querySelectorAll('dialog[open]').forEach(d => { try { d.close(); } catch (e) {} });
  for (const f of ['closeDesk', 'closeBoard', 'closePop', 'splitClose']) { try { window[f] && window[f](); } catch (e) {} }
  try { if (typeof showReader === 'function') showReader(false); } catch (e) {} try { padOpen(false); } catch (e) {}
  document.querySelectorAll('.popover, .menu-pop.open, .pop.open').forEach(p => p.classList.remove('open')); document.body.classList.remove('side-open'); }"""
STATIC = r"""() => {
          const ids = {}; document.querySelectorAll('[id]').forEach(e => ids[e.id] = (ids[e.id] || 0) + 1);
          const dup = Object.entries(ids).filter(x => x[1] > 1).map(x => x[0]);
          const has = id => !!document.getElementById(id);
          const labelFor = [...document.querySelectorAll('label[for]')].map(l => l.htmlFor).filter(id => !has(id));
          const refs = []; document.querySelectorAll('[aria-labelledby],[aria-describedby],[aria-controls]').forEach(e => ['aria-labelledby', 'aria-describedby', 'aria-controls'].forEach(a => (e.getAttribute(a) || '').split(/\\s+/).filter(Boolean).forEach(id => { if (!has(id)) refs.push(a + '=' + id + ' on ' + (e.id || e.nodeName)); })));
          const imgs = [...document.querySelectorAll('img:not([alt])')].map(i => (i.id || i.className || i.src.slice(0, 40)));
          const blank = [...document.querySelectorAll('a[target=_blank]')].filter(a => !/noopener|noreferrer/.test(a.rel)).map(a => a.href.slice(0, 60));
          const anchors = [...document.querySelectorAll('a[href^="#"]')].map(a => a.getAttribute('href')).filter(h => h.length > 1 && !/^#(clip|popout)/.test(h) && !has(h.slice(1)));
          const dlgNoName = [...document.querySelectorAll('dialog')].filter(d => !d.getAttribute('aria-label') && !d.getAttribute('aria-labelledby') && !d.querySelector('h3')).map(d => d.id);
          const btnType = [...document.querySelectorAll('form button:not([type])')].length;
          return { dup, labelFor, refs, imgs, blank, anchors, dlgNoName, btnType };
        }"""
SKIP = ('Start fresh', 'Install Anabasis', 'Open an example project')
VIEWS = ['about', 'claims', 'codes', 'data', 'grid', 'journal', 'lit', 'questions', 'review', 'revision', 'threads', 'translate']
TABS = ['docs', 'notes', 'outline', 'research', 'sources']


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        async def fresh(w, h, theme):
            ctx = await b.new_context(viewport={'width': w, 'height': h}, accept_downloads=True, is_mobile=w < 600, has_touch=w < 900)
            await ctx.add_init_script(PREFS % ("localStorage.setItem('commonplace.theme','dark');" if theme == 'dark' else ''))
            await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith(('file:', 'data:', 'blob:')) else r.abort())
            pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:200])); pg.on('dialog', lambda d: asyncio.ensure_future(d.dismiss()))
            await pg.goto(URL); await pg.wait_for_timeout(1000)
            await pg.evaluate("() => { window.ask = async () => true; openStarter('thesis'); }"); await pg.wait_for_timeout(1500)
            await pg.evaluate(RESET)
            await pg.evaluate("() => { window.print = () => {}; window.ask = async () => false; window.confirm = () => false; }")
            return ctx, pg, errs

        # ---- the page itself
        ctx, pg, errs = await fresh(1360, 860, 'light')
        r = await pg.evaluate(STATIC)
        check('no duplicate ids, broken label or ARIA references, pictures without alt text, or unsafe new-tab links', not any(r[k] for k in ('dup', 'labelFor', 'refs', 'imgs', 'blank', 'anchors')), r)
        check('every dialog has a name', not r['dlgNoName'], r['dlgNoName'])
        await ctx.close()

        # ---- every command, on a phone, dark
        ctx, pg, errs = await fresh(390, 844, 'dark')
        names = await pg.evaluate("() => COMMANDS.map(c => c[0])"); found = {}; ran = 0
        for i, name in enumerate(names):
            if any(name.startswith(s) for s in SKIP): continue
            e0 = len(errs); ran += 1
            await pg.evaluate("(i) => { try { const r = COMMANDS[i][1](); if (r && r.catch) r.catch(e => { window.__cmdErr = String(e); }); } catch (e) { window.__cmdErr = String(e && e.stack || e).slice(0, 300); } }", i)
            await pg.wait_for_timeout(400)
            probs = await pg.evaluate(CHECK); thrown = await pg.evaluate("() => { const e = window.__cmdErr; window.__cmdErr = ''; return e || ''; }")
            if errs[e0:] or thrown or probs: found[name] = errs[e0:][:2] + ([thrown] if thrown else []) + probs
            await pg.evaluate(RESET); await pg.keyboard.press('Escape')
        check(f'all {ran} commands run on a phone in the dark theme without an error, and leave nothing off the screen or unnamed', ran > 200 and not found, json.dumps(found)[:1500])
        await ctx.close()

        # ---- every tab, desk view and main screen at three sizes
        found = {}
        for w, h, theme in [(390, 844, 'light'), (768, 1024, 'dark'), (1360, 860, 'light')]:
            ctx, pg, errs = await fresh(w, h, theme)
            async def look(label, js, arg=None):
                e0 = len(errs); await pg.evaluate(js, arg); await pg.wait_for_timeout(350)
                p = await pg.evaluate(CHECK)
                if errs[e0:] or p: found[f'{w} {label}'] = errs[e0:][:2] + p
            for t in TABS: await look('tab ' + t, "(t) => { try { closeDesk(); } catch (e) {} switchTab(t); document.body.classList.add('side-open'); }", t)
            for v in VIEWS: await look('desk ' + v, "(v) => { document.body.classList.remove('side-open'); openDesk(v); }", v)
            for x in ['home', 'board', 'plan', 'reader']:
                await look(x, "(x) => { try { closeDesk(); } catch (e) {} if (x === 'home') openHome(); if (x === 'board') openBoard(); if (x === 'plan') openPlan(); if (x === 'reader') showReader(true); }", x)
                await pg.evaluate(RESET)
            await ctx.close()
        check('every tab, research-desk view and main screen fits on a phone, an upright tablet and a desktop', not found, json.dumps(found)[:1500])

        # ---- the top bar at every width, with a long title and unsaved changes showing
        over = {}
        for w in [600, 700, 768, 820, 900, 1024]:
            ctx, pg, errs = await fresh(w, 900, 'light')
            await pg.evaluate("() => { switchTab('docs'); document.body.classList.add('side-open'); markDirty(); }"); await pg.wait_for_timeout(400)
            r = await pg.evaluate("() => ({ sw: document.scrollingElement.scrollWidth, gear: Math.round(document.getElementById('btnSettings').getBoundingClientRect().right), more: !document.getElementById('topMoreWrap').classList.contains('pb-off'), state: document.getElementById('saveState').textContent })")
            if r['sw'] > w + 1 or r['gear'] > w: over[w] = r
            await ctx.close()
        check('the top bar fits at every width, with a long project title and “Unsaved changes” showing', not over, over)
        await b.close()
    print('ALL PASS' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    raise SystemExit(0 if asyncio.run(main()) else 1)
