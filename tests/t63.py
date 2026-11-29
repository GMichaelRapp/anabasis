"""3.0 alpha: the desktop bridge. The desktop build (build.py --desktop) is opened with a stand-in for the Rust side
(window.__TAURI__), so the page's half of open, save, autosave, recent files, exports and files opened from the
Finder or Explorer is checked on every change. The Rust half has its own tests (cargo test in desktop/)."""
import asyncio, base64, json, pathlib, subprocess
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import ROOT
from playwright.async_api import async_playwright

DESKTOP = (ROOT / 'desktop' / 'dist' / 'index.html').as_uri()

def proj(title):
    return base64.b64encode(json.dumps({'app': 'Anabasis', 'format': 2, 'id': 'p-' + title.replace(' ', '-').lower(), 'title': title,
                                        'docs': [{'id': 'd1', 'title': 'One', 'html': '<p>' + title + ' text.</p>'}]}).encode()).decode()

# The stand-in: dialogs answer from a queue, files live in memory by token, and every call is recorded.
MOCK = """
(() => {
  const S = window.__mock = { files: {}, names: {}, picks: [], calls: [], opened: [], listeners: [] };
  const invoke = async (cmd, args = {}) => {
    S.calls.push([cmd, JSON.parse(JSON.stringify(args))]);
    const known = t => Object.prototype.hasOwnProperty.call(S.names, t);
    switch (cmd) {
      case 'pick_open': case 'pick_save': { const p = S.picks.shift() || null; if (p) { S.names[p.token] = p.name; if (p.data) S.files[p.token] = p.data; } return p && { token: p.token, name: p.name }; }
      case 'read_file': if (!known(args.token)) throw 'unknown token'; return S.files[args.token] || '';
      case 'write_file': if (!known(args.token)) throw 'unknown token'; S.files[args.token] = args.data; return null;
      case 'known': return known(args.token);
      case 'take_opened': { const o = S.opened.splice(0); o.forEach(p => { S.names[p.token] = p.name; S.files[p.token] = p.data; }); return o.map(p => ({ token: p.token, name: p.name })); }
    }
    throw 'no such command: ' + cmd;
  };
  window.__TAURI__ = { core: { invoke }, event: { listen: async (n, fn) => { S.listeners.push([n, fn]); return () => {}; } } };
  try { localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '99.0.0' })); } catch (e) {}
})();
"""


async def main():
    subprocess.run([_sys.executable, str(ROOT / 'build.py'), '--desktop'], check=True, stdout=subprocess.DEVNULL)  # always test the current code
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1440, 'height': 900})
        await ctx.add_init_script(MOCK)
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        await pg.goto(DESKTOP); await pg.wait_for_timeout(1500)

        csp = await pg.evaluate("document.querySelector('meta[http-equiv=Content-Security-Policy]').content")
        check('the desktop page lets the app talk to its own Rust side, and nowhere new', 'connect-src ipc: http://ipc.localhost data: blob:' in csp and "'unsafe-inline'" not in csp.split('script-src')[1].split(';')[0])
        check('the bridge is in place', await pg.evaluate("!!window.ANB_DESKTOP && typeof showSaveFilePicker === 'function' && typeof showOpenFilePicker === 'function'"))

        # ---- save: the system's Save dialog once, then straight to the same file
        await pg.evaluate("__mock.picks.push({ token: 'tok-save', name: 'Field Notes.json' })")
        await pg.evaluate("P.title = 'Field Notes'; saveProject(false)"); await pg.wait_for_timeout(600)
        saved = await pg.evaluate("__mock.files['tok-save']")
        data = json.loads(base64.b64decode(saved)) if saved else {}
        check('Save shows the Save dialog and writes the project to the chosen file', data.get('app') == 'Anabasis' and data.get('title') == 'Field Notes', list(data)[:5])
        check('the dialog is offered the project file type', await pg.evaluate("__mock.calls.find(c => c[0] === 'pick_save')[1].filters.some(f => f.extensions.includes('json'))"))
        await pg.evaluate("P.title = 'Field Notes, revised'; markDirty(); saveProject(false)"); await pg.wait_for_timeout(600)
        data = json.loads(base64.b64decode(await pg.evaluate("__mock.files['tok-save']")))
        check('saving again goes to the same file without asking', data.get('title') == 'Field Notes, revised' and await pg.evaluate("__mock.calls.filter(c => c[0] === 'pick_save').length") == 1)
        check('the app reads the file back to confirm the save', await pg.evaluate("__mock.calls.some(c => c[0] === 'read_file' && c[1].token === 'tok-save')"))

        # ---- recent files keep a working handle after being stored
        r = await pg.evaluate("recentList().then(l => { const h = l[0] && l[0].handle; return { name: l[0] && l[0].name, token: h && h.anbToken, works: !!(h && h.getFile && h.createWritable) }; })")
        check('the recent list keeps the file, and its handle works again after storage', r['token'] == 'tok-save' and r['works'], r)

        # ---- open: the system's Open dialog
        await pg.evaluate(f"__mock.picks.push({{ token: 'tok-open', name: 'Second Book.json', data: '{proj('Second Book')}' }})")
        await pg.evaluate("dirtyFile = false; openProject()"); await pg.wait_for_timeout(1000)
        check('Open shows the Open dialog and opens the chosen project', await pg.evaluate("P.title") == 'Second Book')

        # ---- exports ask where to save
        await pg.evaluate("__mock.picks.push({ token: 'tok-export', name: 'notes.md' })")
        await pg.evaluate("download('notes.md', '# Notes', 'text/markdown')"); await pg.wait_for_timeout(500)
        call = await pg.evaluate("__mock.calls.filter(c => c[0] === 'pick_save').pop()[1]")
        check('an export asks where to save, suggesting its own name and type', call['suggested'] == 'notes.md' and call['filters'][0]['extensions'] == ['md'], call)
        check('the export is written as given', base64.b64decode(await pg.evaluate("__mock.files['tok-export']")).decode() == '# Notes')
        await pg.evaluate("download('cancelled.md', 'x', 'text/markdown')"); await pg.wait_for_timeout(400)  # no pick queued: the writer cancels
        check('cancelling the Save dialog writes nothing', await pg.evaluate("Object.keys(__mock.files).length") == 3)

        # ---- a project opened from the Finder or Explorer while the app is running
        await pg.evaluate(f"__mock.opened.push({{ token: 'tok-finder', name: 'From the Finder.anabasis', data: '{proj('From the Finder')}' }}); dirtyFile = false; __mock.listeners.filter(l => l[0] === 'anb-opened').forEach(l => l[1]())")
        await pg.wait_for_timeout(1000)
        check('a project double-clicked in the Finder opens in the running app', await pg.evaluate("P.title") == 'From the Finder')

        # ---- the plain browser build is untouched
        pg2 = await (await b.new_context()).new_page()
        await pg2.goto((ROOT / 'dist' / 'anabasis.html').as_uri()); await pg2.wait_for_timeout(1200)
        check('the browser build has no desktop bridge', await pg2.evaluate("!window.ANB_DESKTOP"))
        await b.close()
    check('no page errors', not errs, errs[:3])
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
