"""3.0 sync folders: two devices share one project file through a synced folder. When the other device's save arrives,
autosave merges it in before writing (both sets of edits kept), a check while you're idle brings it in without marking
anything unsaved, the cursor stays where it was, and a file that can't be merged is never written over: Anabasis asks."""
import asyncio, base64
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from playwright.async_api import async_playwright

FAKE = """b64 => { // a project file in a synced folder: an in-memory stand-in with the File System Access shape
  const bytes = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
  const F = window.__file = { data: bytes(b64), lastModified: Date.now() - 60000, writes: 0 };
  const h = window.__h = { kind: 'file', name: 'The Ledger.anabasis',
    queryPermission: async () => 'granted', requestPermission: async () => 'granted',
    getFile: async () => new File([F.data], 'The Ledger.anabasis', { lastModified: F.lastModified }),
    createWritable: async () => { const parts = []; return { write: async d => { parts.push(d instanceof Blob ? new Uint8Array(await d.arrayBuffer()) : typeof d === 'string' ? new TextEncoder().encode(d) : d); }, close: async () => { F.data = new Uint8Array(await new Blob(parts).arrayBuffer()); F.lastModified = Date.now(); F.writes++; } }; } };
  window.__sync = (b, t) => { F.data = bytes(b); F.lastModified = t || Date.now(); }; // what the sync service does when the other device saves
  window.__read = async () => { let s = ''; F.data.forEach(c => s += String.fromCharCode(c)); return btoa(s); };
  return true; }"""
PKG = "async () => { const u = await projectPackage(); let s = ''; new Uint8Array(u).forEach(c => s += String.fromCharCode(c)); return btoa(s); }"


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        async def device():
            ctx = await b.new_context(viewport={'width': 1280, 'height': 860})
            await ctx.add_init_script("localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '9.9.9', fileAutosave: true, autoBackup: false }))")
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            await pg.goto(URL); await pg.wait_for_timeout(1500); return pg
        A = await device()
        await A.evaluate("""() => { P.title = 'The Ledger'; const d = curDoc(); d.title = 'Chapter 1'; editor.innerHTML = '<p>Alpha paragraph.</p><p>Beta paragraph.</p><p>Gamma paragraph.</p>'; onEdit(); }""")
        start = await A.evaluate(PKG)
        await A.evaluate(FAKE, start)
        await A.evaluate("async () => { fileHandle = window.__h; dirtyFile = false; await syncNote(window.__h); }")

        # device B opens the same file, edits the first paragraph, saves; the sync service brings that to A
        B = await device()
        await B.evaluate("b64 => loadProjectFile(new File([Uint8Array.from(atob(b64), c => c.charCodeAt(0))], 'The Ledger.anabasis'))", start); await B.wait_for_timeout(600)
        await B.evaluate("() => { editor.querySelector('p').textContent = 'Alpha paragraph, revised on the laptop.'; onEdit(); syncEditor(); }")
        await A.evaluate("b => window.__sync(b)", await B.evaluate(PKG))

        # meanwhile A edits the last paragraph; autosave merges the laptop's save in before writing
        await A.evaluate("() => { const ps = editor.querySelectorAll('p'); ps[2].textContent = 'Gamma paragraph, revised on the desktop.'; const r = document.createRange(); r.setStart(ps[2].firstChild, 5); r.collapse(true); getSelection().removeAllRanges(); getSelection().addRange(r); onEdit(); }")
        await A.wait_for_timeout(5000)
        r = await A.evaluate("() => ({ ps: [...editor.querySelectorAll('p')].map(p => p.textContent), dirty: dirtyFile, writes: window.__file.writes })")
        check('autosave merges the other device’s save before writing: both edits are kept', r['ps'] == ['Alpha paragraph, revised on the laptop.', 'Beta paragraph.', 'Gamma paragraph, revised on the desktop.'], r)
        check('…and writes the merged project back', not r['dirty'] and r['writes'] >= 1, r)
        await B.evaluate("b64 => loadProjectFile(new File([Uint8Array.from(atob(b64), c => c.charCodeAt(0))], 'x.anabasis'))", await A.evaluate("() => window.__read()")); await B.wait_for_timeout(600)
        check('…so the file now holds both, as the other device will see', await B.evaluate("() => [...editor.querySelectorAll('p')].map(p => p.textContent)") == ['Alpha paragraph, revised on the laptop.', 'Beta paragraph.', 'Gamma paragraph, revised on the desktop.'])

        # the laptop saves again while the desktop sits idle: the check brings it in, nothing to save
        await B.evaluate("() => { editor.querySelectorAll('p')[1].textContent = 'Beta paragraph, added to later.'; onEdit(); syncEditor(); }")
        writes = await A.evaluate("window.__file.writes")
        await A.evaluate("() => { const t = editor.querySelectorAll('p')[2].firstChild; const r = document.createRange(); r.setStart(t, 8); r.collapse(true); getSelection().removeAllRanges(); getSelection().addRange(r); }")
        await A.evaluate("b => window.__sync(b)", await B.evaluate(PKG))
        await A.evaluate("() => syncPoll()"); await A.wait_for_timeout(800)
        r = await A.evaluate("() => { const s = getSelection(); return { ps: [...editor.querySelectorAll('p')].map(p => p.textContent), dirty: dirtyFile, writes: window.__file.writes, caret: s.anchorNode && s.anchorNode.parentElement && s.anchorNode.parentElement.textContent.startsWith('Gamma') ? s.anchorOffset : -1, toast: $('#toast').textContent }; }")
        check('a check while idle brings in the other device’s edit', r['ps'][1] == 'Beta paragraph, added to later.', r['ps'])
        check('…without marking the project unsaved or writing again', not r['dirty'] and r['writes'] == writes, r)
        check('…the cursor stays where it was', r['caret'] == 8, r['caret'])
        check('…and says what came in', 'Merged changes made on another device' in r['toast'], r['toast'])
        check('nothing to merge, nothing happens', await A.evaluate("async () => { const f = await window.__h.getFile(); return syncChanged(f, window.__h); }") is False)

        # a file that can't be merged is never written over
        await A.evaluate("() => window.__sync(btoa('{\"app\":\"Anabasis\",\"encrypted\":true,\"iv\":\"x\",\"data\":\"y\"}'))")
        await A.evaluate("() => { editor.querySelector('p').textContent = 'Changed here too.'; onEdit(); }"); await A.wait_for_timeout(4500)
        r = await A.evaluate("async () => ({ ask: $('#askDlg').open, t: $('#askTitle').textContent, m: $('#askMsg').textContent, file: (await window.__read()).length })")
        check('a file that can’t be merged (here, a locked one) isn’t written over: Anabasis asks', r['ask'] and r['t'] == 'The project file changed on another device' and 'locked' in r['m'] and r['file'] < 200, r)
        await A.click('#askCancel'); await A.wait_for_timeout(4500)
        r = await A.evaluate("async () => ({ dirty: dirtyFile, big: (await window.__read()).length > 1000 })")
        check('…Keep this one saves over it', r['big'] and not r['dirty'], r)
        await b.close()
    check('no page errors', not errs, errs[:3])
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
