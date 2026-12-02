"""3.1 passing drafts through GitHub: each backup carries the merge record, another device or a co-author's copy merges in
word by word (Get latest, Back up now when GitHub is ahead, the notice's Merge it in), a paragraph both changed is outlined
and nothing is lost, a new session picks up the record from GitHub, someone backing up at the same moment, locked
projects (sealed records), and hostile records."""
import asyncio, json, sys
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from ghmock import Repo
from playwright.async_api import async_playwright

PW = 'correct horse battery'
PROJECT = {'app': 'Anabasis', 'format': 2, 'id': 'p_letters0001', 'title': 'Letters', 'created': '2026-11-01T09:00:00Z', 'modified': '2026-11-30T09:00:00Z',
           'docs': [{'id': 'd_one', 'title': 'One', 'html': '<p>Alpha paragraph stays.</p><p>Bravo paragraph stays.</p><p>Charlie paragraph stays.</p>'},
                    {'id': 'd_two', 'title': 'Two', 'html': '<p>Second chapter.</p>'}],
           'notes': [], 'sources': []}
PRE = "delete window.showSaveFilePicker; if (!localStorage.getItem('t102')) { localStorage.setItem('t102', '1'); localStorage.setItem('commonplace.prefs', JSON.stringify({startHome:false,toured:true,seenVersion:'99.0.0',gh:{repo:'me/backups',branch:'main',folder:'anabasis',auto:false,paths:{},remember:false}})); }"


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    repo = Repo()
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctxs = []

        async def device(ctx=None):
            ctx = ctx or await b.new_context(viewport={'width': 1280, 'height': 860})
            if ctx not in ctxs:
                ctxs.append(ctx); await ctx.add_init_script(PRE); await ctx.route('https://api.github.com/**', repo.route)
            pg = await ctx.new_page()
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
            await pg.goto(URL); await pg.wait_for_timeout(1300)
            await pg.evaluate("() => { ghTokenMem = 'github_pat_test'; window.__told = []; window.tell = async (t, m) => { window.__told.push([t, m]); return true; }; }")
            return ctx, pg

        async def para(pg, doc, i, text):  # edit one paragraph of a document, as typing would leave it
            await pg.evaluate("([d, i, t]) => { syncEditor(); const doc = P.docs.find(x => x.id === d); const h = document.createElement('div'); h.innerHTML = doc.html; h.children[i].textContent = t; doc.html = h.innerHTML; doc.modified = nowISO(); if (curDocId === d) openDoc(d, true); markDirty(); }", [doc, i, text])

        async def text(pg, doc):
            return await pg.evaluate("d => { syncEditor(); const h = document.createElement('div'); h.innerHTML = P.docs.find(x => x.id === d).html; return [...h.children].map(c => c.textContent); }", doc)

        async def backup(pg):
            await pg.evaluate("() => ghBackup(true).catch(e => { window.__err = e.message; })"); await pg.wait_for_timeout(200)

        DIR = 'anabasis/Letters-' + PROJECT['id'][-6:]
        PJ = DIR + '/project.json'

        # ---- A starts the project and backs up: the merge record goes with it
        actx, A = await device()
        await A.evaluate("t => { dirtyFile = false; return loadProjectText(t, null, 'Letters.json'); }", json.dumps(PROJECT)); await A.wait_for_timeout(500)
        await backup(A)
        f = repo.files()
        check('a backup carries a merge record for each document', f'{DIR}/merge/d_one.yjs' in f and f'{DIR}/merge/d_two.yjs' in f and PJ in f, sorted(f))
        n = repo.count('POST', r'/git/blobs$')
        await para(A, 'd_two', 0, 'Second chapter, revised.')
        await backup(A)
        check('…and only the records that changed are sent again', [p for p in repo.changed[-1] if '/merge/' in p] == [f'{DIR}/merge/d_two.yjs'], repo.changed[-1])

        # ---- B, a co-author's browser, opens it from GitHub and works on a paragraph
        bctx, B = await device()
        await B.evaluate("p => ghOpenPath(p, null, null)", PJ); await B.wait_for_timeout(1200)
        check('B opens the project, and its merge record, from GitHub', await B.evaluate("() => P.title === 'Letters' && CRD_PID === P.id && CRD.size === 2"))
        await para(B, 'd_one', 0, 'Alpha paragraph, rewritten by B.')
        await B.evaluate("() => { P.notes.push(Object.assign(newNote ? newNote() : {}, { id: 'n_b', title: 'From B', body: 'note', tags: [], created: nowISO(), modified: nowISO() })); }")
        await backup(B)

        # ---- A worked on a different paragraph meanwhile: Back up now brings B's work in first
        await para(A, 'd_one', 2, 'Charlie paragraph, rewritten by A.')
        await backup(A)
        t = await text(A, 'd_one')
        check('A’s Back up now, with GitHub ahead, merges B’s changes in first', t == ['Alpha paragraph, rewritten by B.', 'Bravo paragraph stays.', 'Charlie paragraph, rewritten by A.'], t)
        check('…B’s note comes too', await A.evaluate("() => P.notes.some(n => n.id === 'n_b')"))
        told = await A.evaluate("() => window.__told")
        check('…then both are backed up together, and A is told what happened', 'merged with the newer backup' in repo.commits[repo.head]['message'] and told and told[-1][0] == 'Merged, then backed up', (repo.commits[repo.head]['message'], told))

        # ---- B: Get latest
        await B.evaluate("() => openGitHub()"); await B.click('#ghPull'); await B.wait_for_timeout(1500)
        t = await text(B, 'd_one')
        check('B’s Get latest brings A’s merged copy in', t == ['Alpha paragraph, rewritten by B.', 'Bravo paragraph stays.', 'Charlie paragraph, rewritten by A.'], t)
        check('…and says the copy is current afterward', 'already has the newest' in await B.evaluate("async () => { await ghGetLatest(); return $('#ghStatus').textContent; }"))
        await B.evaluate("() => $('#ghDlg').close()")

        # ---- both change the same paragraph: outlined, nothing lost
        await para(B, 'd_one', 1, 'Bravo paragraph as B wants it.')
        await backup(B)
        await para(A, 'd_one', 1, 'Bravo paragraph as A wants it.')
        await backup(A)
        r = await A.evaluate("() => { syncEditor(); const d = P.docs.find(x => x.id === 'd_one'); return { html: d.html, drafts: (d.snapshots || []).filter(s => /merging/i.test(s.label || s.name || '')).length }; }")
        check('a paragraph both changed keeps both versions, outlined to read over', 'as B wants it' in r['html'] and 'as A wants it' in r['html'], r['html'][:400])
        check('…and a safety copy of the document is in its drafts', r['drafts'] >= 1, r)

        # ---- a new session: the record is picked up from GitHub, so merging still works
        # a new session, as a reload leaves it: no merge record in memory. (Done in place: a real reload of a page opened from
        # a file can lose that page's recent storage writes under Playwright, which no browser a person uses does.)
        await A.evaluate("() => { CRD = new Map(); CRD_PID = null; ghCrPid = null; ghCrSent.clear(); window.__told = []; }")
        await A.wait_for_timeout(300)
        check('a reloaded browser has no merge record of its own', await A.evaluate("() => P.id === 'p_letters0001' && (CRD_PID !== P.id || CRD.size === 0)"))
        await para(B, 'd_two', 0, 'Second chapter, revised again by B.')
        await backup(B)
        await para(A, 'd_one', 0, 'Alpha paragraph, last word from A.')
        await backup(A)
        r = await A.evaluate("() => ({ two: P.docs.find(d => d.id === 'd_two').html, told: window.__told.map(t => t[1]).join(' ') })")
        check('after a reload, A’s next backup still merges B’s work word by word (the record came from GitHub)', 'revised again by B' in r['two'] and 'couldn’t merge' not in r['told'], r)

        # ---- a browser with no record of what it last saw (settings cleared) still merges rather than burying a newer backup
        await para(B, 'd_two', 0, 'Second chapter, B before the record went.')
        await backup(B)
        await A.evaluate("() => { delete ghSeen()[P.id]; ghCfg().last = null; savePrefs(); }")
        await para(A, 'd_one', 1, 'Bravo, A without a record.')
        await backup(A)
        check('with no record of the last backup seen, Back up now merges first anyway', 'before the record went' in (await text(A, 'd_two'))[0] and 'before the record went' in repo.read(PJ).decode())

        # ---- the notice, for automatic backups: Merge it in
        await para(B, 'd_two', 0, 'Second chapter, B once more.')
        await backup(B)
        await A.evaluate("() => { ghCfg().auto = true; ghLastAuto = 0; ghAfterSave(false); }"); await A.wait_for_timeout(1200)
        r = await A.evaluate("() => ({ bar: !$('#ghBar').classList.contains('hidden'), merge: !$('#ghBar [data-gb=merge]').classList.contains('hidden'), msg: $('#ghBarMsg').textContent, two: P.docs.find(d => d.id === 'd_two').html })")
        check('an automatic backup doesn’t change the text under you: a notice offers Merge it in', r['bar'] and r['merge'] and 'Dana Whitfield' in r['msg'] and 'B once more' not in r['two'], r)
        await A.click('#ghBar [data-gb=merge]'); await A.wait_for_timeout(1500)
        check('…which brings it in', 'B once more' in (await text(A, 'd_two'))[0])
        await A.evaluate("() => { ghCfg().auto = false; }")

        # ---- someone backs up in the moment between: tried again from the top
        repo.before_patch = lambda: repo.write({'anabasis/README.md': b'# edited elsewhere\n'}, 'Edit the note on github.com')
        await para(A, 'd_two', 0, 'Second chapter, A after the race.')
        await backup(A)
        f = repo.files()
        check('a backup that lost a race to another is tried again on top of it, and both survive', repo.read('anabasis/README.md') == b'# edited elsewhere\n' and 'after the race' in repo.read(PJ).decode() and not await A.evaluate("() => window.__err"), await A.evaluate("() => window.__err"))

        # ---- History says who
        await A.evaluate("() => openGitHub()"); await A.click('#ghHistory'); await A.wait_for_timeout(700)
        check('History shows who made each backup', 'Dana Whitfield' in await A.inner_text('#ghHist'))
        await A.evaluate("() => $('#ghDlg').close()")

        # ---- hostile records
        before = await text(A, 'd_one')
        await para(B, 'd_one', 0, 'B again.')
        await backup(B)
        good = repo.read(f'{DIR}/merge/d_one.yjs')
        repo.write({f'{DIR}/merge/d_one.yjs': b'\x00\xff garbage that is not a merge record' * 3, PJ: repo.read(PJ) + b'\n'})  # a newer backup, with a damaged record
        r = await A.evaluate("async () => { try { await ghGetLatest(); return 'merged'; } catch (e) { return e.message; } }")
        check('a damaged merge record stops the merge with a message, and the text is untouched', 'damaged' in r and await text(A, 'd_one') == before, r)
        repo.write({f'{DIR}/merge/d_one.yjs': good, f'{DIR}/merge/..%2F..%2Fevil.yjs': b'x', f'{DIR}/merge/d_unknown.yjs': good})
        r = await A.evaluate("async () => { const m = await ghReadRecords(ghDirOf(ghPath()), 'main', null, P.docs.map(d => d.id)); return [...m.keys()].sort(); }")
        check('records for documents the project doesn’t have, or with odd names, are ignored', r == ['d_one', 'd_two'], r)

        # ---- a locked project: sealed records, and merging still works
        await A.evaluate("async pw => { LOCK = await newLock(pw); document.body.classList.add('locked'); markDirty(); window.ask = async () => true; }", PW)
        await A.evaluate("async () => { await ghGetLatest().catch(() => {}); }")
        await backup(A)
        f = repo.files()
        recs = sorted(k for k in f if k.startswith(DIR + '/merge/d_'))
        check('a locked project’s merge records are sealed, and the plain ones leave', recs == [f'{DIR}/merge/d_one.bin', f'{DIR}/merge/d_two.bin'] and all(b'Alpha' not in repo.read(k) for k in recs), recs)
        await B.evaluate("() => { dirtyFile = false; }")
        t_ = asyncio.ensure_future(B.evaluate("p => ghOpenPath(p, null, null)", PJ))
        await B.wait_for_selector('#pwDlg[open]', timeout=8000); await B.fill('#pw1', PW); await B.click('#pwOk'); await t_; await B.wait_for_timeout(1500)
        await para(B, 'd_two', 0, 'Locked, B writes.')
        await backup(B)
        await para(A, 'd_one', 2, 'Locked, A writes.')
        await backup(A)
        r1, r2 = await text(A, 'd_one'), await text(A, 'd_two')
        check('locked copies merge through GitHub too', r1[2] == 'Locked, A writes.' and r2[0] == 'Locked, B writes.', (r1, r2))
        for c in ctxs: await c.close()
        await b.close()
    bad = [e for e in errs if 'Failed to load resource' not in e and 'merge record' not in e]
    print('ERRS', bad)
    return ok and not bad

if __name__ == '__main__':
    sys.exit(0 if asyncio.run(main()) else 1)
