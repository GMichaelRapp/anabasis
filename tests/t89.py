"""3.0 review copies for comments only: the author chooses what the reviewer can do; a comments-only copy has no
Suggest a change or editing marks; the reviewer's file holds only their comments; and a copy sent for comments takes
only comments back, even if the returned file is edited to carry suggested changes."""
import asyncio, json
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL, OUT
from playwright.async_api import async_playwright

PREFS = "localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '9.9.9', autoBackup: false, instNever: true }))"
SEL = """n => { const el = [...document.querySelectorAll('[data-b]')].filter(e => e.tagName === 'P' && e.textContent.length > 40)[n]; const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT); let t;
  while ((t = w.nextNode())) if (t.data.trim().length > 20) break; const r = document.createRange(); r.setStart(t, 0); r.setEnd(t, 12); getSelection().removeAllRanges(); getSelection().addRange(r); return r.toString(); }"""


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
        await pg.evaluate("""() => { const d = curDoc(); d.title = 'The March Inland'; editor.innerHTML = '<p>The Ten Thousand marched north through the mountains of the Carduchians, fighting at every pass.</p><p>Xenophon tells the story in the third person, as though another man had led the retreat.</p>'; onEdit(); syncEditor(); }""")

        # ---- sending: choose what the reviewer can do
        await pg.evaluate("openReviewSend()"); await pg.wait_for_timeout(150)
        r = await pg.evaluate("() => ({ modes: $$('#rvsDlg input[name=rvsMode]').map(i => [i.value, i.checked]), msg: $('#rvsMsg').value })")
        check('Send for review asks what the reviewer can do: comment and suggest, or comment only', r['modes'] == [['full', True], ['comments', False]] and 'suggest a change' in r['msg'], r)
        await pg.check('#rvsDlg input[value=comments]'); await pg.wait_for_timeout(100)
        msg = await pg.input_value('#rvsMsg')
        check('…choosing comment only changes the standard note to match', 'suggest' not in msg and 'comment on them' in msg, msg)
        async with pg.expect_download() as dl: await pg.click('#rvsGo')
        d = await dl.value; rpath = OUT + '/comments.html'; await d.save_as(rpath)
        r = await pg.evaluate("() => ({ sent: curDoc().rvSent, mode: PREFS.rvMode, dirty: dirtyFile })")
        check('…the file is named for comments, and the project records that this copy went out for comments only', d.suggested_filename.endswith(' - for comments.html') and len(r['sent']) == 1 and r['sent'][0]['mode'] == 'comments' and r['mode'] == 'comments' and r['dirty'], (d.suggested_filename, r))
        rid = r['sent'][0]['id']
        await pg.evaluate("openReviewSend()"); await pg.wait_for_timeout(100)
        check('…and it’s chosen again next time', await pg.evaluate("$('#rvsDlg input[value=comments]').checked"))
        await pg.fill('#rvsMsg', 'Dana, just your reactions please.'); await pg.check('#rvsDlg input[value=full]')
        check('…a note you wrote yourself isn’t replaced when you switch', await pg.input_value('#rvsMsg') == 'Dana, just your reactions please.')
        await pg.click('#rvsCancel')

        # ---- the reviewer's page
        rp = await ctx.new_page(); rp.on('pageerror', lambda e: errs.append('review page: ' + str(e)[:200]))
        answers = []
        async def on_dialog(dg): await dg.accept(answers.pop(0) if dg.type == 'prompt' and answers else '')
        rp.on('dialog', lambda dg: asyncio.ensure_future(on_dialog(dg)))
        await rp.goto('file://' + rpath); await rp.wait_for_timeout(500)
        r = await rp.evaluate("() => ({ change: !!document.getElementById('rvChange'), mark: !!document.getElementById('rvMark'), comment: !!document.getElementById('rvComment'), head: document.querySelector('header.rv').textContent })")
        check('a comments-only copy offers Comment, with no Suggest a change or editing marks', r['comment'] and not r['change'] and not r['mark'] and 'for comments' in r['head'], r)
        q = await rp.evaluate(SEL, 0)
        answers[:] = ['Which passes? Name one.', 'Sam Ortiz']; await rp.click('#rvComment'); await rp.wait_for_timeout(200)
        r = await rp.evaluate("() => document.getElementById('rvN').textContent")
        check('…comments work as before', r == '1 note', r)
        async with rp.expect_download() as dl2: await rp.click('#rvSave')
        d2 = await dl2.value; jpath = OUT + '/comments-review.json'; await d2.save_as(jpath); rev = json.load(open(jpath))
        check('…and the file it saves holds only the comments, marked comments only', rev['mode'] == 'comments' and [o['type'] for o in rev['ops']] == ['comment'] and rev['id'] == rid and 'Ten Thousand marched' not in json.dumps(rev).replace(q, ''), rev)
        await rp.close(); await pg.bring_to_front()

        # ---- someone edits the returned file to slip in changes: a copy sent for comments takes only comments
        bad = dict(rev); bad['mode'] = 'full'
        bad['ops'] = rev['ops'] + [dict(rev['ops'][0], id='ox1', type='change', **{'with': 'They strolled'}), dict(rev['ops'][0], id='ox2', type='mark', k='del', text='')]
        bpath = OUT + '/comments-review-edited.json'; json.dump(bad, open(bpath, 'w'))
        await pg.set_input_files('#rviFile', bpath); await pg.wait_for_timeout(1200)
        r = await pg.evaluate("() => ({ toast: $('#toast').innerText, cm: curDoc().comments.map(c => [c.author, c.text]), sg: editor.querySelectorAll('ins.sg,del.sg').length, edm: editor.querySelectorAll('[data-edm]').length, text: editor.textContent })")
        check('importing it: the comment lands in the margin', r['cm'] == [['Sam Ortiz', 'Which passes? Name one.']], r)
        check('…the changes and marks slipped into the file are left out, and the message says so', r['sg'] == 0 and r['edm'] == 0 and 'They strolled' not in r['text'] and 'comments only' in r['toast'] and '2 other notes were left out' in r['toast'], r)

        # ---- a copy for comments and changes still takes changes
        await pg.evaluate("openReviewSend()"); await pg.wait_for_timeout(100); await pg.check('#rvsDlg input[value=full]')
        async with pg.expect_download() as dl3: await pg.click('#rvsGo')
        d3 = await dl3.value; fpath = OUT + '/full.html'; await d3.save_as(fpath)
        full_id = await pg.evaluate("curDoc().rvSent.slice(-1)[0].id")
        rp = await ctx.new_page(); rp.on('pageerror', lambda e: errs.append('review page: ' + str(e)[:200])); rp.on('dialog', lambda dg: asyncio.ensure_future(on_dialog(dg)))
        await rp.goto('file://' + fpath); await rp.wait_for_timeout(500)
        check('a copy for comments and changes still has Suggest a change and editing marks', await rp.evaluate("!!document.getElementById('rvChange') && !!document.getElementById('rvMark')"))
        await rp.close()
        full = dict(bad, id=full_id, mode='full'); full['ops'] = [dict(o, id=o['id'] + 'f') for o in bad['ops'][:2]]
        fjson = OUT + '/full-review.json'; json.dump(full, open(fjson, 'w'))
        await pg.evaluate("() => { $$('.cmt', editor).forEach(e => e.replaceWith(...e.childNodes)); curDoc().comments = []; syncEditor(); }")
        await pg.set_input_files('#rviFile', fjson); await pg.wait_for_timeout(1200)
        r = await pg.evaluate("() => ({ toast: $('#toast').innerText, sg: editor.querySelectorAll('ins.sg,del.sg').length })")
        check('…and its review brings comments and suggested changes', r['sg'] >= 1 and '1 comment and 1 suggested change' in r['toast'], r)

        # ---- the record of sent copies is plain data, kept in the project, and a damaged one doesn't break importing
        r = await pg.evaluate("() => { const raw = JSON.parse(projectJSON()), d = raw.docs.find(x => x.title === 'The March Inland'); const kept = d.rvSent.length; d.rvSent = 'nonsense'; const n = normalize(raw); return { kept, odd: rvSentOf(n.docs.find(x => x.title === 'The March Inland')).length }; }")
        check('which copies went out is kept in the project file; a damaged record reads as none', r == {'kept': 2, 'odd': 0}, r)
        await b.close()
    check('no page errors', not errs, errs)
    print('ALL PASS' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    raise SystemExit(0 if asyncio.run(main()) else 1)
