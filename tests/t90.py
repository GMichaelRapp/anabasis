"""3.0 merging locked copies: a locked .anabasis package holds the same database as an unlocked one, merge record
included, sealed with the project's key; another device's save of a locked project merges in by itself with no password;
a new password set on one device comes along; a copy locked again with a new key isn't merged over but asks; merging by
hand asks for that copy's password; an unlocked project that merges a locked copy becomes locked; older locked packages
still open."""
import asyncio, base64, io, json, zipfile
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from playwright.async_api import async_playwright

PW, PW2 = 'correct horse battery staple', 'a newer passphrase entirely'
FAKE = """b64 => { const bytes = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
  const F = window.__file = { data: bytes(b64), lastModified: Date.now() - 60000, writes: 0 };
  window.__h = { kind: 'file', name: 'The Ledger.anabasis', queryPermission: async () => 'granted', requestPermission: async () => 'granted',
    getFile: async () => new File([F.data], 'The Ledger.anabasis', { lastModified: F.lastModified }),
    createWritable: async () => { const parts = []; return { write: async d => { parts.push(d instanceof Blob ? new Uint8Array(await d.arrayBuffer()) : typeof d === 'string' ? new TextEncoder().encode(d) : d); }, close: async () => { F.data = new Uint8Array(await new Blob(parts).arrayBuffer()); F.lastModified = Date.now(); F.writes++; } }; } };
  window.__sync = (b, t) => { F.data = bytes(b); F.lastModified = t || Date.now(); };
  window.__read = async () => { let s = ''; F.data.forEach(c => s += String.fromCharCode(c)); return btoa(s); }; return true; }"""
PKG = "async () => { const u = await projectPackage(); let s = ''; new Uint8Array(u).forEach(c => s += String.fromCharCode(c)); return btoa(s); }"
OPEN = "b64 => { loadProjectFile(new File([Uint8Array.from(atob(b64), c => c.charCodeAt(0))], 'The Ledger.anabasis')); }"
PS = "() => [...editor.querySelectorAll('p')].map(p => p.textContent)"


async def pw_enter(pg, text):
    await pg.wait_for_selector('#pwDlg[open]', timeout=25000); await pg.fill('#pw1', text)
    if await pg.is_visible('#pw2'): await pg.fill('#pw2', text)
    await pg.click('#pwOk')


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
            await ctx.add_init_script("localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '9.9.9', fileAutosave: true, autoBackup: false, instNever: true }))")
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            await pg.goto(URL); await pg.wait_for_timeout(1200); return pg

        # ---- a locked package: the database and merge record, sealed
        A = await device()
        await A.evaluate(f"""async () => {{ P.title = 'The Ledger'; curDoc().title = 'Chapter 1'; editor.innerHTML = '<p>Alpha paragraph, a secret.</p><p>Beta paragraph.</p><p>Gamma paragraph.</p>'; onEdit(); syncEditor();
          LOCK = await newLock('{PW}'); document.body.classList.add('locked'); }}""")
        start = await A.evaluate(PKG)
        z = zipfile.ZipFile(io.BytesIO(base64.b64decode(start))); names = sorted(z.namelist()); sealed = z.read('project.sealed.json').decode(); env = json.loads(sealed); man = json.loads(z.read('manifest.json'))
        check('a locked package holds only the sealed project and a manifest, nothing readable', names == ['manifest.json', 'project.sealed.json'] and 'secret' not in sealed and man['locked'] is True, names)
        check('…the sealed part is the project database, merge record included, with the ways in and when they last changed', env.get('content') == 'sqlite' and env['v'] == 2 and len(env['keys']) == 1 and env.get('keysAt', '').startswith('20'), {k: v for k, v in env.items() if k not in ('data', 'keys')})
        await A.evaluate(FAKE, start)
        await A.evaluate("async () => { fileHandle = window.__h; dirtyFile = false; await syncNote(window.__h); }")

        # ---- device B opens it with the password and gets the merge record too
        B = await device()
        await B.evaluate(OPEN, start); await pw_enter(B, PW)
        await B.wait_for_function("() => typeof LOCK !== 'undefined' && LOCK && P.title === 'The Ledger'", timeout=30000); await B.wait_for_timeout(500)
        r = await B.evaluate("() => ({ ps: [...editor.querySelectorAll('p')].map(p => p.textContent), crd: CRD.has(curDoc().id), keysAt: LOCK.keysAt })")
        check('another device opens the locked package with the password, with its merge record', r['ps'][0] == 'Alpha paragraph, a secret.' and r['crd'] and r['keysAt'] == env['keysAt'], r)

        # ---- both edit; B saves; A's autosave merges B's save in, with no password
        await B.evaluate("() => { editor.querySelector('p').textContent = 'Alpha paragraph, revised on the laptop.'; onEdit(); syncEditor(); }")
        await A.evaluate("b => window.__sync(b)", await B.evaluate(PKG))
        await A.evaluate("() => { editor.querySelectorAll('p')[2].textContent = 'Gamma paragraph, revised on the desktop.'; onEdit(); }")
        await A.wait_for_timeout(6000)
        r = await A.evaluate("() => ({ ps: [...editor.querySelectorAll('p')].map(p => p.textContent), dirty: dirtyFile, writes: window.__file.writes, pw: $('#pwDlg').open, ask: $('#askDlg').open })")
        check('a locked project’s other copy merges in by itself: both edits kept, no password asked', r['ps'] == ['Alpha paragraph, revised on the laptop.', 'Beta paragraph.', 'Gamma paragraph, revised on the desktop.'] and not r['pw'] and not r['ask'], r)
        check('…and the merged project is written back, still locked', not r['dirty'] and r['writes'] >= 1 and 'secret' not in base64.b64decode(await A.evaluate("() => window.__read()")).decode('latin-1'), r)

        # ---- a new password set on the laptop comes along to the desktop
        await B.evaluate(OPEN, await A.evaluate("() => window.__read()")); await B.wait_for_timeout(300)
        if await B.evaluate("() => $('#pwDlg').open"): await pw_enter(B, PW)
        await B.wait_for_function("() => [...editor.querySelectorAll('p')].some(p => /desktop/.test(p.textContent))", timeout=30000)
        await B.evaluate("() => { window.__s = LOCK.wraps.find(w => w.type === 'password').salt; lockSetPassword('New password', 'x'); }"); await pw_enter(B, PW2)
        await B.wait_for_function("() => LOCK.wraps.find(w => w.type === 'password').salt !== window.__s", timeout=30000)
        await B.evaluate("() => { editor.querySelectorAll('p')[1].textContent = 'Beta paragraph, after the new password.'; onEdit(); syncEditor(); }")
        bp = await B.evaluate(PKG)
        await A.bring_to_front(); await A.evaluate("b => window.__sync(b)", bp)
        await A.evaluate("() => { $('#toast').textContent = ''; return syncPoll(); }"); await A.wait_for_timeout(1500)
        r = await A.evaluate(f"""async () => {{ const env = JSON.parse(await projectFileText()), out = {{ ps: [...editor.querySelectorAll('p')].map(p => p.textContent), toast: $('#toast').textContent }};
          for (const p of ['{PW}', '{PW2}']) {{ try {{ await openSealed(env, p); out[p] = 'opens'; }} catch (e) {{ out[p] = 'refused'; }} }} return out; }}""")
        check('a new password set on the other device comes along with its save', r['ps'][1] == 'Beta paragraph, after the new password.' and r[PW2] == 'opens' and r[PW] == 'refused', r)

        # ---- a copy locked again with a new key: not merged over; Anabasis asks
        await B.evaluate(f"async () => {{ LOCK = await newLock('{PW}'); editor.querySelector('p').textContent = 'Locked afresh.'; onEdit(); syncEditor(); }}")
        relocked = await B.evaluate(PKG)
        await A.evaluate("b => window.__sync(b)", relocked)
        await A.evaluate("() => { editor.querySelectorAll('p')[2].textContent = 'Gamma, changed meanwhile.'; onEdit(); }"); await A.wait_for_timeout(5000)
        r = await A.evaluate("async () => ({ ask: $('#askDlg').open, m: $('#askMsg').textContent, ps: [...editor.querySelectorAll('p')].map(p => p.textContent) })")
        check('a copy locked again with a new key isn’t merged or written over: Anabasis asks, and says why', r['ask'] and 'different key' in r['m'] and r['ps'][0] != 'Locked afresh.', r)
        await A.click('#askCancel'); await A.wait_for_timeout(500)

        # ---- merging that copy by hand asks for its password, then merges
        await A.evaluate("b64 => { mergeCopy(new File([Uint8Array.from(atob(b64), c => c.charCodeAt(0))], 'Relocked.anabasis')); }", relocked)
        await A.wait_for_selector('#pwDlg[open]'); title = await A.text_content('#pwTitle'); await pw_enter(A, PW)
        await A.wait_for_selector('#askDlg[open]', timeout=30000)
        r = await A.evaluate("() => ({ t: $('#askTitle').textContent, ps: [...editor.querySelectorAll('p')].map(p => p.textContent) })")
        check('merging by hand a copy with a different key asks for that copy’s password, then merges', title == 'Unlock the copy to merge' and r['t'] == 'Copies merged' and 'Locked afresh.' in ' '.join(r['ps']), r)
        await A.click('#askOk')

        # ---- an unlocked project that merges a locked copy becomes locked
        C = await device()
        await C.evaluate(OPEN, start); await pw_enter(C, PW); await C.wait_for_function("() => typeof LOCK !== 'undefined' && LOCK && P.title === 'The Ledger'", timeout=30000)
        await C.evaluate("() => { LOCK = null; document.body.classList.remove('locked'); editor.querySelectorAll('p')[1].textContent = 'Beta, written while unlocked.'; onEdit(); syncEditor(); }")
        await C.evaluate("b64 => { mergeCopy(new File([Uint8Array.from(atob(b64), c => c.charCodeAt(0))], 'Locked copy.anabasis')); }", await B.evaluate(PKG))
        await C.wait_for_selector('#pwDlg[open]'); await pw_enter(C, PW); await C.wait_for_selector('#askDlg[open]', timeout=30000); await C.click('#askOk')
        r = await C.evaluate(f"""async () => {{ const t = await projectFileText(), env = JSON.parse(t); let opens = false; try {{ await openSealed(env, '{PW}'); opens = true; }} catch (e) {{}} return {{ locked: !!LOCK, plain: t.includes('Beta, written'), opens, badge: document.body.classList.contains('locked') }}; }}""")
        check('an unlocked project that merges a locked copy is locked too, with that copy’s password', r == {'locked': True, 'plain': False, 'opens': True, 'badge': True}, r)

        # ---- an older locked package (the sealed project text, no database) still opens, and says why it can't merge
        old = await A.evaluate(f"""async () => {{ const t = await projectFileText(), enc = new TextEncoder(), ff = fflateReady(), u = enc.encode(t);
          const man = {{ app: 'Anabasis', package: PKG_VERSION, format: FORMAT, appVersion: '3.0.0-alpha.2', saved: nowISO(), locked: true, files: {{ 'project.sealed.json': {{ bytes: u.length, sha256: await sha256Hex(u) }} }} }};
          const z = ff.zipSync({{ 'manifest.json': enc.encode(JSON.stringify(man)), 'project.sealed.json': u }}); let s = ''; z.forEach(c => s += String.fromCharCode(c)); return btoa(s); }}""")
        D = await device()
        await D.evaluate(OPEN, old); await pw_enter(D, PW2)
        await D.wait_for_function("() => typeof LOCK !== 'undefined' && LOCK && P.title === 'The Ledger'", timeout=30000)
        check('an older locked package, without the database, still opens with its password', 'Beta paragraph, after the new password.' in ' '.join(await D.evaluate(PS)))
        await A.evaluate("b64 => { mergeCopy(new File([Uint8Array.from(atob(b64), c => c.charCodeAt(0))], 'Old.anabasis')); }", old); await A.wait_for_selector('#askDlg[open]', timeout=30000)
        m = await A.evaluate("() => $('#askMsg').textContent")
        check('…and merging one says it was saved before locked copies could merge', 'saved before locked copies could merge' in m, m)
        await b.close()
    check('no page errors', not errs, errs[:3])
    print('ALL PASS' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    raise SystemExit(0 if asyncio.run(main()) else 1)
