"""3.1 the GitHub token's own password: a token kept for the session only, remembering it encrypted with a password
(Argon2id, then AES-GCM) and never as plain text, asking once a session (and not in the middle of typing), Show and
Copy asking every time, wrong passwords, forgetting it, the 3.0 plain-text token moved over, and a tampered record."""
import asyncio, json, sys
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from t33 import Hub
from playwright.async_api import async_playwright

TOK = 'github_pat_11ABCDEFG0123456789_zyxwvutsrqponmlkjihgfedcba9876543210QRSTUV7f3a'
PW = 'paper lantern orchard'
BASE = {'startHome': False, 'toured': True, 'seenVersion': '99.0.0'}


def init(prefs, extra=''):
    return ("delete window.showSaveFilePicker; if (!localStorage.getItem('t100')) { localStorage.setItem('t100', '1'); "
            f"localStorage.setItem('commonplace.prefs', {json.dumps(json.dumps(prefs))}); {extra} }}")


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    hub = Hub(); hub.add('anabasis/seed.json', '{}', '2026-01-01T00:00:00Z')
    async with async_playwright() as pw:
        b = await pw.chromium.launch()

        async def page(script):
            ctx = await b.new_context(viewport={'width': 1280, 'height': 860})
            await ctx.add_init_script(script); await ctx.route('https://api.github.com/**', hub.route)
            pg = await ctx.new_page()
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
            await pg.goto(URL); await pg.wait_for_timeout(1300); return ctx, pg

        async def password(pg, p, again=None, wait=2500):
            await pg.wait_for_selector('#pwDlg[open]', timeout=5000)
            await pg.fill('#pw1', p)
            if again is not None: await pg.fill('#pw2', again)
            await pg.click('#pwOk'); await pg.wait_for_timeout(wait)

        anywhere = "t => { for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if ((localStorage.getItem(k) || '').includes(t.slice(-20))) return k; } return ''; }"

        ctx, pg = await page(init(dict(BASE, gh={'repo': 'me/backups', 'branch': 'main', 'folder': 'anabasis', 'auto': True, 'paths': {}, 'remember': False})))

        # ---- a token for this session only
        await pg.evaluate("() => openGitHub()")
        await pg.fill('#ghToken', TOK); await pg.dispatch_event('#ghToken', 'change'); await pg.wait_for_timeout(200)
        r = await pg.evaluate("() => ({ mem: ghTokenMem, mask: $('#ghTokMask').textContent, field: !$('#ghTokNew').classList.contains('hidden'), show: !$('#ghTokShow').classList.contains('hidden'), state: $('#ghTokState').textContent })")
        check('a pasted token is used at once and shown only by its last four characters', r['mem'] == TOK and r['mask'] == 'github_pat_…7f3a' and not r['field'], r)
        check('…kept for this session only: nothing written, and no Show or Copy without a password', not r['show'] and 'session only' in r['state'] and not await pg.evaluate(anywhere, TOK), r)

        # ---- remember it: a password of its own
        await pg.click('#ghRemember'); await pg.wait_for_timeout(300)
        r = await pg.evaluate("() => ({ open: $('#pwDlg').open, ok: $('#pwOk').textContent, two: !$('#pw2Row').classList.contains('hidden'), warn: $('#pwWarnAlt').textContent, old: $('#pwWarn').classList.contains('hidden') })")
        check('Remember asks for a password for the token, typed twice', r['open'] and r['ok'] == 'Protect token' and r['two'], r)
        check('…and says a forgotten one loses nothing on GitHub (not the project lock’s warning)', 'nothing is lost' in r['warn'] and r['old'], r)
        await pg.fill('#pw1', 'password12'); await pg.fill('#pw2', 'password12'); await pg.click('#pwOk'); await pg.wait_for_timeout(200)
        check('…a common password is refused', await pg.evaluate("() => $('#pwDlg').open && /first ones people try/.test($('#pwErr').textContent)"))
        await password(pg, PW, PW)
        r = await pg.evaluate("() => ({ rec: JSON.parse(localStorage.getItem(GH_VAULT_KEY)), box: $('#ghRemember').checked, remember: ghCfg().remember, state: $('#ghTokState').textContent, show: !$('#ghTokShow').classList.contains('hidden') })")
        rec = r['rec'] or {}
        check('the token is stored encrypted (Argon2id, 64 MiB, 3 passes), with only its last four characters in the clear',
              rec.get('kdf') == 'argon2id' and rec.get('m') == 65536 and rec.get('t') == 3 and rec.get('hint') == 'github_pat_…7f3a' and TOK not in json.dumps(rec) and not await pg.evaluate(anywhere, TOK), r)
        check('…Remember is on, and Show and Copy are offered', r['box'] and r['remember'] and r['show'] and 'unlocked for this session' in r['state'], r)

        # ---- a new session: locked until used, and never a prompt in the middle of typing
        # a new session, as a reload leaves it: the token gone from memory, the vault still stored. (Done in place: a real
        # reload of a page opened from a file can lose that page's recent storage writes under Playwright, which no browser
        # a person uses does; t59 checks the same through the idle lock.)
        await pg.evaluate("() => { ghTokenMem = ''; ghVault = null; ghTokBarLater = false; $('#ghDlg').open && $('#ghDlg').close(); }")
        r = await pg.evaluate("() => ({ mem: ghTokenMem, has: ghHasToken() })")
        check('after a reload the token is locked: not in memory, but known', r == {'mem': '', 'has': True}, r)
        before = hub.n
        await pg.evaluate("() => { P.title = 'Field notes'; ghLastAuto = 0; ghAfterSave(false); }"); await pg.wait_for_timeout(400)
        r = await pg.evaluate("() => ({ pw: $('#pwDlg').open, bar: !$('#ghTokBar').classList.contains('hidden'), msg: $('#ghTokMsg').textContent })")
        check('an automatic backup doesn’t ask for the password while you write; a notice says backups are paused', not r['pw'] and r['bar'] and 'paused' in r['msg'] and hub.n == before, r)
        await pg.evaluate("() => ghCheckNewer(true)")
        check('…and nothing is sent to GitHub while it’s locked', hub.n == before)
        await pg.evaluate("() => openGitHub()")
        r = await pg.evaluate("() => ({ mask: $('#ghTokMask').textContent, state: $('#ghTokState').textContent, box: $('#ghRemember').checked })")
        check('the dialog shows the locked token by its last four characters', r['mask'] == 'github_pat_…7f3a' and 'Locked until you use it' in r['state'] and r['box'], r)

        # ---- Back up now: asks once, wrong password first
        await pg.click('#ghNow')
        await password(pg, 'not the password')
        r = await pg.evaluate("() => ({ open: $('#pwDlg').open, err: $('#pwErr').textContent, mem: ghTokenMem })")
        check('a wrong password is refused, and the dialog stays with a plain message', r['open'] and 'didn’t unlock' in r['err'] and r['mem'] == '', r)
        await password(pg, PW, wait=3000)
        check('the right one unlocks it and the backup goes through', await pg.evaluate("() => ghTokenMem") == TOK and hub.n == before + 1, hub.n)
        await pg.evaluate("() => { ghLastAuto = 0; ghAfterSave(false); }"); await pg.wait_for_timeout(800)
        check('…later backups this session don’t ask again', not await pg.evaluate("() => $('#pwDlg').open") and hub.n == before + 2, hub.n)

        # ---- Show and Copy ask every time
        await pg.click('#ghTokShow'); await pg.wait_for_timeout(200)
        check('Show asks for the password even while the token is unlocked', await pg.evaluate("() => $('#pwDlg').open && $('#pwOk').textContent === 'Continue'"))
        await pg.click('#pwCancel'); await pg.wait_for_timeout(150)
        check('…cancelled, the token stays hidden', await pg.evaluate("() => $('#ghTokMask').textContent") == 'github_pat_…7f3a')
        await pg.click('#ghTokShow'); await password(pg, 'wrong again entirely')
        check('…a wrong password shows nothing', await pg.evaluate("() => $('#pwDlg').open && $('#ghTokMask').textContent === 'github_pat_…7f3a'"))
        await password(pg, PW)
        check('…the right one shows it', await pg.evaluate("() => $('#ghTokMask').textContent") == TOK)
        await pg.evaluate("() => { navigator.clipboard.writeText = t => { window.__clip = t; return Promise.resolve(); }; }")
        await pg.click('#ghTokCopy'); await password(pg, PW)
        check('Copy asks too, then copies it', await pg.evaluate("() => window.__clip") == TOK)

        # ---- Replace while unlocked: sealed again with the same password, no new one asked
        await pg.click('#ghTokReplace'); await pg.fill('#ghToken', TOK[:-4] + 'abcd'); await pg.dispatch_event('#ghToken', 'change'); await pg.wait_for_timeout(400)
        r = await pg.evaluate("async () => ({ pw: $('#pwDlg').open, hint: JSON.parse(localStorage.getItem(GH_VAULT_KEY)).hint, back: (await ghVaultOpen(%s)).tok })" % json.dumps(PW))
        check('replacing an unlocked token keeps the same password', not r['pw'] and r['hint'] == 'github_pat_…abcd' and r['back'] == TOK[:-4] + 'abcd', r)

        # ---- forgot the password: forget the token from the unlock prompt
        await pg.evaluate("() => { ghTokenMem = ''; ghVault = null; }")
        await pg.click('#ghTest'); await pg.wait_for_selector('#pwDlg[open]')
        check('the unlock prompt offers a way out for a forgotten password', await pg.evaluate("() => !$('#pwFresh').classList.contains('hidden') && $('#pwFresh').textContent.includes('Forget the token') && !$('#pwCancel').classList.contains('hidden')"))
        await pg.click('#pwFresh'); await pg.wait_for_selector('#askDlg[open]'); await pg.click('#askOk'); await pg.wait_for_timeout(300)
        r = await pg.evaluate("() => ({ vault: localStorage.getItem(GH_VAULT_KEY), mem: ghTokenMem, field: !$('#ghTokNew').classList.contains('hidden') })")
        check('…which removes it, ready for a new one', r == {'vault': None, 'mem': '', 'field': True}, r)
        await ctx.close()

        # ---- 3.0's plain-text token: used, offered a password, then removed
        ctx, pg = await page(init(dict(BASE, gh={'repo': 'me/backups', 'branch': 'main', 'folder': 'anabasis', 'auto': False, 'paths': {}, 'remember': True}),
                                  f"localStorage.setItem('anabasis.ghToken', {json.dumps(TOK)});"))
        await pg.wait_for_timeout(800)
        r = await pg.evaluate("() => ({ mem: ghTokenMem, bar: !$('#ghTokBar').classList.contains('hidden'), msg: $('#ghTokMsg').textContent, plain: localStorage.getItem('anabasis.ghToken') })")
        check('a token 3.0 stored as plain text is still used, and a notice offers a password', r['mem'] == TOK and r['bar'] and 'without a password' in r['msg'] and r['plain'] == TOK, r)
        await pg.click('#ghTokGo'); await password(pg, PW, PW)
        r = await pg.evaluate("() => ({ plain: localStorage.getItem('anabasis.ghToken'), vault: !!ghVaultRec(), bar: $('#ghTokBar').classList.contains('hidden') })")
        check('…choosing one seals it and removes the plain-text copy', r == {'plain': None, 'vault': True, 'bar': True}, r)
        await ctx.close()
        ctx, pg = await page(init(dict(BASE, gh={'repo': 'me/backups', 'remember': False, 'paths': {}}), f"localStorage.setItem('anabasis.ghToken', {json.dumps(TOK)});"))
        check('a leftover plain-text token that wasn’t meant to be remembered is removed on start', await pg.evaluate("() => localStorage.getItem('anabasis.ghToken') === null && ghTokenMem === ''"))

        # ---- a tampered record
        r = await pg.evaluate("""async () => {
          await ghVaultCreate('github_pat_x', 'paper lantern orchard'); const rec = JSON.parse(localStorage.getItem(GH_VAULT_KEY));
          localStorage.setItem(GH_VAULT_KEY, JSON.stringify(Object.assign({}, rec, { m: 4194304 }))); const huge = ghVaultRec();
          const d = b64ToBytes(rec.data); d[0] ^= 1; localStorage.setItem(GH_VAULT_KEY, JSON.stringify(Object.assign({}, rec, { data: bytesToB64(d) })));
          let opened = 'yes'; try { await ghVaultOpen('paper lantern orchard'); } catch (e) { opened = 'no'; }
          localStorage.setItem(GH_VAULT_KEY, '{"v":2,"__proto__":{"x":1}}'); const junk = ghVaultRec();
          return { huge, opened, junk, polluted: ({}).x }; }""")
        check('a record asking for 4 GiB of memory is ignored; a changed one won’t open; junk is ignored', r == {'huge': None, 'opened': 'no', 'junk': None, 'polluted': None}, r)
        await ctx.close()
        await b.close()
    print('ERRS', errs)
    return ok and not errs

if __name__ == '__main__':
    sys.exit(0 if asyncio.run(main()) else 1)
