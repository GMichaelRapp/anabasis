#!/usr/bin/env python3
"""Build the browser storage probe: one HTML page that checks, in whatever browser opens it, each piece the 3.0 web
version would rely on to keep a SQLite working copy in the browser's private file area (OPFS).

    python tools/probe/probe.py           writes dist/probe.html
    python tools/probe/run.py             runs it in Chromium, Firefox and WebKit, from disk and from a local server

Open dist/probe.html by double-clicking it (the "opened from disk" case), and from a web address, in each browser.
Then reload it, and quit and reopen the browser, to see whether what it stored survived.

The page uses the same security policy as Anabasis (scripts fingerprinted or from blob:, WebAssembly allowed,
workers from blob: only, no network), so what passes here will pass in the app.
"""
import base64, hashlib, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import build  # noqa: E402  (reuses the SQLite script exactly as the app ships it)

PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src @HASHES@ 'wasm-unsafe-eval' blob:; style-src 'unsafe-inline'; worker-src blob:; connect-src blob: data:; img-src data:">
<title>Anabasis storage probe</title>
<style>
body{font:15px/1.5 system-ui,sans-serif;max-width:860px;margin:32px auto;padding:0 20px;color:#14181D;background:#F4F6F2}
h1{font-size:22px;margin:0 0 4px}p{margin:6px 0 14px}table{border-collapse:collapse;width:100%;background:#fff}
td,th{border-bottom:1px solid #D9DED6;padding:7px 10px;text-align:left;vertical-align:top}th{font-weight:600}
.pass{color:#1E6B34;font-weight:600}.fail{color:#9C2A16;font-weight:600}.info{color:#5A6470}
button{font:inherit;padding:6px 14px;margin-top:14px}code{font-size:13px}#env{color:#5A6470}
</style></head><body>
<h1>Anabasis storage probe</h1>
<p id="env"></p>
<table><thead><tr><th>Check</th><th>Result</th><th>Detail</th></tr></thead><tbody id="rows"></tbody></table>
<button id="copy" type="button">Copy results</button>
<p class="info">Reload this page, then quit and reopen the browser, to check the last two rows again.</p>
<script type="text/plain" id="lib-sqlite">@SQLITE@</script>
<script type="application/octet-stream" id="sqlite-wasm">@WASM@</script>
<script>@PROBE@</script>
</body></html>
"""

PROBE = r"""
(async () => {
  const rows = document.getElementById('rows'), results = [];
  const where = location.protocol === 'file:' ? 'opened from disk' : location.protocol + '//' + location.host;
  document.getElementById('env').textContent = navigator.userAgent + ' — ' + where;
  const row = (name, ok, detail) => {
    const tr = document.createElement('tr'), s = ok === true ? 'pass' : ok === false ? 'fail' : 'info';
    [name, ok === true ? 'pass' : ok === false ? 'fail' : 'note', detail || ''].forEach((t, i) => { const td = document.createElement('td'); td.textContent = t; if (i === 1) td.className = s; tr.appendChild(td); });
    rows.appendChild(tr); results.push({ name, ok, detail: detail || '' });
  };
  const check = async (name, fn) => { try { const d = await fn(); row(name, true, d); return true; } catch (e) { row(name, false, String(e && e.message || e).slice(0, 200)); return false; } };
  const sqliteCode = document.getElementById('lib-sqlite').textContent, wasmB64 = document.getElementById('sqlite-wasm').textContent.trim();
  const wasm = () => { const bin = atob(wasmB64), u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); return u; };
  const stamp = new Date().toISOString();

  row('Secure context', isSecureContext, isSecureContext ? 'yes' : 'no: some storage features are withheld');
  const hasOpfs = await check('Private file area (OPFS) opens', async () => { if (!navigator.storage || !navigator.storage.getDirectory) throw new Error('not offered'); await navigator.storage.getDirectory(); return 'yes'; });
  if (hasOpfs) await check('OPFS: write and read a file from the page', async () => {
    const dir = await navigator.storage.getDirectory(), fh = await dir.getFileHandle('probe-page.txt', { create: true });
    if (!fh.createWritable) throw new Error('createWritable not offered on the page (workers may still write)');
    const w = await fh.createWritable(); await w.write('hello ' + stamp); await w.close();
    const t = await (await fh.getFile()).text(); if (t !== 'hello ' + stamp) throw new Error('read back differed'); return 'round trip ok';
  });
  // a worker, made the way the app would make one: from a blob, under the same policy
  const workerCode = `
    self.onmessage = async e => {
      const out = {};
      try { const d = await navigator.storage.getDirectory(); const fh = await d.getFileHandle('probe-worker.txt', { create: true });
        const h = await fh.createSyncAccessHandle(); const enc = new TextEncoder().encode('worker ' + e.data.stamp); h.truncate(0); h.write(enc, { at: 0 }); h.flush();
        const buf = new Uint8Array(h.getSize()); h.read(buf, { at: 0 }); h.close(); out.sync = new TextDecoder().decode(buf) === 'worker ' + e.data.stamp ? 'ok' : 'read back differed';
      } catch (err) { out.sync = 'FAIL ' + (err && err.message || err); }
      try {
        const sq = await sqlite3InitModule({ wasmBinary: e.data.wasm, print: () => {}, printErr: () => {} });
        const mem = new sq.oo1.DB(':memory:'); mem.exec('CREATE TABLE t(x); INSERT INTO t VALUES (42)'); out.memory = mem.selectValue('SELECT x FROM t') === 42 ? 'ok' : 'wrong value'; mem.close();
        try {
          const pool = await sq.installOpfsSAHPoolVfs({ name: 'anabasis-probe' });
          const db = new pool.OpfsSAHPoolDb('/probe.sqlite3');
          db.exec('CREATE TABLE IF NOT EXISTS visits(at TEXT)');
          out.previous = db.selectValue('SELECT max(at) FROM visits') || '';
          db.exec({ sql: 'INSERT INTO visits VALUES (?)', bind: [e.data.stamp] });
          out.count = db.selectValue('SELECT count(*) FROM visits'); db.close(); out.opfsDb = 'ok';
        } catch (err) { out.opfsDb = 'FAIL ' + (err && err.message || err); }
      } catch (err) { out.memory = 'FAIL ' + (err && err.message || err); }
      self.postMessage(out);
    };`;
  let w = null;
  const workerOk = await check('A background worker starts (from blob:)', async () => {
    w = new Worker(URL.createObjectURL(new Blob([sqliteCode, '\n', workerCode], { type: 'text/javascript' }))); // SQLite rides inside the worker's own script
    await new Promise((res, rej) => { w.onerror = e => rej(new Error(e.message || 'worker error')); setTimeout(res, 300); });
    return 'yes';
  });
  if (workerOk) {
    const out = await new Promise(res => { w.onmessage = e => res(e.data); w.onerror = e => res({ sync: 'FAIL ' + (e.message || 'worker error'), memory: 'FAIL worker error', opfsDb: 'FAIL worker error' }); w.postMessage({ stamp, wasm: wasm() }); setTimeout(() => res({ sync: 'FAIL timed out', memory: 'FAIL timed out', opfsDb: 'FAIL timed out' }), 20000); });
    const r = (name, v) => row(name, v === 'ok', v);
    r('OPFS: fast file access in a worker', out.sync);
    r('SQLite runs in a worker', out.memory);
    r('SQLite database in OPFS (opfs-sahpool)', out.opfsDb);
    if (out.opfsDb === 'ok') row('SQLite database survived from an earlier visit', out.previous ? true : null, out.previous ? `last visit ${out.previous}; ${out.count} visits recorded` : 'first visit here; reload, then quit and reopen the browser');
  }
  await check('SQLite runs on the page itself', async () => {
    const s = document.createElement('script'); s.src = URL.createObjectURL(new Blob([sqliteCode], { type: 'text/javascript' }));
    await new Promise((res, rej) => { s.onload = res; s.onerror = () => rej(new Error('the browser refused to run it')); document.head.appendChild(s); });
    const sq = await sqlite3InitModule({ wasmBinary: wasm(), print: () => {}, printErr: () => {} });
    const db = new sq.oo1.DB(':memory:'); db.exec('CREATE TABLE t(x)'); db.close(); return 'yes';
  });
  await check('Browser asked to keep storage', async () => {
    if (!navigator.storage || !navigator.storage.persist) throw new Error('not offered');
    const granted = await Promise.race([navigator.storage.persist(), new Promise(r => setTimeout(() => r(false), 3000))]), already = navigator.storage.persisted ? await navigator.storage.persisted() : granted;
    if (!granted && !already) throw new Error('not granted: the browser may clear storage when space runs low');
    return 'granted';
  });
  await check('IndexedDB (today’s working copy) writes and reads', () => new Promise((res, rej) => {
    const r = indexedDB.open('anabasis-probe', 1);
    r.onupgradeneeded = () => r.result.createObjectStore('kv');
    r.onerror = () => rej(r.error || new Error('could not open'));
    r.onsuccess = () => { const db = r.result, t = db.transaction('kv', 'readwrite'), st = t.objectStore('kv'); const g = st.get('last'); g.onsuccess = () => { st.put(stamp, 'last'); t.oncomplete = () => { db.close(); res(g.result ? 'earlier visit ' + g.result : 'first visit here'); }; }; t.onerror = () => rej(t.error); };
  }));
  document.getElementById('copy').onclick = () => { const txt = [document.getElementById('env').textContent].concat(results.map(r => `${r.ok === true ? 'PASS' : r.ok === false ? 'FAIL' : 'NOTE'}  ${r.name}: ${r.detail}`)).join('\n'); navigator.clipboard.writeText(txt).catch(() => {}); };
  window.__probe = results; document.title = 'Anabasis storage probe: done';
})();
"""


def main():
    sqlite = build.safe(build.sqlite_classic())
    wasm = base64.b64encode((ROOT / 'vendor/sqlite/sqlite3.wasm').read_bytes()).decode()
    probe = build.safe(PROBE)
    h = "'sha256-" + base64.b64encode(hashlib.sha256(probe.encode()).digest()).decode() + "'"
    out = PAGE.replace('@HASHES@', h).replace('@SQLITE@', sqlite).replace('@WASM@', wasm).replace('@PROBE@', probe)
    p = ROOT / 'dist' / 'probe.html'; p.parent.mkdir(exist_ok=True); p.write_text(out, encoding='utf-8', newline='')
    print(f'{p.relative_to(ROOT)} ({len(out) / 1048576:.1f} MB)')


if __name__ == '__main__':
    main()
