"""3.0 locking: one random key per project, wrapped by the password (Argon2id), a recovery key (HKDF) and a passkey
(WebAuthn PRF). Checks the Argon2id output against the reference implementation, the file format, wrong passwords,
a crafted file that asks for too much memory, moving a 2.x lock over (checkpoints, PDFs and the GitHub token
included), the recovery key and the new password it asks for, changing the password, the idle lock, a passkey on a
virtual authenticator, and a reload of the locked working copy."""
import asyncio, functools, http.server, threading, time
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL, ROOT
from playwright.async_api import async_playwright

PW = 'correct horse battery staple'
# reference values from the Argon2 reference implementation (phc-winner-argon2, through argon2-cffi):
# the PHC test vector, and the app's own setting (m 64 MiB, t 3, p 1) with salt 00 01 … 0f
REF_PHC = '09316115d5cf24ed5a15a31a3ba326e5cf32edc24702987c02b6566f61913cf7'
REF_APP = '0d1a3c6523c8f06e4e0af9c515aa5b5448cfebd6838f2d52c3d8b6ef8ddc3c2e'
HEX = "b => [...b].map(x => x.toString(16).padStart(2, '0')).join('')"


def serve():  # passkeys need a secure context that isn't a file: localhost over HTTP is one
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    h = functools.partial(Quiet, directory=str(ROOT / 'dist'))
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), h); threading.Thread(target=s.serve_forever, daemon=True).start(); return s


async def pw_enter(pg, text, button='#pwOk'):
    try: await pg.wait_for_selector('#pwDlg[open]', timeout=25000)
    except Exception:
        print('STATE no password dialog', await pg.evaluate("() => ({ title: typeof P !== 'undefined' && P && P.title, lock: typeof LOCK !== 'undefined' && !!LOCK, dialogs: [...document.querySelectorAll('dialog[open]')].map(d => d.id) })")); raise
    # fill both boxes in one step, so a busy machine can't show the second box after the test looked; the dialog's own button
    await pg.evaluate("t => { $('#pw1').value = t; if (!$('#pw2Row').classList.contains('hidden')) $('#pw2').value = t; }", text)
    await pg.click(button)


async def until(pg, js, timeout=30000):
    try: await pg.wait_for_function(js, timeout=timeout)
    except Exception:  # say where things stood, so a failure on a slow machine can be read from the log
        print('STATE waiting for', js[:160]); print('STATE', await pg.evaluate("""() => ({ title: typeof P !== 'undefined' && P && P.title, lock: typeof LOCK !== 'undefined' && !!LOCK, from: typeof LOCK !== 'undefined' && LOCK && 'from' in LOCK,
          dialogs: [...document.querySelectorAll('dialog[open]')].map(d => d.id), pwTitle: document.querySelector('#pwTitle')?.textContent, pwMsg: document.querySelector('#pwMsg')?.textContent,
          toast: document.querySelector('#toast')?.textContent, body: document.body.className })"""))
        raise

TOASTED = "t => document.querySelector('#toast').textContent.includes(t)"


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    srv = serve()
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1280, 'height': 860})
        await ctx.add_init_script("localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '9.9.9', autoBackup: false }))")
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        await pg.goto(URL); await pg.wait_for_timeout(1200)

        # ---- Argon2id itself
        r = await pg.evaluate(f"""async () => {{ const hex = {HEX}, t0 = performance.now();
          const phc = hex(await argon2('password', new TextEncoder().encode('somesalt'), {{ m: 65536, t: 2, p: 1 }}));
          const app = hex(await argon2('{PW}', Uint8Array.from({{ length: 16 }}, (_, i) => i)));
          return {{ phc, app, ms: performance.now() - t0, a2: A2 }}; }}""")
        check('Argon2id matches the reference implementation (PHC test vector)', r['phc'] == REF_PHC, r)
        check('…and at the app’s own setting (64 MiB, 3 passes, 1 lane)', r['app'] == REF_APP and r['a2'] == {'m': 65536, 't': 3, 'p': 1}, r)

        # ---- the file format: a random project key, wrapped; the password opens it, others don't
        r = await pg.evaluate(f"""async () => {{
          LOCK = await newLock('{PW}'); const env = JSON.parse(await sealText('{{"secret":"the ledger"}}'));
          const w = env.keys[0], out = {{ v: env.v, kdf: env.kdf, n: env.keys.length, w: Object.keys(w).sort(), type: w.type, m: w.m, t: w.t, p: w.p, salt: b64ToBytes(w.salt).length, key: b64ToBytes(w.key).length, raw: LOCK.raw.length }};
          out.plain = JSON.stringify(env).includes('the ledger');
          out.open = JSON.parse((await openSealed(env, '{PW}')).text).secret;
          try {{ await openSealed(env, 'correct horse battery stapler'); out.wrong = 'opened'; }} catch (e) {{ out.wrong = e.message; }}
          const env2 = JSON.parse(await sealText('x')); out.freshIv = env2.iv !== env.iv;
          // the wrap is bound to its purpose: the same bytes as a plain AES-GCM message don't open
          try {{ await crypto.subtle.decrypt({{ name: 'AES-GCM', iv: b64ToBytes(w.iv) }}, await aesKey(await argon2('{PW}', b64ToBytes(w.salt))), b64ToBytes(w.key)); out.aad = 'opened'; }} catch (e) {{ out.aad = 'refused'; }}
          window.__env = env; return out; }}""")
        check('a locked file is format 2 with one password wrap and no password-derived key', r['v'] == 2 and r['kdf'] is None and r['n'] == 1 and r['type'] == 'password', r)
        check('…the wrap records Argon2id’s settings and a 16-byte salt; the wrapped key is 32 bytes plus the tag', r['w'] == ['iv', 'kdf', 'key', 'm', 'p', 'salt', 't', 'type'] and (r['m'], r['t'], r['p'], r['salt'], r['key'], r['raw']) == (65536, 3, 1, 16, 48, 32), r)
        check('…nothing readable in it', not r['plain'])
        check('…the password opens it and a near miss doesn’t', r['open'] == 'the ledger' and r['wrong'] == 'wrong password', r)
        check('…each seal has its own IV, and the wrap only opens with its label (AES-GCM additional data)', r['freshIv'] and r['aad'] == 'refused', r)

        # ---- a crafted file can't make opening it cost gigabytes or hours
        r = await pg.evaluate(f"""async () => {{ const out = {{}};
          for (const [k, v] of [['m', 4194304], ['m', 1024], ['t', 1000], ['p', 64], ['m', 'lots']]) {{
            const env = JSON.parse(JSON.stringify(window.__env)); env.keys[0][k] = v; const t0 = performance.now();
            try {{ await openSealed(env, '{PW}'); out[k + v] = 'opened'; }} catch (e) {{ out[k + v] = Math.round(performance.now() - t0) < 300 ? 'refused fast' : 'slow'; }} }}
          const bad = JSON.parse(JSON.stringify(window.__env)); bad.keys = Array(40).fill(bad.keys[0]); out.many = wrapsOf(bad).length;
          out.junk = wrapsOf({{ keys: [null, 5, 'x', {{ type: 'password' }}] }}).length; return out; }}""")
        check('a file asking for 4 GiB, too little memory, 1,000 passes or 64 lanes is refused without trying', all(v == 'refused fast' for v in r.values() if isinstance(v, str)), r)
        check('…at most 12 wraps are looked at, and malformed ones are skipped', r['many'] == 12 and r['junk'] == 0, r)

        # ---- a 2.x lock: opens with its password, then moves over; checkpoints, PDFs and the token come along
        r = await pg.evaluate(f"""async () => {{
          LOCK = null; P.title = 'Old Ledger'; P.id = 'p_oldledger'; const d = curDoc(); editor.innerHTML = '<p>Locked in 2.12.</p>'; onEdit(); syncEditor();
          const salt = crypto.getRandomValues(new Uint8Array(16)), key = await deriveKey('{PW}', salt), v1 = async t => {{ const iv = crypto.getRandomValues(new Uint8Array(12)); return JSON.stringify({{ app: 'Anabasis', encrypted: 1, v: 1, kdf: {{ name: 'PBKDF2', hash: 'SHA-256', iter: 600000, salt: bytesToB64(salt) }}, cipher: 'AES-GCM', iv: bytesToB64(iv), data: bytesToB64(new Uint8Array(await crypto.subtle.encrypt({{ name: 'AES-GCM', iv }}, key, new TextEncoder().encode(t)))) }}); }};
          P.checkpoints = [{{ id: 'cp_old', name: 'Before', note: '', date: nowISO(), words: 3, docs: 1, notes: 0, sources: 0, size: 10, auto: false }}];
          P.sources.push({{ id: 's_old', title: 'Report', type: 'report' }});
          await idb.set('cp:p_oldledger:cp_old', await v1(projectJSON()));
          await idbReq('readwrite', st => st.put(null, 'pdf:s_old')); await pdfStore.set('s_old', {{ name: 'r.pdf', buf: new Uint8Array([37, 80, 68, 70]) }}); // stored plainly
          await sealVal({{ name: 'r.pdf', buf: new Uint8Array([37, 80, 68, 70]) }}, key).then(v => idbReq('readwrite', st => st.put(v, 'pdf:s_old')));
          const iv = crypto.getRandomValues(new Uint8Array(12)); localStorage.setItem(GH_TOKEN_KEY + '.sealed.p_oldledger', JSON.stringify({{ iv: bytesToB64(iv), data: bytesToB64(new Uint8Array(await crypto.subtle.encrypt({{ name: 'AES-GCM', iv }}, key, new TextEncoder().encode('ghp_example')))) }}));
          const file = await v1(projectJSON()); window.__v1 = file; return file.length; }}""")
        await pg.evaluate("t => { loadProjectFile(new File([t], 'Old Ledger.json')); }", await pg.evaluate("window.__v1"))
        await pw_enter(pg, PW); await until(pg, "() => P.title === 'Old Ledger' && LOCK && !('from' in LOCK) && !document.querySelector('#pwDlg').open"); await pg.wait_for_timeout(800)
        r = await pg.evaluate("""async () => { const pdf = await pdfStore.get('s_old'), cp = await cpText('cp_old');
          const raw = await idbReq('readonly', st => st.get('pdf:s_old')), sealed = await sealText('x');
          return { title: P.title, text: editor.textContent, wraps: LOCK.wraps.map(w => w.type + ':' + w.kdf), from: 'from' in LOCK, v: JSON.parse(sealed).v, dirty: dirtyFile,
            pdf: pdf && [...new Uint8Array(pdf.buf)].join(','), pdfSealed: !!(raw && raw.sealed), cp: !!cp && JSON.parse(cp).title, tok: ghTokenMem,
            cpSealed: (await idb.get('cp:p_oldledger:cp_old')).includes('"keys"') }; }""")
        check('a 2.x locked file opens with its password', r['title'] == 'Old Ledger' and 'Locked in 2.12.' in r['text'], r)
        check('…and its lock becomes the 3.0 kind (a project key with an Argon2id password wrap), waiting to be saved', r['wraps'] == ['password:argon2id'] and not r['from'] and r['v'] == 2 and r['dirty'], r)
        check('…its PDF, checkpoint and GitHub token, sealed with the old key, move to the new one and still open', r['pdf'] == '37,80,68,70' and r['pdfSealed'] and r['cp'] == 'Old Ledger' and r['cpSealed'] and r['tok'] == 'ghp_example', r)
        file2 = await pg.evaluate("async () => projectFileText()")
        check('…and the file it saves opens with the same password', await pg.evaluate(f"async t => JSON.parse((await openSealed(JSON.parse(t), '{PW}')).text).title", file2) == 'Old Ledger')

        # ---- the recovery key
        r = await pg.evaluate("""async () => { const code = await addRecoveryKey(), env = JSON.parse(await sealText('{"a":1}')), w = wrapsOf(env);
          const out = { code, form: /^([A-HJ-NP-Z2-9]{4}-){7}[A-HJ-NP-Z2-9]{4}$/.test(code), types: w.map(x => x.type), round: rkText(rkBytes(code)) === code };
          const raw = await rawFromRecovery(w, code.toLowerCase().replace(/-/g, ' ')); out.loose = sameBytes(raw, LOCK.raw);
          const other = rkText(crypto.getRandomValues(new Uint8Array(20)));
          for (const [k, t] of [['wrongKey', other], ['short', code.slice(0, 20)]]) { try { await rawFromRecovery(w, t); out[k] = 'opened'; } catch (e) { out[k] = e.message; } }
          const again = await addRecoveryKey(); out.oneRecovery = LOCK.wraps.filter(x => x.type === 'recovery').length; out.oldStops = await rawFromRecovery(LOCK.wraps, code).then(() => 'opened', () => 'refused');
          window.__rk = again; return out; }""")
        check('a recovery key is 32 letters and digits in groups of four, without 0/O or 1/I', r['form'] and r['round'], r)
        check('…it opens the project, typed in any case and with spaces', r['types'] == ['password', 'recovery'] and r['loose'], r)
        check('…another key or a partial one doesn’t', 'doesn’t open' in r['wrongKey'] and 'isn’t a recovery key' in r['short'], r)
        check('…making a new one replaces the old one', r['oneRecovery'] == 1 and r['oldStops'] == 'refused', r)

        # ---- changing the password rewraps the key; the recovery key keeps working
        await pg.evaluate("() => { window.__salt = LOCK.wraps.find(w => w.type === 'password').salt; lockSetPassword('New password', 'x'); }")
        await pw_enter(pg, 'a different long passphrase'); await until(pg, "() => LOCK.wraps.find(w => w.type === 'password').salt !== window.__salt")
        r = await pg.evaluate(f"""async () => {{ const env = JSON.parse(await projectFileText()), out = {{}};
          for (const p of ['{PW}', 'a different long passphrase']) {{ try {{ await openSealed(env, p); out[p] = 'opens'; }} catch (e) {{ out[p] = 'refused'; }} }}
          out.rk = sameBytes(await rawFromRecovery(wrapsOf(env), window.__rk), LOCK.raw); out.n = env.keys.length; return out; }}""")
        check('changing the password: the new one opens the file, the old one doesn’t, the recovery key still does', r[PW] == 'refused' and r['a different long passphrase'] == 'opens' and r['rk'] and r['n'] == 2, r)

        # ---- unlocking with the recovery key, from the unlock dialog: then it asks for a new password
        file3 = await pg.evaluate("async () => projectFileText()")
        await pg.evaluate("t => { loadProjectFile(new File([t], 'Old Ledger.json')); }", file3)
        await pg.wait_for_selector('#pwDlg[open]'); vis = await pg.is_visible('#pwRec'); pk = await pg.is_visible('#pwPk')
        await pg.click('#pwRec'); await pg.wait_for_selector('#askDlg[open]'); await pg.fill('#askInput', 'not-a-key'); await pg.click('#askOk')
        await pg.wait_for_selector('#pwDlg[open]'); msg = await pg.text_content('#pwMsg')
        await pg.click('#pwRec'); await pg.wait_for_selector('#askDlg[open]'); await pg.fill('#askInput', await pg.evaluate("window.__rk")); await pg.click('#askOk')
        await until(pg, "() => document.querySelector('#pwDlg').open && document.querySelector('#pwTitle').textContent === 'Choose a new password'")
        title = await pg.text_content('#pwTitle'); confirm = await pg.is_visible('#pw2')
        await pg.evaluate("() => { window.__salt = LOCK.wraps.find(w => w.type === 'password').salt; }")
        await pw_enter(pg, 'third passphrase, chosen after'); await until(pg, "() => LOCK.wraps.find(w => w.type === 'password').salt !== window.__salt")
        r = await pg.evaluate("""async () => { const env = JSON.parse(await projectFileText()); try { await openSealed(env, 'third passphrase, chosen after'); return 'opens'; } catch (e) { return 'refused'; } }""")
        check('the unlock dialog offers the recovery key (and no passkey in a file: copy)', vis and not pk, (vis, pk))
        check('…says when what was typed isn’t a recovery key', 'isn’t a recovery key' in (msg or ''), msg)
        check('…and once it opens, asks for a new password, which then opens the file', title == 'Choose a new password' and confirm and r == 'opens', (title, confirm, r))

        # ---- the idle lock checks the password against the project key
        await pg.evaluate("() => { idleLockNow('Hidden.'); }"); await pw_enter(pg, 'wrong one entirely'); await until(pg, "() => document.querySelector('#pwMsg').textContent.includes('didn’t unlock')")
        still = await pg.evaluate("() => document.body.classList.contains('idle-locked')"); m2 = await pg.text_content('#pwMsg')
        await pw_enter(pg, 'third passphrase, chosen after'); await until(pg, "() => !document.body.classList.contains('idle-locked')")
        check('the idle lock refuses a wrong password and opens with the right one', still and 'didn’t unlock' in m2 and not await pg.evaluate("() => document.body.classList.contains('idle-locked')"), (still, m2))

        # ---- the locked working copy after a reload
        r = await pg.evaluate("""async () => { await persistLocal(); markDirty(); window.dispatchEvent(new Event('beforeunload', { cancelable: true }));
          const ls = localStorage.getItem(STORE_KEY); await new Promise(r => setTimeout(r, 800));
          // what 2.x left as the page closed: a plain copy, newer than the locked one
          localStorage.setItem(STORE_KEY, JSON.stringify({ project: Object.assign({}, P, { title: 'Plain leftover' }), stamp: Date.now() + 1e6 }));
          return { ls: (ls || '').slice(0, 40), plain: (ls || '').includes('Old Ledger') }; }""")
        check('closing the page with unsaved changes writes no plain copy of a locked project', not r['plain'], r)
        await pg.reload(); await pw_enter(pg, 'third passphrase, chosen after'); await until(pg, "() => typeof LOCK !== 'undefined' && LOCK && P && P.title === 'Old Ledger'"); await pg.wait_for_timeout(800)
        r = await pg.evaluate("async () => ({ title: P.title, locked: !!LOCK, pdf: !!(await pdfStore.get('s_old')), cp: !!(await cpText('cp_old')), ls: localStorage.getItem(STORE_KEY) })")
        check('after a reload the working copy unlocks with the password, its PDF and checkpoint still open', {k: r[k] for k in ('title', 'locked', 'pdf', 'cp')} == {'title': 'Old Ledger', 'locked': True, 'pdf': True, 'cp': True}, r)
        check('…a plain copy left beside it by 2.x is passed over and cleared', r['title'] == 'Old Ledger' and r['ls'] in ('idb', None), r)

        # ---- removing the lock stores the checkpoint plainly again
        await pg.evaluate("() => { $('#lockRemove').click(); }"); await pg.wait_for_selector('#askDlg[open]'); await pg.click('#askOk'); await pg.wait_for_timeout(1500)
        r = await pg.evaluate("async () => ({ lock: !!LOCK, cp: (await idb.get('cp:p_oldledger:cp_old')).slice(0, 1), cpOpen: !!(await cpText('cp_old')), pdf: !!(await pdfStore.get('s_old')) })")
        check('removing the lock leaves the checkpoint and PDF readable without it', r == {'lock': False, 'cp': '{', 'cpOpen': True, 'pdf': True} and not await pg.evaluate("async () => (await idb.get('cp:p_oldledger:cp_old')).includes('\"encrypted\"')"), r)
        await ctx.close()

        # ---- a passkey, on a virtual authenticator that supports PRF, at a secure address
        ctx = await b.new_context(viewport={'width': 1280, 'height': 860})
        await ctx.add_init_script("localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '9.9.9', autoBackup: false }))")
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        cdp = await ctx.new_cdp_session(pg); await cdp.send('WebAuthn.enable')
        auth = await cdp.send('WebAuthn.addVirtualAuthenticator', {'options': {'protocol': 'ctap2', 'transport': 'internal', 'hasResidentKey': True, 'hasUserVerification': True, 'isUserVerified': True, 'hasPrf': True, 'automaticPresenceSimulation': True}})
        await pg.goto(f'http://localhost:{srv.server_address[1]}/anabasis.html'); await pg.wait_for_timeout(1500)
        r = await pg.evaluate(f"""async () => {{ P.title = 'Passkey Ledger'; editor.innerHTML = '<p>Behind a passkey.</p>'; onEdit(); syncEditor();
          LOCK = await newLock('{PW}'); document.body.classList.add('locked'); const out = {{ here: passkeyHere() }};
          try {{ const w = await addPasskey(); out.w = Object.keys(w).sort(); out.rp = w.rp; }} catch (e) {{ out.err = e.name + ': ' + e.message; }}
          out.file = await projectFileText(); return out; }}""")
        check('at a secure address a passkey with PRF can be added to the lock', r['here'] and r.get('w') == ['id', 'iv', 'key', 'label', 'made', 'prf', 'rp', 'type'] and r.get('rp') == 'localhost', {k: v for k, v in r.items() if k != 'file'})
        await pg.evaluate("t => { loadProjectFile(new File([t], 'Passkey Ledger.json')); }", r['file'])
        await pg.wait_for_selector('#pwDlg[open]'); pkv = await pg.is_visible('#pwPk'); await pg.click('#pwPk'); await pg.wait_for_timeout(2500)
        r2 = await pg.evaluate("() => ({ open: document.querySelector('#pwDlg').open, text: editor.textContent, locked: !!LOCK })")
        check('…the unlock dialog offers it, and the passkey alone opens the file', pkv and not r2['open'] and 'Behind a passkey.' in r2['text'] and r2['locked'], (pkv, r2))
        await cdp.send('WebAuthn.removeVirtualAuthenticator', {'authenticatorId': auth['authenticatorId']})
        await cdp.send('WebAuthn.addVirtualAuthenticator', {'options': {'protocol': 'ctap2', 'transport': 'internal', 'hasResidentKey': True, 'hasUserVerification': True, 'isUserVerified': True, 'hasPrf': True, 'automaticPresenceSimulation': True}})
        await pg.evaluate("t => { loadProjectFile(new File([t], 'Passkey Ledger.json')); }", r['file'])
        await pg.wait_for_selector('#pwDlg[open]'); await pg.click('#pwPk'); await pg.wait_for_timeout(6000)
        m3 = await pg.text_content('#pwMsg'); still = await pg.evaluate("() => document.querySelector('#pwDlg').open")
        await pw_enter(pg, PW); await pg.wait_for_timeout(2000)
        check('…a different authenticator doesn’t, and the password still does', still and ('cancelled' in m3 or 'didn’t' in m3) and 'Behind a passkey.' in await pg.evaluate("editor.textContent"), (still, m3))
        await ctx.close(); await b.close()
    srv.shutdown()
    check('no page errors', not errs, errs)
    print('ALL PASS' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    raise SystemExit(0 if asyncio.run(main()) else 1)
