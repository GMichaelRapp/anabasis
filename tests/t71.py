"""3.0 alpha, ease of use (part 1): quick print of anything to paper or PDF (the selection, margin notes, an earlier
draft, notes as a list or index cards, sources, the plan, the log, known and unknown, the scratch pad), and guided
walkthroughs of everyday tasks on the real buttons."""
import asyncio, json, re, sys
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from playwright.async_api import async_playwright


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1440, 'height': 900})
        await ctx.add_init_script("localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '99.0.0', alphaSeen: '3.0.0-alpha.1' }))")
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:300])); pg.on('console', lambda m: errs.append('console: ' + m.text[:200]) if m.type == 'error' else None)
        await pg.goto(URL); await pg.wait_for_timeout(1500)
        # printing is captured, not sent to a printer: what would print, and under what name
        await pg.evaluate("""() => { window.__prints = []; window.print = () => { window.__prints.push({ title: document.title, html: $('#printRoot').innerHTML, page: $('#pageRule').textContent }); window.dispatchEvent(new Event('afterprint')); }; }""")
        async def qp(kind, setup=''):
            await pg.evaluate("openQuickPrint()"); await pg.wait_for_timeout(120)
            await pg.check(f'#qpKinds input[value={kind}]'); await pg.wait_for_timeout(60)
            if setup: await pg.evaluate(setup)
            await pg.click('#qpGo'); await pg.wait_for_timeout(250)
            return await pg.evaluate("window.__prints.pop() || null")

        await pg.evaluate("openQuickPrint()"); await pg.wait_for_timeout(150)
        r = await pg.evaluate("({ kinds: $$('#qpKinds input').map(i => i.value), off: $$('#qpKinds input:disabled').map(i => i.value), open: $('#qpDlg').open })")
        check('Quick print offers eleven things to print', r['open'] and len(r['kinds']) == 11, r)
        check('…and greys out what this project doesn’t have yet', 'sel' in r['off'] and 'draft' in r['off'] and 'known' in r['off'], r['off'])
        await pg.evaluate("$('#qpDlg').close()")
        check('Ctrl+Alt+P opens it; plain Ctrl+P is still the document', await pg.evaluate("(() => { document.dispatchEvent(new KeyboardEvent('keydown', { key: 'p', code: 'KeyP', ctrlKey: true, altKey: true, bubbles: true })); return $('#qpDlg').open; })()"))
        await pg.evaluate("$('#qpDlg').close()")
        check('it’s in the Export menu', await pg.evaluate("!!$('#exportMenu [data-x=qprint]')"))

        # the selection
        await pg.evaluate("(() => { const p = editor.querySelectorAll('p')[1]; const r = document.createRange(); r.selectNodeContents(p); getSelection().removeAllRanges(); getSelection().addRange(r); window.__selText = p.textContent; })()")
        pr = await qp('sel')
        sel = await pg.evaluate("window.__selText")
        other = await pg.evaluate("editor.querySelectorAll('p')[3].textContent.slice(0, 40)")
        body = re.sub(r'<[^>]+>', '', re.sub(r'<h1.*?</h1>|<p class="qp-sub">.*?</p>', '', pr['html'] if pr else ''))
        check('the selection prints on its own, under the document’s name', pr and sel[:40] in body and other not in body and pr['title'].endswith('(selection)'), pr and pr['title'])
        # margin notes
        await pg.evaluate("""(() => { const d = curDoc(), p = editor.querySelectorAll('p')[2]; const r = document.createRange(); r.selectNodeContents(p); getSelection().removeAllRanges(); getSelection().addRange(r); saveSelectionNow(); addComment(); })()""")
        await pg.wait_for_timeout(200)
        await pg.evaluate("(() => { const c = curDoc().comments[curDoc().comments.length - 1]; c.text = 'Check this against the field notes.'; c.author = 'Dana Whitfield'; syncEditor(); })()")
        pr = await qp('margin')
        check('margin notes print with the passage each is on', pr and 'Check this against the field notes.' in pr['html'] and '<blockquote>' in pr['html'] and 'Dana Whitfield' in pr['html'], pr and pr['html'][:300])
        # an earlier draft
        await pg.evaluate("(() => { snapshot(curDoc(), 'Draft for Lee', 'draft'); editor.querySelector('p').textContent = 'Changed since the draft.'; syncEditor(); })()")
        pr = await qp('draft')
        check('an earlier draft prints as it was, not as it is', pr and 'Draft for Lee' in pr['title'] and 'Changed since the draft.' not in pr['html'], pr and pr['title'])
        # notes, filtered by tag; and as cards
        tag = await pg.evaluate("allTags()[0]")
        pr = await qp('notes', f"$('#qpFilter').value = 't:{tag}'")
        n_tag = await pg.evaluate(f"P.notes.filter(n => n.tags.includes({json.dumps(tag)})).length")
        check('notes print by tag, with their sources and tags', pr and pr['html'].count('class="qp-note"') == n_tag and f'#{tag}' in pr['html'], (n_tag, pr and pr['html'][:200]))
        pr = await qp('cards')
        check('…or as index cards, six to a page', pr and pr['html'].count('class="qp-card"') == await pg.evaluate("P.notes.length") and 'qp-cardsheet' in pr['html'] and '0.5in' in pr['page'], pr and pr['page'])
        # sources as a reading list and as an annotated bibliography
        await pg.evaluate("(() => { P.sources[0].annotation = 'The classic account of July 1914.'; P.sources[0].read = 'toread'; })()")
        pr = await qp('sources')
        check('sources print in the document’s style, with annotations', pr and 'The classic account of July 1914.' in pr['html'] and pr['html'].count('class="qp-src"') == await pg.evaluate("P.sources.length"))
        pr = await qp('sources', "$('#qpSrc').value = 'toread'")
        check('…or as a reading list', pr and '>Reading list<' in pr['html'] and pr['html'].count('class="qp-src"') == 1, pr and pr['html'][:200])
        # the plan, the log, known and unknown, the scratch pad
        await pg.evaluate("(() => { plNewItem('', null, { type: 'section', title: 'The march north', synopsis: 'From Cunaxa to the mountains.' }); jLog('did', 'Read the Dakyns translation.'); kAdd('unknown', 'Where they crossed the Kentrites'); P.scratch = 'Ask about **maps**.'; })()")
        pr = await qp('plan'); check('the plan prints with synopses', pr and 'The march north' in pr['html'] and 'From Cunaxa to the mountains.' in pr['html'])
        pr = await qp('journal'); check('the research log prints, newest first', pr and 'Read the Dakyns translation.' in pr['html'])
        pr = await qp('known'); check('known and unknown prints by state', pr and 'I don’t know yet' in pr['html'] and 'Kentrites' in pr['html'])
        pr = await qp('scratch'); check('the scratch pad prints, Markdown and all', pr and '<strong>maps</strong>' in pr['html'])
        check('after printing, nothing is left behind', await pg.evaluate("$('#printRoot').innerHTML === '' && document.title.length > 0"))
        bad = await pg.evaluate("(() => { const n = newNote(); n.title = '<img src=x onerror=alert(1)>'; n.body = '<script>alert(1)</script>Plain.'; P.notes.push(n); return true; })()")
        pr = await qp('notes', "$('#qpFilter').value = ''")
        check('what you print is cleaned: no markup runs', pr and '<img src=x' not in pr['html'] and '<script' not in pr['html'], pr and pr['html'][-300:])

        # walkthroughs
        await pg.evaluate("fillHelpTips(); $('#helpDlg').showModal()"); await pg.wait_for_timeout(150)
        r = await pg.evaluate("$$('#helpDlg [data-wt]').map(b => b.textContent)")
        check('Help lists six walkthroughs', r == ['Start a project', 'Cite a source', 'Check your claims', 'Work with a co-author', 'Finish a manuscript', 'Keep your work safe'], r)
        await pg.click('#helpDlg [data-wt=coauthor]'); await pg.wait_for_timeout(300)
        steps = []
        for _ in range(8):
            if await pg.evaluate("$('#tour').classList.contains('hidden')"): break
            steps.append([await pg.inner_text('#tourTitle'), await pg.inner_text('#tourStep'), await pg.inner_text('#tourNext')]); await pg.click('#tourNext'); await pg.wait_for_timeout(200)
        check('a walkthrough steps through its task on the real buttons, then ends', len(steps) == 4 and steps[0][0] == 'Send them the chapter' and steps[0][1] == '1 of 4' and steps[-1][2] == 'Done' and not await pg.evaluate("$('#helpDlg').open"), steps)
        check('…and Import a review is one of the steps', any(s[0] == 'Bring their comments back' for s in steps))
        await pg.evaluate("startTour()"); await pg.wait_for_timeout(200)
        r = await pg.evaluate("({ t: $('#tourTitle').textContent, n: $('#tourStep').textContent })")
        check('the two-minute tour is unchanged', r['t'] == 'Welcome to Anabasis' and r['n'].endswith(' of 10'), r)
        await pg.evaluate("endTour()")
        check('every walkthrough is in the command search', await pg.evaluate("COMMANDS.filter(c => /^Walkthrough: /.test(c[0])).length") == 6)
        await b.close()
    check('no page errors', not errs, errs[:3])
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
