"""3.0 your settings: export them to a file, import them in another browser (all areas or some), reset one area at a
time. The file never holds the GitHub token, usage counts or anything about a project; a file from elsewhere is read
as untrusted (only listed settings, of the right kind and size, colors as #RRGGBB, nothing that reaches a prototype)."""
import asyncio, json
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from playwright.async_api import async_playwright

PREFS = "if (!localStorage.getItem('commonplace.prefs')) localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '9.9.9', autoBackup: false, instNever: true }))"
IMPORT = """async t => { pickFile = async () => new File([t], 'settings.json', { type: 'application/json' }); openSettings(); $('#stImport').click(); await new Promise(r => setTimeout(r, 300));
  return { open: $('#stxDlg').open, areas: $$('#stxList input').map(i => [i.dataset.stx, i.checked]), toast: $('#toast').textContent }; }"""


async def restart(pg):  # press the dialog's button: the settings take hold in the open page, which isn't reloaded
    await pg.evaluate("window.__same = 1"); await pg.click('#stxOk'); await pg.wait_for_timeout(500)
    assert await pg.evaluate("() => window.__same === 1"), 'the page reloaded'


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        async def browser():
            ctx = await b.new_context(viewport={'width': 1280, 'height': 860}, accept_downloads=True); await ctx.add_init_script(PREFS)
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200])); await pg.goto(URL); await pg.wait_for_timeout(1000); return ctx, pg

        # ---- one browser, set up the way someone likes it
        ctxA, A = await browser()
        await A.evaluate("""() => { Object.assign(PREFS, { myName: 'Dana Whitfield', dailyGoal: 600, scrSize: 19, twAlways: true, typewriter: true, tbHidden: ['cite', 'mark'], homeCards: [{ k: 'goal', hide: true }],
            readerZoom: 1.4, autoBackup: true, offline: true, noteTpls: [{ id: 'my-archive', name: 'Archive box', body: 'Box {{date}}', kind: 'quote', tags: ['archive'] }], orcManner: 'gentle',
            uses: { 'd:settingsDlg': 40 }, useDays: 12, seenVersion: '3.0.0', padPos: { x: 4, y: 9 } });
          const g = ghCfg(); Object.assign(g, { repo: 'dana/backups', branch: 'main', folder: 'anabasis', auto: true, remember: true, paths: { [P.id]: 'anabasis/x.json' } }); ghTokenMem = 'github_pat_SECRET';
          localStorage.setItem(GH_TOKEN_KEY, 'github_pat_SECRET'); savePrefs();
          setTheme('dark'); lsSet(PAL_KEY, 'custom'); lsSet(PAL_CUSTOM_KEY, JSON.stringify({ base: 'dark', bg: '#101820', page: '#1B2430', ink: '#E8ECF1', accent: '#F2A541' })); }""")
        await A.evaluate("() => openSettings()")
        async with A.expect_download() as dl: await A.click('#stExport')
        d = await dl.value; text = open(await d.path()).read(); f = json.loads(text)
        check('Export settings downloads a settings file', d.suggested_filename.startswith('Anabasis settings') and f['app'] == 'Anabasis' and f['kind'] == 'settings' and f['v'] == 1, d.suggested_filename)
        check('…grouped in six areas', sorted(f['areas']) == ['github', 'look', 'reading', 'saving', 'tools', 'writing'], sorted(f['areas']))
        check('…with what was set in each, the theme and your own colors included', f['areas']['writing']['myName'] == 'Dana Whitfield' and f['areas']['writing']['scrSize'] == 19 and f['areas']['look']['tbHidden'] == ['cite', 'mark']
              and f['areas']['look']['@palette'] == 'custom' and f['areas']['look']['@custom']['accent'] == '#F2A541' and f['areas']['look']['@theme'] == 'dark' and f['areas']['tools']['noteTpls'][0]['name'] == 'Archive box', f['areas'].get('look'))
        check('…never the GitHub token, nor “remember”, nor a project’s file path', 'SECRET' not in text and f['areas']['github']['gh'] == {'repo': 'dana/backups', 'branch': 'main', 'folder': 'anabasis', 'auto': True} and 'paths' not in text, f['areas']['github'])
        check('…nor usage counts, positions or one-time notices', all(x not in text for x in ['"uses"', 'useDays', 'seenVersion', 'padPos', 'toured']))

        # ---- another browser: import everything
        ctxB, B = await browser()
        r = await B.evaluate(IMPORT, text)
        check('Import settings lists the areas in the file, all chosen', r['open'] and [a for a, c in r['areas']] == ['writing', 'look', 'reading', 'saving', 'tools', 'github'] and all(c for a, c in r['areas']), r)
        await restart(B)
        r = await B.evaluate("() => ({ name: PREFS.myName, size: PREFS.scrSize, tw: PREFS.twAlways, hid: PREFS.tbHidden, zoom: PREFS.readerZoom, off: PREFS.offline, tpl: (PREFS.noteTpls || [])[0], gh: { repo: ghCfg().repo, auto: ghCfg().auto, remember: !!ghCfg().remember }, tok: ghToken(),"
                             " pal: paletteNow(), theme: document.documentElement.dataset.theme, bg: getComputedStyle(document.documentElement).getPropertyValue('--bg').trim(), uses: (PREFS.uses || {})['d:settingsDlg'] || 0 })")
        check('…and they’re in force at once, without a restart: writing, layout, reading, saving, tools', r['name'] == 'Dana Whitfield' and r['size'] == 19 and r['tw'] and r['hid'] == ['cite', 'mark'] and r['zoom'] == 1.4 and r['off'] and r['tpl']['name'] == 'Archive box', r)
        check('…the theme and your own colors too', r['pal'] == 'custom' and r['theme'] == 'dark' and r['bg'].upper() == '#101820', r)
        check('…GitHub’s repository and settings, with no token and nothing remembered', r['gh'] == {'repo': 'dana/backups', 'auto': True, 'remember': False} and r['tok'] == '', r)
        check('…and this browser’s own counts aren’t replaced', r['uses'] < 40, r)

        # ---- only some areas
        await B.evaluate("() => { PREFS.myName = 'Lee Chen'; PREFS.readerZoom = 1; savePrefs(); }")
        r = await B.evaluate(IMPORT, text)
        await B.evaluate("() => { $$('#stxList input').forEach(i => { i.checked = i.dataset.stx === 'reading'; }); $('#stxList').dispatchEvent(new Event('change')); }")
        await restart(B)
        r = await B.evaluate("() => [PREFS.myName, PREFS.readerZoom]")
        check('importing one area leaves the others as they were', r == ['Lee Chen', 1.4], r)

        # ---- reset one area
        await B.evaluate("() => { openSettings(); $('#stReset').click(); }"); await B.wait_for_timeout(200)
        r = await B.evaluate("() => ({ open: $('#stxDlg').open, areas: $$('#stxList input').map(i => [i.dataset.stx, i.checked]), ok: $('#stxOk').disabled, danger: $('#stxOk').classList.contains('danger') })")
        check('Reset lists every area, none chosen until you choose', r['open'] and len(r['areas']) == 6 and not any(c for a, c in r['areas']) and r['ok'] and r['danger'], r)
        await B.evaluate("() => { $('#stxList input[data-stx=writing]').checked = true; $('#stxList').dispatchEvent(new Event('change')); }")
        await restart(B)
        r = await B.evaluate("() => ({ name: PREFS.myName || '', size: PREFS.scrSize, tw: !!PREFS.twAlways, spell: PREFS.spellcheck, goal: PREFS.uncitedMin, hid: PREFS.tbHidden, pal: paletteNow(), off: !!PREFS.offline, title: P.title, stored: JSON.parse(localStorage.getItem('commonplace.prefs')).myName || '' })")
        check('resetting Writing puts its settings back to how they start (spellcheck on, 40 words) and leaves layout, theme and saving alone', r['name'] == '' and r['size'] is None and not r['tw'] and r['spell'] is True and r['goal'] == 40 and r['hid'] == ['cite', 'mark'] and r['pal'] == 'custom' and r['off'] and r['stored'] == '', r)
        await B.evaluate("() => { $('#stReset'); openSettings(); $('#stReset').click(); $('#stxList input[data-stx=look]').checked = true; $('#stxList').dispatchEvent(new Event('change')); }")
        await restart(B)
        r = await B.evaluate("() => ({ hid: PREFS.tbHidden || null, pal: paletteNow(), custom: localStorage.getItem(PAL_CUSTOM_KEY), shown: document.documentElement.dataset.palette, bg: getComputedStyle(document.documentElement).getPropertyValue('--bg').trim().toUpperCase() })")
        check('resetting Look and layout brings back the standard theme and toolbar, on screen at once', r['hid'] is None and r['pal'] == 'map' and r['custom'] is None and r['shown'] == 'map' and r['bg'] != '#101820', r)

        # ---- the work survives a restart, unsaved changes and all
        await B.evaluate("() => { editor.innerHTML = '<p>Typed just before importing.</p>'; onEdit(); }"); await B.wait_for_timeout(200)
        r = await B.evaluate(IMPORT, text)
        await restart(B)
        r = await B.evaluate("() => ({ txt: editor.textContent, dirty: dirtyFile })")
        check('unsaved writing is untouched, still marked unsaved', 'Typed just before importing.' in r['txt'] and r['dirty'], r)
        # a locked project stays open: no restart, so no password to enter again
        await B.evaluate("async () => { LOCK = await newLock('correct horse battery'); document.body.classList.add('locked'); }")
        r = await B.evaluate(IMPORT, text)
        await restart(B)
        r = await B.evaluate("() => ({ locked: !!LOCK, pw: $('#pwDlg').open, name: PREFS.myName })")
        check('a locked project stays open and unlocked while settings are imported', r == {'locked': True, 'pw': False, 'name': 'Dana Whitfield'}, r)
        await B.evaluate("() => { LOCK = null; document.body.classList.remove('locked'); }")

        # ---- a hostile or broken file
        bad = {'app': 'Anabasis', 'kind': 'settings', 'v': 1, 'areas': {
            'writing': {'myName': 'Sam Ortiz', 'scrSize': '9999px; color:red', 'dailyGoal': 'lots', '__proto__': {'polluted': 1}, 'uses': {'x': 1}, 'secret': 'nope'},
            'look': {'tbHidden': ['cite', '"><img src=x onerror=alert(1)>', 7], '@palette': 'evil', '@custom': {'base': 'dark', 'bg': 'red;background:url(https://example.org/x)', 'page': '#000000', 'ink': '#ffffff', 'accent': '#ff0000'}, '@theme': 'blue'},
            'tools': {'noteTpls': [{'id': 'ok', 'name': '<b>Bold</b>', 'kind': '"><svg onload=alert(1)>', 'tags': ['a', 5], 'body': 'x'}, {'id': '../../bad', 'name': 'x'}], 'rvMsg': 'x' * 30000},
            'github': {'gh': {'repo': '../../etc', 'branch': 'main;rm', 'folder': '../up', 'auto': 'yes', 'token': 'ghp_x', 'remember': True}},
            'nonsense': {'a': 1}}}
        r = await B.evaluate("""t => { const out = {}; let p; try { p = settingsParse(t); } catch (e) { return { err: e.message }; } out.areas = p.areas; out.proto = ({}).polluted === undefined && Object.prototype.polluted === undefined; return out; }""", json.dumps(bad).replace('"__proto__"', '"__proto__"'))
        a = r.get('areas', {})
        check('a hostile file: only listed settings of the right kind are taken', a.get('writing') == {'myName': 'Sam Ortiz'} and r['proto'], a.get('writing'))
        check('…toolbar ids, theme names and colors are checked, so nothing can slip into the page or its styles', a.get('look') == {'tbHidden': ['cite']}, a.get('look'))
        check('…note templates are trimmed to plain fields, odd kinds and ids dropped', a.get('tools', {}).get('noteTpls') == [{'id': 'ok', 'name': '<b>Bold</b>', 'hint': '', 'title': '', 'kind': 'idea', 'tags': ['a'], 'body': 'x'}] and 'rvMsg' not in a.get('tools', {}), a.get('tools'))
        check('…GitHub settings that aren’t a repository name or a safe folder fall back, and a token in the file is ignored', a.get('github', {}).get('gh') == {'repo': '', 'branch': 'main', 'folder': 'anabasis', 'auto': False}, a.get('github'))
        for t, want in [('not json', 'isn’t JSON'), ('{"app":"Anabasis","format":2,"docs":[]}', 'isn’t an Anabasis settings file'), ('{"app":"Anabasis","kind":"settings","v":1,"areas":{"writing":{"scrSize":"big"}}}', 'nothing Anabasis can use')]:
            r = await B.evaluate(IMPORT, t)
            check(f'a file that isn’t settings says so ({want})', not r['open'] and want in r['toast'], r)
        await b.close()
    check('no page errors', not errs, errs)
    print('ALL PASS' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    raise SystemExit(0 if asyncio.run(main()) else 1)
