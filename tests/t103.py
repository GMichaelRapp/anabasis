"""3.1 a readable copy of each chapter on GitHub: chapters/NN Title.md and the folder's README with links and word counts,
each backup sending only the chapters that changed and saying what changed in them, renamed chapters tidied away, and a
locked project keeping its words, titles and chapter names off GitHub (its folder named without its title)."""
import asyncio, json, sys, urllib.parse
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from ghmock import Repo
from playwright.async_api import async_playwright

PROJECT = {'app': 'Anabasis', 'format': 2, 'id': 'p_march0000042', 'title': 'The March Up Country', 'created': '2026-11-01T09:00:00Z', 'modified': '2026-11-30T09:00:00Z',
           'docs': [{'id': 'd_one', 'title': 'Book One: Cyrus', 'html': '<h2>Sardis</h2><p>Darius and Parysatis had two sons.</p><p>The elder was Artaxerxes.</p>'},
                    {'id': 'd_two', 'title': 'Book Two / The Truce', 'html': '<p>Then came the heralds at sunrise.</p>'}],
           'notes': [], 'sources': []}
PRE = "delete window.showSaveFilePicker; localStorage.setItem('commonplace.prefs', JSON.stringify({startHome:false,toured:true,seenVersion:'99.0.0',gh:{repo:'me/backups',branch:'main',folder:'anabasis',auto:false,paths:{},remember:false}}))"


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    repo = Repo()
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1280, 'height': 860})
        await ctx.add_init_script(PRE); await ctx.route('https://api.github.com/**', repo.route)
        pg = await ctx.new_page()
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
        await pg.goto(URL); await pg.wait_for_timeout(1300)
        await pg.evaluate("() => { ghTokenMem = 'github_pat_test'; window.ask = async () => true; }")
        await pg.evaluate("t => { dirtyFile = false; return loadProjectText(t, null, 'March.json'); }", json.dumps(PROJECT)); await pg.wait_for_timeout(500)
        backup = "async () => { await ghBackup(true).catch(e => { window.__err = e.message; }); return window.__err || ''; }"
        edit = "([d, h]) => { syncEditor(); const doc = P.docs.find(x => x.id === d); doc.html = h; doc.modified = nowISO(); if (curDocId === d) openDoc(d, true); markDirty(); }"
        DIR = 'anabasis/The-March-Up-Country-' + PROJECT['id'][-6:]

        err = await pg.evaluate(backup)
        f = repo.files()
        chs = sorted(k for k in f if '/chapters/' in k)
        check('each chapter gets a readable Markdown copy, numbered in order, named safely', len(chs) == 2 and chs[0].startswith(f'{DIR}/chapters/01 Book One') and chs[1].startswith(f'{DIR}/chapters/02 Book Two') and '/' not in chs[1].rsplit('/chapters/', 1)[1], (chs, err))
        one, two = chs
        md = repo.read(one).decode()
        check('…holding the chapter’s words, headings and all', '## Sardis' in md and 'Darius and Parysatis had two sons.' in md, md[:200])
        readme = repo.read(f'{DIR}/README.md').decode()
        link = 'chapters/' + urllib.parse.quote(one.rsplit('/', 1)[1])
        check('the folder’s README names the project and links each chapter with its word count', readme.startswith('# The March Up Country') and f']({link})' in readme and 'words)' in readme, readme)
        msg = repo.commits[repo.head]['message']
        check('the first backup says each chapter is new', 'Book One: Cyrus: new,' in msg and 'Book Two / The Truce: new,' in msg, msg)

        # ---- one chapter changes: only it goes, and the backup says by how much
        await pg.evaluate(edit, ['d_two', '<p>Then came the heralds at sunrise, asking for terms.</p>'])
        await pg.evaluate(backup)
        changed, msg = repo.changed[-1], repo.commits[repo.head]['message']
        check('an edit to one chapter sends that chapter’s copy, not the others', two in changed and one not in changed, changed)
        check('…and the backup says what changed in it, below the summary line', msg.split('\n')[0].startswith('Back up “The March Up Country”') and 'Book Two / The Truce: +3 words' in msg and 'Book One' not in msg, msg)
        h = await pg.evaluate("async () => { openGitHub(); $('#ghHistory').click(); await new Promise(r => setTimeout(r, 700)); const t = $$('#ghHist li')[0].textContent; $('#ghDlg').close(); return t; }")
        check('History shows the summary line only', '+3 words' not in h and 'words, 2 documents' in h, h)

        # ---- renamed: the old copy leaves
        await pg.evaluate("() => { P.docs.find(d => d.id === 'd_one').title = 'Book One: The Anabasis'; markDirty(); }")
        await pg.evaluate(backup)
        f = repo.files(); msg = repo.commits[repo.head]['message']
        check('a renamed chapter’s old copy leaves the folder and the new one arrives', one not in f and any(k.startswith(f'{DIR}/chapters/01 ') and 'The Anabasis' in k for k in f), sorted(k for k in f if '/chapters/' in k))
        check('…and the backup says so', 'Removed or renamed: ' + one.rsplit('/', 1)[1][3:-3] in msg, msg)
        check('nothing changed, nothing sent but the project', await pg.evaluate(backup) == '' and [p for p in repo.changed[-1] if '/chapters/' in p or p.endswith('README.md')] == [], repo.changed[-1])

        # ---- locked: the words and titles leave GitHub's current files
        await pg.evaluate("async () => { LOCK = await newLock('correct horse battery'); document.body.classList.add('locked'); markDirty(); }")
        await pg.evaluate(backup)
        f = repo.files(); msg = repo.commits[repo.head]['message']
        cur = ' '.join(repo.read(k).decode('utf-8', 'replace') for k in f if k.startswith(DIR))
        check('locking takes the chapter copies away, and the README says only that it’s locked', not any('/chapters/' in k for k in f) and repo.read(f'{DIR}/README.md').decode().startswith('This project is locked'), sorted(f))
        check('…no words, chapter titles or project title in the current files or the commit message', 'heralds' not in cur and 'Book Two' not in cur and 'March Up' not in cur and 'Book' not in msg and 'March' not in msg, msg)

        # ---- a project locked before its first backup: its folder isn't named for it
        await pg.evaluate("t => { dirtyFile = false; return loadProjectText(t, null, 'Secret.json'); }", json.dumps(dict(PROJECT, id='p_secret000777', title='Secret Plans')))
        await pg.wait_for_timeout(400)
        await pg.evaluate("async () => { LOCK = await newLock('correct horse battery'); document.body.classList.add('locked'); markDirty(); }")
        await pg.evaluate(backup)
        f = repo.files()
        check('a project locked from the start backs up to “Locked-project-…”, not its title', 'anabasis/Locked-project-000777/project.json' in f and not any('Secret' in k for k in f), sorted(k for k in f if 'Locked' in k))
        await pg.evaluate("() => openFromGitHub()"); await pg.wait_for_timeout(900)
        check('Open a project lists it as “Locked project”', any(t.startswith('Locked project') for t in await pg.evaluate("() => $$('#ghHist li').map(l => l.textContent)")))
        await ctx.close(); await b.close()
    bad = [e for e in errs if 'Failed to load resource' not in e]
    print('ERRS', bad)
    return ok and not bad

if __name__ == '__main__':
    sys.exit(0 if asyncio.run(main()) else 1)
