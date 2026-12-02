"""3.1 GitHub backups keep pictures beside the project: a folder per project with project.json and pictures/, each
picture sent once (named by its SHA-256, checked when it comes back), a locked project's pictures sealed and named by
an HMAC, opening on another device, History across 3.0's single file and the folder, and hostile backups (a changed
picture, swapped sealed pictures, a name that climbs out of the folder, a picture that isn't the kind it says)."""
import asyncio, base64, hashlib, json, re, struct, sys, zlib
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from ghmock import Repo
from playwright.async_api import async_playwright

PW = 'correct horse battery'


def png(rgb, w=24, h=16):
    raw = b''.join(b'\0' + bytes(rgb) * w for _ in range(h))
    chunk = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')


RED, BLUE, GREEN = png((200, 30, 30)), png((30, 30, 200)), png((30, 160, 60))
url = lambda b: 'data:image/png;base64,' + base64.b64encode(b).decode()
fig = lambda k: f'<figure data-size="full"><img data-asset="{k}" alt="{k}"><figcaption>{k}</figcaption></figure>'
PROJECT = {'app': 'Anabasis', 'format': 2, 'id': 'p_fieldnotes01', 'title': 'Field notes', 'created': '2026-11-01T09:00:00Z', 'modified': '2026-11-30T09:00:00Z',
           'docs': [{'id': 'd1', 'title': 'Chapter one', 'html': '<p>Opening words.</p>' + fig('a_red') + fig('a_blue') + fig('a_red2')},
                    {'id': 'd2', 'title': 'Chapter two', 'html': '<p>More.</p>'}],
           'assets': {'a_red': {'name': 'red.png', 'type': 'image/png', 'data': url(RED), 'w': 24, 'h': 16},
                      'a_blue': {'name': 'blue.png', 'type': 'image/png', 'data': url(BLUE), 'w': 24, 'h': 16},
                      'a_red2': {'name': 'red again.png', 'type': 'image/png', 'data': url(RED), 'w': 24, 'h': 16}}}
DIR = 'anabasis/Field-notes-' + PROJECT['id'][-6:]
PRE = "delete window.showSaveFilePicker; localStorage.setItem('commonplace.prefs', JSON.stringify({startHome:false,toured:true,seenVersion:'99.0.0',gh:{repo:'me/backups',branch:'main',folder:'anabasis',auto:false,paths:{},remember:false}}))"
sha256 = lambda b: hashlib.sha256(b).hexdigest()


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    repo = Repo()
    async with async_playwright() as pw:
        b = await pw.chromium.launch()

        async def device():
            ctx = await b.new_context(viewport={'width': 1280, 'height': 860})
            await ctx.add_init_script(PRE); await ctx.route('https://api.github.com/**', repo.route)
            pg = await ctx.new_page()
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
            await pg.goto(URL); await pg.wait_for_timeout(1300)
            await pg.evaluate("() => { ghTokenMem = 'github_pat_test'; }")
            return ctx, pg

        backup = "async () => { await ghBackup(true); return $('#ghStatus').textContent; }"
        A_ctx, A = await device()
        await A.evaluate("t => { dirtyFile = false; return loadProjectText(t, null, 'Field notes.json'); }", json.dumps(PROJECT)); await A.wait_for_timeout(500)
        check('the project opens with its three pictures (two the same)', await A.evaluate("() => Object.keys(P.assets).length") == 3)

        # ---- the first backup, into an empty repository
        st = await A.evaluate(backup)
        f = repo.files()
        pj = f'{DIR}/project.json'
        check('an empty repository gets a note on what’s there, then the backup', 'anabasis/README.md' in f and pj in f and 'Backed up' in st, (list(f), st))
        check('…each picture once, named by its SHA-256, as the picture itself (GitHub can show it)',
              {k for k in f if '/pictures/' in k} == {f'{DIR}/pictures/{sha256(RED)}.png', f'{DIR}/pictures/{sha256(BLUE)}.png'}
              and repo.read(f'{DIR}/pictures/{sha256(RED)}.png') == RED, [k for k in f if '/pictures/' in k])
        o = json.loads(repo.read(pj))
        check('project.json names its pictures rather than holding them', o.get('assetsIn') == 'gh' and 'iVBOR' not in repo.read(pj).decode()
              and o['assets']['a_red']['ref'] == o['assets']['a_red2']['ref'] == f'{sha256(RED)}.png' and o['assets']['a_blue'].get('name') == 'blue.png', o.get('assets'))

        # ---- later backups send only what changed
        n = repo.count('POST', r'/git/blobs$')
        await A.evaluate("() => { P.docs[1].html = '<p>More, and then some.</p>'; }")
        st = await A.evaluate(backup)
        check('a backup with no new pictures sends no picture', not any(p.startswith(DIR + '/pictures/') for p in repo.changed[-1]) and 'new picture' not in repo.commits[repo.head]['message'], repo.commits[repo.head]['message'])
        n = repo.count('POST', r'/git/blobs$')
        await A.evaluate("u => { P.assets.a_green = { name: 'green.png', type: 'image/png', data: u, w: 24, h: 16 }; const d = P.docs[1]; d.html += '<figure><img data-asset=\"a_green\" alt=\"g\"></figure>'; }", url(GREEN))
        await A.evaluate(backup)
        check('a new picture is sent once, with the text, and the backup says so', [p for p in repo.changed[-1] if '/pictures/' in p] == [f'{DIR}/pictures/{sha256(GREEN)}.png'] and ', 1 new picture' in repo.commits[repo.head]['message'] and f'{DIR}/pictures/{sha256(GREEN)}.png' in repo.files(), repo.commits[repo.head]['message'])
        await A.evaluate("() => { const d = P.docs[1]; d.html = d.html.split('<figure><img data-asset').shift(); delete P.assets.a_green; }")
        await A.evaluate(backup)
        check('a picture the project no longer uses leaves the folder…', f'{DIR}/pictures/{sha256(GREEN)}.png' not in repo.files() and 'a_green' not in json.loads(repo.read(pj))['assets'], list(repo.files()))
        prev = [c for c in repo.commits if c != repo.head and f'{DIR}/pictures/{sha256(GREEN)}.png' in repo.files(c)]
        check('…but stays in the backup that used it, so History still opens it whole', len(prev) == 1)
        await A.evaluate("u => { P.assets.a_green = { name: 'green.png', type: 'image/png', data: u, w: 24, h: 16 }; P.docs[1].html += '<figure><img data-asset=\"a_green\" alt=\"g\"></figure>'; }", url(GREEN))
        await A.evaluate(backup)
        pid = await A.evaluate("() => P.id")
        check('this browser remembers the folder', await A.evaluate("() => ghCfg().paths[P.id]") == pj)

        # ---- another device: Open a project
        B_ctx, B = await device()
        await B.evaluate("() => openFromGitHub()"); await B.wait_for_timeout(900)
        rows = await B.evaluate("() => $$('#ghHist li').map(l => l.textContent)")
        check('Open a project lists the folder by the project’s name', len(rows) == 1 and rows[0].startswith('Field notes') and PROJECT['id'][-6:] not in rows[0], rows)
        await B.evaluate("() => { dirtyFile = false; }")
        await B.click(f'#ghHist [data-ghopen="{pj}"]'); await B.wait_for_timeout(1500)
        r = await B.evaluate("() => ({ t: P.title, n: Object.keys(P.assets).length, red: P.assets.a_red.data, green: P.assets.a_green.data, red2: P.assets.a_red2.data, path: ghCfg().paths[P.id] })")
        check('it opens with every picture back as it was', r['t'] == 'Field notes' and r['n'] == 4 and r['red'] == url(RED) and r['red2'] == url(RED) and r['green'] == url(GREEN) and r['path'] == pj, {k: (v[:40] if isinstance(v, str) else v) for k, v in r.items()})
        r = await B.evaluate("() => { openDoc('d1'); return $$('#editor img[data-asset]').map(i => i.getAttribute('src') ? i.getAttribute('src').slice(0, 22) : '(none)'); }")
        check('…and the pictures show in the document', len(r) == 3 and all(x.startswith(('blob:', 'data:image/png')) for x in r), r)

        # ---- History: 3.0's single file and the folder, newest first
        legacy = DIR + '.json'
        old = dict(PROJECT, title='Field notes (3.0)'); repo.write({legacy: json.dumps(old)}, 'Back up “Field notes”: from 3.0')
        repo.commits[repo.head]['date'] = '2026-11-20T09:00:00Z'
        await B.evaluate("() => { $('#ghDlg').open || openGitHub(); }")
        await B.click('#ghHistory'); await B.wait_for_timeout(700)
        h = await B.evaluate("() => $$('#ghHist li button').map(b => b.dataset.path)")
        check('History shows the folder’s backups and the 3.0 file’s, newest first', h[:-1] == [pj] * 5 and h[-1] == legacy, h)
        await B.evaluate("() => { dirtyFile = false; }")
        await B.click(f'#ghHist [data-path="{legacy}"]'); await B.click('#askOk'); await B.wait_for_timeout(1200)
        check('…and a 3.0 backup still opens, pictures and all', await B.evaluate("() => [P.title, Object.keys(P.assets).length]") == ['Field notes (3.0)', 3])

        # ---- hostile backups
        async def try_open(pg, path):
            await pg.evaluate("() => { dirtyFile = false; P.title = 'Untouched'; }")
            msgs = []
            await pg.evaluate("() => { window.__toasts = []; const t = toast; window.toast = (m, ...x) => { window.__toasts.push(m); return t(m, ...x); }; }")
            try: await pg.evaluate("p => ghOpenPath(p, null, null)", path)
            except Exception as e: msgs.append(str(e))
            await pg.wait_for_timeout(300)
            return await pg.evaluate("() => ({ title: P.title, toasts: window.__toasts })")
        good = repo.read(f'{DIR}/pictures/{sha256(BLUE)}.png')
        repo.write({f'{DIR}/pictures/{sha256(BLUE)}.png': good[:-12] + b'\0' * 12}, 'someone edits a picture on github.com')
        r = await try_open(B, pj)
        check('a picture changed on GitHub is caught by its fingerprint, and nothing is opened', r['title'] == 'Untouched' and any('fingerprint' in t for t in r['toasts']), r)
        repo.write({f'{DIR}/pictures/{sha256(BLUE)}.png': good})
        bad = json.loads(repo.read(pj)); bad['assets']['a_blue']['ref'] = '../../../secrets.png'
        repo.write({pj: json.dumps(bad)})
        r = await try_open(B, pj)
        check('a picture name that climbs out of the folder is refused', r['title'] == 'Untouched' and any('doesn’t accept' in t for t in r['toasts']), r)
        bad['assets']['a_blue']['ref'] = f'{sha256(BLUE)}.png'; bad['assets']['a_blue']['type'] = 'image/gif'
        repo.write({pj: json.dumps(bad)})
        r = await try_open(B, pj)
        check('a picture that isn’t the kind it says is refused', r['title'] == 'Untouched' and any('kind it says' in t for t in r['toasts']), r)
        bad['assets']['a_blue']['type'] = 'image/png'; repo.write({pj: json.dumps(bad), f'{DIR}/pictures/{sha256(BLUE)}.png': None})
        r = await try_open(B, pj)
        check('a missing picture stops the open with a plain message', r['title'] == 'Untouched' and any('isn’t on GitHub' in t for t in r['toasts']), r)
        repo.write({f'{DIR}/pictures/{sha256(BLUE)}.png': good})
        check('a GitHub backup opened as an ordinary file is turned away with directions', await B.evaluate("async t => { dirtyFile = false; P.title = 'Untouched'; await loadProjectText(t, null, 'project.json'); return P.title; }", repo.read(pj).decode()) == 'Untouched')
        await B_ctx.close()

        # ---- a locked project: pictures sealed, names that give nothing away (GitHub has newer, hostile edits: back up anyway)
        await A.evaluate("() => { window.ask = async () => true; }")
        await A.evaluate("async pw => { LOCK = await newLock(pw); document.body.classList.add('locked'); markDirty(); }", PW)
        await A.evaluate(backup)
        f = repo.files(); pics = sorted(k for k in f if k.startswith(DIR + '/pictures/') and k.endswith('.bin'))
        env = json.loads(repo.read(pj))
        check('a locked project’s text goes up sealed', env.get('encrypted') == 1 and 'Field notes' not in repo.read(pj).decode() and 'assetsIn' not in repo.read(pj).decode(), list(env))
        check('…its three different pictures sealed too, named by an HMAC, not their fingerprint', len(pics) == 3 and all(re.fullmatch(r'[0-9a-f]{40}\.bin', p.rsplit('/', 1)[1]) for p in pics)
              and all(b'IHDR' not in repo.read(p) for p in pics) and not any(sha256(x) in ' '.join(pics) for x in (RED, BLUE, GREEN)), pics)
        await A.evaluate(backup)
        check('…and not sent again on the next backup', sorted(k for k in repo.files() if k.startswith(DIR + '/pictures/') and k.endswith('.bin')) == pics and repo.count('POST', r'/git/blobs$') > 0)

        C_ctx, C = await device()
        await C.evaluate("() => { dirtyFile = false; }")
        await C.evaluate("() => { window.__toasts = []; const t = toast; window.toast = (m, ...x) => { window.__toasts.push(m); return t(m, ...x); }; }")
        t = asyncio.ensure_future(C.evaluate("p => ghOpenPath(p, null, null).catch(e => { window.__err = e.message; })", pj))
        await C.wait_for_selector('#pwDlg[open]', timeout=8000)
        await C.fill('#pw1', PW); await C.click('#pwOk')
        await t; await C.wait_for_timeout(1500)
        r = await C.evaluate("() => ({ t: P.title, locked: !!LOCK, red: (P.assets.a_red || {}).data, green: (P.assets.a_green || {}).data })")
        check('another device opens the locked backup with the password, pictures and all', r['t'] == 'Field notes' and r['locked'] and r['red'] == url(RED) and r['green'] == url(GREEN), {k: (v[:40] if isinstance(v, str) else v) for k, v in r.items()})
        a, b2 = repo.read(pics[0]), repo.read(pics[1])
        repo.write({pics[0]: b2, pics[1]: a}, 'swap two sealed pictures')
        await C.evaluate("() => { dirtyFile = false; P.title = 'Untouched'; }")
        t = asyncio.ensure_future(C.evaluate("p => ghOpenPath(p, null, null)", pj))
        try: await C.wait_for_selector('#pwDlg[open]', timeout=4000); await C.fill('#pw1', PW); await C.click('#pwOk')
        except Exception: pass  # this browser already holds the project's key
        await t; await C.wait_for_timeout(800)
        check('sealed pictures swapped on GitHub won’t open, as each is bound to its name', await C.evaluate("() => P.title") == 'Untouched')
        await C_ctx.close(); await A_ctx.close()
        await b.close()
    print('ERRS', [e for e in errs if 'Failed to load resource' not in e])
    return ok and not [e for e in errs if 'Failed to load resource' not in e]

if __name__ == '__main__':
    sys.exit(0 if asyncio.run(main()) else 1)
