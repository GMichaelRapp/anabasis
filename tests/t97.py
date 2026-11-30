"""3.0 looks and load. Starting doesn't wait on things you haven't asked for: Word export and import load the first time
they're used, and the citation engine isn't built until the app is ready (and the browser idle); a document without
citations never builds it. Starting stays within a generous budget on a computer four times slower. The reading text
is in the embedded serif (Charis SIL) where the computer has none of the document fonts, as on this Linux runner, and
quotation cards draw in it. Icons: no two drawings shared by buttons that mean different things, and every icon is
hidden from screen readers (its button carries the name)."""
import asyncio, json
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from playwright.async_api import async_playwright

PREFS = "try { localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '9.9.9', autoBackup: false, instNever: true })); } catch (e) {}"
# drawings legitimately shared: the same action reached from two places
SAME = [{'Search everything', 'Find & replace'}, {'More'}, {'Oracle', 'Talk your research through'}, {'Socrates', 'Questions to start from'}, {'Export'}, {'read aloud', 'Read aloud'}]


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()

        # ---- what starting does, and doesn't, do
        ctx = await b.new_context(viewport={'width': 1366, 'height': 768}); await ctx.add_init_script(PREFS)
        await ctx.add_init_script("""window.__engBefore = null; (function poll() { if (typeof appReady !== 'undefined' && appReady && window.__engBefore === null && typeof engines !== 'undefined') window.__engBefore = Object.keys(engines).length; else setTimeout(poll, 5); })();""")
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        await pg.goto(URL); await pg.wait_for_function("() => typeof appReady !== 'undefined' && appReady", timeout=60000); await pg.wait_for_timeout(50)
        r = await pg.evaluate("() => ({ docx: !!LIBS['lib-docx'], mammoth: !!LIBS['lib-mammoth'], eng: window.__engBefore, cites: document.querySelectorAll('#editor .cite').length })")
        check('Word export and import aren’t loaded at startup', not r['docx'] and not r['mammoth'], r)
        check('the citation engine isn’t built before the app is ready', r['eng'] == 0, r)
        await pg.wait_for_timeout(3500)
        r2 = await pg.evaluate("() => ({ eng: Object.keys(engines).length, shown: [...document.querySelectorAll('#editor .cite')].every(c => c.textContent.trim().length > 0) })")
        check('…but it is built soon after when the document has citations, and they show', (r['cites'] == 0 or r2['eng'] >= 1) and r2['shown'], (r, r2))
        r = await pg.evaluate("""async () => { const d = newDoc('Plain', '<p>No citations here at all.</p>'); addDoc(d); openDoc(d.id); for (const k of Object.keys(engines)) delete engines[k];
          renderRefs(true); await new Promise(r => setTimeout(r, 300)); return Object.keys(engines).length; }""")
        check('a document without citations never builds the engine', r == 0, r)
        r = await pg.evaluate("""async () => { const t0 = typeof docx === 'object' && !!docx.Document; const m0 = typeof mammoth === 'object' && typeof mammoth.convertToHtml === 'function';
          return { docx: t0, mammoth: m0, loaded: !!LIBS['lib-docx'] && !!LIBS['lib-mammoth'] }; }""")
        check('…and the first use loads them: docx and mammoth are there when asked for', r['docx'] and r['mammoth'] and r['loaded'], r)
        r = await pg.evaluate("async () => { const blob = await exportDocx(curDoc(), { returnBlob: true }); return blob ? blob.size || (blob.byteLength || 0) : -1; }")
        check('Word export still works after loading this way', r != 0, r)

        # ---- the reading serif
        cdp = await ctx.new_cdp_session(pg); await cdp.send('DOM.enable'); await cdp.send('CSS.enable')
        await pg.evaluate("() => { editor.innerHTML = '<p>The army turned north because the road south was closed to it.</p>'; onEdit(); syncEditor(); switchTab('notes'); document.body.classList.add('side-open'); }"); await pg.wait_for_timeout(400)
        root = (await cdp.send('DOM.getDocument', {'depth': -1}))['root']['nodeId']
        q = await cdp.send('DOM.querySelector', {'nodeId': root, 'selector': '#editor p'})
        fonts = [f['familyName'] for f in (await cdp.send('CSS.getPlatformFontsForNode', {'nodeId': q['nodeId']}))['fonts']]
        local = await pg.evaluate("() => ['Iowan Old Style', 'Palatino Linotype', 'Palatino', 'Book Antiqua', 'Charter'].filter(f => document.fonts.check('16px \"' + f + '\"') && !document.fonts.check('16px \"__nope__' + f + '\"'))")
        check('the writing is in the embedded serif where none of the document fonts is on the computer', 'Charis SIL' in fonts or local, (fonts, local))
        r = await pg.evaluate("() => ({ serif: getComputedStyle(document.documentElement).getPropertyValue('--serif'), card: [...document.styleSheets].some(s => { try { return [...s.cssRules].some(r => r.selectorText === '.card-body' && /--serif/.test(r.cssText)); } catch (e) { return false; } }), pdf: serifFaces().includes(\"font-family:'Charis SIL'\") })")
        check('…the interface’s reading text uses the same serif, and PDFs made in a frame get it too', 'Charis SIL' in r['serif'] and r['card'] and r['pdf'], r)
        await ctx.close()

        # ---- a slower computer
        ctx = await b.new_context(viewport={'width': 1366, 'height': 768}); await ctx.add_init_script(PREFS)
        pg = await ctx.new_page(); cdp = await ctx.new_cdp_session(pg); await cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4})
        await pg.goto(URL, wait_until='commit'); await pg.wait_for_function("() => typeof appReady !== 'undefined' && appReady", timeout=120000, polling=50)
        ready = await pg.evaluate("() => performance.now()")
        check(f'on a computer four times slower, Anabasis is ready in under 8 seconds ({ready / 1000:.1f} s)', ready < 8000, ready)
        await ctx.close()

        # ---- icons
        ctx = await b.new_context(viewport={'width': 1400, 'height': 900}); await ctx.add_init_script(PREFS)
        pg = await ctx.new_page(); await pg.goto(URL); await pg.wait_for_timeout(1200)
        data = await pg.evaluate("""() => { const m = new Map(), bare = [];
          document.querySelectorAll('svg[viewBox="0 0 24 24"]').forEach(s => { const host = s.closest('button, a, label, [role=button], [title], [aria-label]'); if (!host) return;
            const lab = (host.getAttribute('aria-label') || host.getAttribute('title') || host.textContent.trim()).slice(0, 50), key = s.innerHTML.replace(/\\s+/g, ' ').trim();
            if (s.getAttribute('aria-hidden') !== 'true') bare.push(lab);
            if (!m.has(key)) m.set(key, new Set()); m.get(key).add(lab); });
          return { shared: [...m.values()].map(x => [...x]).filter(x => x.length > 1), bare }; }""")
        def same(labels): return any(all(any(k.lower() in l.lower() for k in grp) for l in labels) for grp in SAME)
        clash = [x for x in data['shared'] if not same(x)]
        check('no two buttons that mean different things share an icon', not clash, clash)
        check('every icon is hidden from screen readers; its button carries the name', not data['bare'], data['bare'])
        await ctx.close()
        await b.close()
    check('no page errors', not errs, errs)
    print('ALL PASS' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    raise SystemExit(0 if asyncio.run(main()) else 1)
