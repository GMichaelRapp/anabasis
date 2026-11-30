"""3.0 a lighter Quartermaster ledger and compacting merge records: a change inside one paragraph is kept as just that
change; saved files leave out the ledger's cached text and rebuild it from the chain; the report's replay follows both
kinds of entry; compacting the merge records shrinks them, checks the text unchanged, adds a receipt to the ledger's chain
that the report mentions, and a copy made before can't be merged into it by mistake."""
import asyncio, base64, json, re
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL, OUT
from playwright.async_api import async_playwright

PREFS = "localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '9.9.9', autoBackup: false, instNever: true }))"
PKG = "async () => { const u = await projectPackage(); let s = ''; new Uint8Array(u).forEach(c => s += String.fromCharCode(c)); return btoa(s); }"


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1280, 'height': 860}, accept_downloads=True); await ctx.add_init_script(PREFS)
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200])); await pg.goto(URL); await pg.wait_for_timeout(1000)

        # ---- an afternoon of writing into one long paragraph, snapshot by snapshot
        r = await pg.evaluate("""() => { const d = curDoc(); d.title = 'Anabasis IV'; editor.innerHTML = '<p>The march north began in the snow.</p><p>' + 'The Carduchians rolled stones down on the column from the heights above the road. '.repeat(12) + '</p><p>The end.</p>'; onEdit(); syncEditor();
            d.ledger = { v: 1, on: true, events: [], head: '', last: [], text: qmQuick(''), size: 0 }; qmAppend(d, 'start', { doc: d.id, project: P.id }); qmSnap(d, { pre: 1 });
            let full = 0; const p = editor.querySelectorAll('p')[1];
            for (let i = 0; i < 60; i++) { p.append(` Word ${i} added.`); if (i % 7 === 3) p.firstChild.data = p.firstChild.data.replace('stones', i % 2 ? 'rocks' : 'stones'); syncEditor(); qmSnap(d); full += p.textContent.trim().length; }
            const E = d.ledger.events, size = E.filter(e => e.k === 'edit' || e.k === 'snap').reduce((n, e) => n + JSON.stringify(e.d).length, 0);
            return { kinds: [...new Set(E.map(e => e.k))], edits: E.filter(e => e.k === 'edit').length, size, full, same: qmReplay(d.ledger).join('\\n') === qmParasOf(d).join('\\n'), ok: qmVerify(d).ok }; }""")
        check('a change inside one paragraph is kept as just that change', r['edits'] >= 55 and 'edit' in r['kinds'], r)
        check('…a fraction of the size of keeping the whole paragraph each time', r['size'] * 8 < r['full'], r)
        check('…and replaying the ledger still rebuilds the text exactly, chain intact', r['same'] and r['ok'], r)
        r = await pg.evaluate("""() => { const d = curDoc(); editor.insertAdjacentHTML('beforeend', '<p>A new paragraph at the end.</p>'); syncEditor(); qmSnap(d); const e = d.ledger.events.slice(-1)[0]; return [e.k, e.d.s]; }""")
        check('a new paragraph is still kept whole', r[0] == 'snap' and r[1] == ['A new paragraph at the end.'], r)

        # ---- saved files leave out the cached text; reopened, it's rebuilt from the chain
        r = await pg.evaluate("""async () => { const t = projectJSON(), o = JSON.parse(t), L = o.docs[0].ledger; const inMem = JSON.stringify(curDoc().ledger).length;
            await loadProjectText(t, null, 'x.json'); await new Promise(r => setTimeout(r, 400)); const d = curDoc();
            const same = qmPrev(d.ledger).join('\\n') === qmParasOf(d).join('\\n'); editor.querySelectorAll('p')[1].append(' After reopening.'); syncEditor(); qmSnap(d);
            return { hasLast: 'last' in L, hasText: 'text' in L, saved: JSON.stringify(L).length, inMem, same, ok: qmVerify(d).ok, again: qmReplay(d.ledger).join('\\n') === qmParasOf(d).join('\\n') }; }""")
        check('a saved file leaves out the ledger’s copy of the text', not r['hasLast'] and not r['hasText'] and r['saved'] < r['inMem'], r)
        check('…reopened, it’s rebuilt from the chain, and the ledger carries on intact', r['same'] and r['ok'] and r['again'], r)

        # ---- hostile edit entries are dropped when read back
        r = await pg.evaluate("""() => { const base = { t: nowISO(), p: '' }; const bad = [{ k: 'edit', d: { a: 0, o: -1, x: 0, s: 'x', w: 1 } }, { k: 'edit', d: { a: 0, o: 0, x: 0, s: ['x'], w: 1 } }, { k: 'edit', d: { a: 0, o: 0, x: 0, s: 'x', w: 1, html: '<img>' } },
            { k: 'compact', d: { before: 'a'.repeat(64), after: 'b'.repeat(64), ledger: '', bytes: [1, 1], clients: 1 } }, { k: 'edit', d: { a: 0, o: 0, x: 0, s: 'fine', w: 1 } }].map(e => Object.assign({}, base, e));
            const doc = { ledger: { events: bad } }; qmClean(doc); return doc.ledger.events.map(e => e.k + ':' + JSON.stringify(e.d.s || '')); }""")
        check('a malformed edit or a receipt whose fingerprints differ is dropped when the ledger is read', r == ['edit:"fine"'], r)

        # ---- the report's replay follows edits
        async with pg.expect_download() as dl:
            await pg.evaluate("() => { openQM(); $('#qmReplay').checked = true; $('#qmReport').click(); }")
        d = await dl.value; rpath = OUT + '/qm-light.html'; await d.save_as(rpath)
        rp = await ctx.new_page(); rp.on('pageerror', lambda e: errs.append('report: ' + str(e)[:200])); await rp.goto('file://' + rpath); await rp.wait_for_timeout(1200)
        r = await rp.evaluate("() => ({ live: document.getElementById('qm-live').textContent, view: document.getElementById('rp-view').textContent, frames: +document.getElementById('rp-range').max + 1 })")
        check('the report checks the chain and replays to the final text', 'link up' in r['live'] and 'After reopening.' in r['view'] and 'Word 59 added.' in r['view'] and r['frames'] >= 60, {k: v[:200] if isinstance(v, str) else v for k, v in r.items()})
        await rp.close()

        # ---- compacting the merge records
        old = await pg.evaluate(PKG)  # a copy saved before compacting, as another device would have it
        # forty writing sessions: each opens the record afresh (a new writer id, as each session is) and changes a few things
        r = await pg.evaluate("""() => { const ps = () => editor.querySelectorAll('p');
          for (let k = 0; k < 40; k++) { crAdopt(P.id, new Map([...CRD].map(([id, r]) => [id, r.state]))); for (let i = 0; i < 4; i++) { ps()[(k + i) % 3].append(' s' + k + 'e' + i); ps()[0].textContent = 'The march north began in the snow, session ' + k + '.'; onEdit(); syncEditor(); crSyncAll(JSON.parse(projectJSON())); } }
          return { size: crSize(curDocId), text: curDoc().html.length }; }""")
        before = r
        await pg.evaluate("() => { openCompact(); }"); await pg.wait_for_selector('#askDlg[open]')
        msg = await pg.text_content('#askMsg')
        check('Compact merge records says what it costs before doing anything', 'Copies made before can’t be merged' in msg and 'receipt' in msg, msg)
        head = await pg.evaluate("curDoc().ledger.head"); html0 = await pg.evaluate("curDoc().html")
        await pg.click('#askOk'); await pg.wait_for_timeout(800)
        r = await pg.evaluate("""async () => { const d = curDoc(), e = d.ledger.events.slice(-1)[0], enc = new TextEncoder(); return { size: crSize(d.id), html: d.html, crd: crHTML(CRD.get(d.id).y), k: e.k, rec: e.d, fp: await sha256Hex(enc.encode(crHTML(CRD.get(d.id).y))), ok: qmVerify(d).ok, toast: $('#toast').textContent, dirty: dirtyFile }; }""")
        check('compacting shrinks the merge record and leaves the text as it was', r['size'] < before['size'] * 0.7 and r['html'] == html0 and r['crd'] == html0, (before, r['size']))
        check('…the ledger gets a receipt in its chain: fingerprints before and after, the ledger’s head, sizes, writers folded', r['k'] == 'compact' and r['rec']['before'] == r['rec']['after'] == r['fp'] and r['rec']['ledger'] == head and r['rec']['bytes'][0] > r['rec']['bytes'][1] and r['rec']['clients'] >= 1 and r['ok'], r['rec'])
        check('…and it says what it did, and waits to be saved', 'Text checked unchanged' in r['toast'] and r['dirty'], r['toast'])
        async with pg.expect_download() as dl2:
            await pg.evaluate("() => { openQM(); $('#qmReplay').checked = true; $('#qmReport').click(); }")
        d2 = await dl2.value; html = open(await d2.path()).read()
        check('the report says the history was compacted, with the text verified unchanged and the ledger intact', 'Edit history compacted once' in html and 'text verified unchanged; ledger intact' in html)

        # ---- a copy from before compacting isn't merged into it by mistake; one saved after merges as ever
        r = await pg.evaluate("""async b64 => { const u = Uint8Array.from(atob(b64), c => c.charCodeAt(0)), pk = await packageOpen(u); const st = mergeFromPackage(pk); return st; }""", old)
        check('a copy saved before compacting is refused as started separately, not merged into a muddle', r['unrelated'] == 1 and r['docs'] == 0, r)
        r = await pg.evaluate("""async () => { const u = new Uint8Array(await projectPackage()), pk = await packageOpen(u); editor.insertAdjacentHTML('beforeend', '<p>Written after compacting.</p>'); onEdit(); syncEditor();
            const st = mergeFromPackage(pk); return { st, text: editor.textContent.includes('Written after compacting.') }; }""")
        check('…while a copy saved after compacting merges as before', r['st']['unrelated'] == 0 and r['text'], r)
        await b.close()
    check('no page errors', not errs, errs)
    print('ALL PASS' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    raise SystemExit(0 if asyncio.run(main()) else 1)
