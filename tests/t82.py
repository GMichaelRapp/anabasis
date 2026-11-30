"""3.0 backups: an automatic copy at the first change of a session and every half hour after, kept apart from the
project (making one never marks it unsaved), the newest 12 plus the first of each day for a week, sealed when the
project is locked, restored with a backup of the present taken first, downloaded, turned off; a backup before opening
another project; and the backup folder (each Save writes a dated copy there, the newest 10 kept)."""
import asyncio, json
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from playwright.async_api import async_playwright

FOLDER = """() => { // a stand-in for a folder the person picked: an in-memory directory with the File System Access shape
  const files = new Map(); window.__bkFiles = files;
  const fh = name => ({ kind: 'file', name, createWritable: async () => { let buf = ''; return { write: async d => { buf = typeof d === 'string' ? d : await d.text(); }, close: async () => { files.set(name, buf); } }; } });
  const dir = { kind: 'directory', name: 'Backups on USB', queryPermission: async () => 'granted', requestPermission: async () => 'granted',
    getFileHandle: async (n, o) => { if (!files.has(n) && !(o && o.create)) throw new Error('missing'); return fh(n); },
    removeEntry: async n => { files.delete(n); }, entries: async function* () { for (const n of [...files.keys()]) yield [n, { kind: 'file' }]; } };
  window.showDirectoryPicker = async () => dir; return true; }"""


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1440, 'height': 900}, accept_downloads=True)
        await ctx.add_init_script("localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '9.9.9' }))")
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        await pg.goto(URL); await pg.wait_for_timeout(1500)
        L = lambda: pg.evaluate("async () => (await bkList()).map(x => [x.reason, x.date])")

        check('no backups before you change anything', await L() == [])
        await pg.evaluate("() => { editor.focus(); document.execCommand('insertText', false, ' First change.'); onEdit(); }"); await pg.wait_for_timeout(1800)
        r = await L()
        check('the first change of a session makes a backup', len(r) == 1 and r[0][0] == 'auto', r)
        await pg.evaluate("() => { document.execCommand('insertText', false, ' More.'); onEdit(); }"); await pg.wait_for_timeout(1500)
        check('…and not another until half an hour has passed', len(await L()) == 1)
        await pg.evaluate("() => { bkLast = Date.now() - 31 * 60000; document.execCommand('insertText', false, ' Later.'); onEdit(); }"); await pg.wait_for_timeout(1500)
        check('after half an hour of work, another', len(await L()) == 2)
        r = await pg.evaluate("() => ({ dirty: dirtyFile, cps: (P.checkpoints || []).length })")
        check('backups are kept apart from the project: no checkpoint added', r['cps'] == 0, r)
        await pg.evaluate("() => { lastFileSave = new Date(); dirtyFile = false; updateSaveState(); return bkTake(); }")
        check('…and making one doesn’t mark the project unsaved', await pg.evaluate("() => dirtyFile === false"))

        # what's kept
        r = await pg.evaluate("""async () => { const now = Date.now(), list = [];
          for (let i = 0; i < 30; i++) { const id = 'old' + i; await idb.set(BKD(id), '{}'); list.push({ id, date: new Date(now - (i + 1) * 8 * 3600e3).toISOString(), words: 1, docs: 1, reason: 'auto' }); }
          await idb.set(BKL(), JSON.stringify(list)); await bkTake();
          const kept = await bkList(), days = new Set(kept.slice(BK_KEEP).map(x => x.date.slice(0, 10)));
          return { n: kept.length, newest: kept.slice(0, 12).length, extra: kept.length - 12, extraDays: days.size, gone: await idb.get(BKD('old29')), stay: await idb.get(BKD('old0')) }; }""")
        check('the newest 12 are kept, and the first of each day for a week', r['newest'] == 12 and r['extra'] > 0 and r['extra'] == r['extraDays'] and r['n'] <= 12 + 7, r)
        check('…the rest are deleted', r['gone'] == '' and r['stay'] == '{}', r)

        # the dialog, restore and download
        await pg.evaluate("() => { $('#editor').innerHTML = '<p>Changed after the backup.</p>'; onEdit(); openCheckpoints(); }"); await pg.wait_for_timeout(500)
        r = await pg.evaluate("() => ({ rows: $$('#bkList li[data-bk]').length, on: $('#bkOn').checked })")
        check('Checkpoints lists the automatic backups', r['rows'] >= 12 and r['on'], r)
        first = await pg.evaluate("async () => (await bkList())[0].id")
        await pg.evaluate("id => { const t = idb.get(BKD(id)); return t; }", first)
        await pg.evaluate("async () => { const l = await bkList(); let real = null; for (const x of l) { if (x.id.startsWith('old')) continue; const t = await bkText(x.id); if (t && t.includes('First change.') && !t.includes('Changed after the backup')) { real = x; break; } } /* the one from before the change, not one an automatic backup took since */ const li = $(`#bkList li[data-bk=\"${real.id}\"]`); li.querySelector('[data-a=restore]').click(); }")
        await pg.wait_for_timeout(400)
        check('Restore asks first, saying a backup of now is taken', await pg.evaluate("() => $('#askDlg').open && /backup of how it is now/.test($('#askMsg').textContent)"))
        await pg.click('#askOk')
        try: await pg.wait_for_function("() => $('#editor').textContent.includes('First change.')", timeout=30000)  # a restore takes longer on a busy machine
        except Exception: pass
        await pg.wait_for_timeout(800)
        r = await pg.evaluate("async () => ({ txt: $('#editor').textContent, top: (await bkList())[0].reason })")
        check('…restores the project', 'First change.' in r['txt'] and 'Changed after the backup' not in r['txt'], r['txt'][:200])
        check('…and the copy of how it was is at the top of the list', r['top'] == 'before', r)

        # locked projects: backups are sealed
        r = await pg.evaluate("""async () => { LOCK = await newLock('correct horse battery');
          const x = await bkTake(); const raw = await idb.get(BKD(x.id)), back = await bkText(x.id);
          const k = LOCK; LOCK = null; const without = await bkText(x.id); LOCK = k;
          return { sealed: raw.includes('"encrypted"') && !raw.includes('First change'), opens: !!back && back.includes('First change'), without }; }""")
        check('a locked project’s backups are sealed, and open only with its key', r['sealed'] and r['opens'] and r['without'] is None, r)
        await pg.evaluate("() => { LOCK = null; }")

        # turning it off
        await pg.evaluate("() => { openCheckpoints(); }"); await pg.wait_for_timeout(200)
        await pg.click('#bkOn'); n = len(await L())
        await pg.evaluate("() => { bkLast = 0; document.execCommand('insertText', false, ' x'); onEdit(); }"); await pg.wait_for_timeout(1500)
        check('turned off, no more are made', len(await L()) == n and await pg.evaluate("PREFS.autoBackup === false"))
        await pg.click('#bkOn'); await pg.evaluate("() => $('#cpDlg').close()")

        # backup folder
        await pg.evaluate(FOLDER)
        await pg.evaluate("() => openCheckpoints()"); await pg.wait_for_timeout(200)
        await pg.click('#bkDir'); await pg.wait_for_timeout(300)
        check('Choose a backup folder remembers it', 'Backups on USB' in await pg.inner_text('#bkDirName'))
        await pg.evaluate("() => $('#cpDlg').close()")
        await pg.evaluate("() => { window.showSaveFilePicker = undefined; }")
        for i in range(12):
            await pg.evaluate("async () => { await saveProject(); }"); await pg.wait_for_timeout(1100)
        r = await pg.evaluate("() => [...window.__bkFiles.keys()].sort()")
        check('each Save also writes a dated copy to the folder', len(r) == 10 and all(n.endswith('.anabasis') and ' backup ' in n for n in r), r)
        check('…keeping the newest 10', len(r) == 10, len(r))
        await pg.evaluate("() => { openCheckpoints(); }"); await pg.wait_for_timeout(200); await pg.click('#bkDirOff'); await pg.wait_for_timeout(200)
        await pg.evaluate("async () => { $('#cpDlg').close(); await saveProject(); }"); await pg.wait_for_timeout(1000)
        check('Stop leaves the copies but writes no more', await pg.evaluate("() => window.__bkFiles.size") == 10)
        await b.close()
    check('no page errors', not errs, errs[:3])
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
