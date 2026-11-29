"""3.0 usage summary: tools you open are counted on this device; the summary is shown in full before anything is sent,
holds counts only (no titles, text or names, even from a hostile project or commands added later), opens as a GitHub
issue or copies, can be cleared, and counting can be turned off."""
import asyncio, json, urllib.parse
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from playwright.async_api import async_playwright

SECRET = 'Zanzibar-Whitfield-7731'


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs, sent = [], []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1440, 'height': 900})
        await ctx.add_init_script("localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '9.9.9' }))")
        async def deny(r): sent.append(r.request.url); await r.abort()
        await ctx.route(lambda u: not u.startswith('file:') and not u.startswith('data:') and not u.startswith('blob:'), deny)
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        await pg.goto(URL); await pg.wait_for_timeout(1500)

        r = await pg.evaluate("() => ({ days: PREFS.useDays, since: PREFS.usesSince, uses: PREFS.uses })")
        check('opening Anabasis counts one day, and nothing else yet', r['days'] == 1 and r['since'] and not r['uses'], r)

        # a project full of personal words: titles, notes, sources, a custom style name
        await pg.evaluate(f"""() => {{ P.title = 'Dana Whitfield {SECRET}'; P.docs[0].title = 'Chapter {SECRET}'; P.notes.push(Object.assign(P.notes[0] ? JSON.parse(JSON.stringify(P.notes[0])) : {{}}, {{ id: 'nx', title: 'Note {SECRET}', body: '{SECRET}' }}));
          P.goal.kind = 'book'; STYLES['my-{SECRET}-style'] = Object.assign({{}}, STYLES['osint'] || STYLES.apa, {{ custom: true, label: '{SECRET}' }}); P.docs[0].style = 'my-{SECRET}-style'; COMMANDS.push(['Open {SECRET}', () => {{}}]); renderAll(); }}""")
        # use some tools: two dialogs, a command from the palette, a search result, an export kind
        await pg.evaluate("() => { openQuickPrint(); $('#qpDlg').close(); openQuickPrint(); $('#qpDlg').close(); openPaper(); $('#paperDlg').close(); }")
        await pg.evaluate("() => { openPalette(); $('#palQ').value = 'Templates: front'; renderPalette(); runPal(0); }"); await pg.wait_for_timeout(200)
        await pg.evaluate("() => $$('dialog[open]').forEach(d => d.close())")
        await pg.evaluate(f"() => {{ openPalette(); $('#palQ').value = 'Open {SECRET}'; renderPalette(); runPal(0); }}"); await pg.wait_for_timeout(100)
        await pg.evaluate("() => { openPalette(); $('#palQ').value = 'Chapter'; renderPalette(); runPal(palItems.findIndex(i => i.kind === 'Document')); }"); await pg.wait_for_timeout(100)
        await pg.evaluate("() => $('#exportMenu').querySelector('[data-x=qprint]').click()"); await pg.wait_for_timeout(150)
        await pg.evaluate("() => $$('dialog[open]').forEach(d => d.close())")
        await pg.evaluate("() => { const d = document.createElement('dialog'); d.id = 'zz" + SECRET.replace('-', '') + "'; d.innerHTML = '<h3>" + SECRET + "</h3>'; document.body.append(d); d.showModal(); d.close(); }")
        u = await pg.evaluate("() => PREFS.uses")
        check('dialogs you open are counted by their own id', u.get('d:qpDlg') == 3 and u.get('d:paperDlg') == 1, u)
        check('…the command you ran from the palette', any(k.startswith('c:Templates') for k in u), u)
        check('…a palette search by what kind of thing it found, not what you typed', u.get('s:document') == 1 and not any('Chapter' in k for k in u), u)
        check('…and the export kind', u.get('x:qprint') == 1, u)
        check('a command added after start-up, or a dialog made on the fly, isn’t counted', not any(SECRET.split('-')[0] in k for k in u), u)

        await pg.evaluate("() => openUsage()"); await pg.wait_for_timeout(300)
        t = await pg.inner_text('#usageText')
        check('Share a usage summary shows the whole summary first', await pg.evaluate("$('#usageDlg').open") and t.startswith('Anabasis usage summary'), t[:200])
        check('…with the version, browser and how long it’s been counting', 'Anabasis ' in t and 'counting since' in t and '1 day with Anabasis open' in t, t[:400])
        check('…the shape of the open project, in counts', 'open project: book;' in t and 'notes' in t and 'sources' in t and 'a custom style' in t, t)
        check('…what you used, by the names Anabasis gives them', 'opened Print or save as PDF' in t and 'command: Templates' in t and 'export: qprint' in t, t)
        check('…and nothing you wrote: no titles, notes, names or style names', SECRET not in t and 'Whitfield' not in t, t)
        await pg.evaluate("() => { window.__opened = []; window.open = (...a) => { window.__opened.push(a); }; }")
        await pg.click('#usageGitHub')
        o = await pg.evaluate("() => window.__opened")
        q = urllib.parse.parse_qs(urllib.parse.urlparse(o[0][0]).query)
        check('Open on GitHub starts an issue with exactly that summary, labeled', o[0][0].startswith('https://github.com/gmichaelrapp/anabasis/issues/new?') and q['body'][0] == '```\n' + t + '\n```' and q['labels'][0].startswith('usage') and o[0][2] == 'noopener', q.get('labels'))
        check('…and Anabasis itself sent nothing anywhere', not sent, sent[:3])

        # a huge number of counts is kept in bounds, and the address stays short enough for GitHub
        await pg.evaluate("() => { for (let i = 0; i < 1000; i++) PREFS.uses['d:fake' + i] = 1; }")
        check('counts can’t grow without limit', await pg.evaluate("() => { const n = Object.keys(PREFS.uses).length; useBump('d:qpDlg'); return n; }") >= 400)
        await pg.evaluate("() => openUsage()"); await pg.click('#usageGitHub')
        o = await pg.evaluate("() => window.__opened")
        check('…and the GitHub address stays short enough for GitHub to take', len(o[-1][0]) < 8000, len(o[-1][0]))

        # hostile values in stored counts don't break or inject
        await pg.evaluate("async () => { PREFS.uses = { 'd:<img src=x onerror=alert(1)>': 3, 'x:ok': 'NaN', 'c:fake': -5 }; await openUsage(); }")
        r = await pg.evaluate("() => ({ imgs: $('#usageText').querySelectorAll('img').length, t: $('#usageText').textContent })")
        check('stored counts are shown as text, never as markup, and nonsense is left out', r['imgs'] == 0 and 'NaN' not in r['t'] and 'fake' not in r['t'], r['t'][-200:])

        # clear, and turn counting off
        await pg.click('#usageClear'); await pg.wait_for_timeout(150); await pg.click('#askOk'); await pg.wait_for_timeout(200)
        r = await pg.evaluate("() => ({ uses: PREFS.uses, open: $('#usageDlg').open, t: $('#usageText').textContent })")
        check('Clear the counts empties them and shows the fresh summary', not r['uses'] and r['open'] and 'Nothing counted yet' in r['t'], r)
        await pg.click('#usageOn'); await pg.wait_for_timeout(100)
        await pg.evaluate("() => { $('#usageDlg').close(); openQuickPrint(); $('#qpDlg').close(); }")
        r = await pg.evaluate("() => ({ off: PREFS.useCount, uses: PREFS.uses, saved: JSON.parse(localStorage.getItem('commonplace.prefs')).useCount })")
        check('with counting off, nothing more is counted, and that choice is kept', r['off'] is False and not r['uses'] and r['saved'] is False, r)
        check('it’s in Help and the command palette', await pg.evaluate("!!$('#helpUsage') && COMMANDS.some(c => /usage summary/.test(c[0]))"))
        await b.close()
    check('no page errors', not errs, errs[:3])
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
