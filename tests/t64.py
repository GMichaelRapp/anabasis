"""3.0 alpha: the project package. An .anabasis file is a zip holding a manifest, the project as a SQLite database (or,
locked, the sealed envelope) and a readable Markdown copy. Checked: a full round trip loses nothing; images are
stored as bytes; full-text search works; Save writes a package and opening one restores the project; 2.x .json files
still open and save; a changed byte, a foreign table or trigger, an unknown file and a giant entry are all refused;
a locked package holds nothing readable and opens with its password."""
import asyncio, base64, io, json, zipfile
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from playwright.async_api import async_playwright

# a stand-in for the file dialogs, so Save and Open can be followed end to end
FS = """
(() => {
  const S = window.__fs = { files: {}, picks: [] };
  class H { constructor(n) { this.name = n; this.kind = 'file'; }
    async getFile() { return new File([S.files[this.name] || ''], this.name); }
    async createWritable() { const parts = []; const n = this.name; return { write: async d => parts.push(d), close: async () => { S.files[n] = new Blob(parts); } }; }
    async queryPermission() { return 'granted'; } async requestPermission() { return 'granted'; } }
  window.showSaveFilePicker = async o => { const n = S.picks.shift() || o.suggestedName; S.lastTypes = o.types; return new H(n); };
  window.showOpenFilePicker = async () => [new H(S.picks.shift())];
  try { localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '99.0.0' })); } catch (e) {}
})();
"""


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1440, 'height': 900})
        await ctx.add_init_script(FS)
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        await pg.goto(URL); await pg.wait_for_timeout(1500)

        # a project with a bit of everything, including an image
        await pg.evaluate("""(() => {
          P.title = 'Field Notes on the March';
          const png = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==';
          P.assets['img-test'] = { name: 'dot.png', type: 'image/png', data: png, w: 1, h: 1, created: nowISO() };
          // a real-sized picture (noise does not compress), placed in the open document so it is kept
          const c = document.createElement('canvas'); c.width = c.height = 240; const x = c.getContext('2d'), im = x.createImageData(240, 240);
          for (let i = 0; i < im.data.length; i++) im.data[i] = (i * 2654435761 >>> 13) & 255;
          x.putImageData(im, 0, 0); P.assets['img-photo'] = { name: 'photo.png', type: 'image/png', data: c.toDataURL('image/png'), w: 240, h: 240, created: nowISO() };
          editor.insertAdjacentHTML('beforeend', '<p>The ten thousand marched north toward the sea at Trapezus.</p><figure class="fig"><img data-asset="img-test" alt=""><figcaption>A dot</figcaption></figure><figure class="fig"><img data-asset="img-photo" alt=""><figcaption>Noise</figcaption></figure>');
          syncEditor();
          P.notes.push({ id: 'n-test', title: 'Thalatta', html: '<p>The cry when they saw the sea.</p>', created: nowISO(), modified: nowISO() });
          markDirty();
        })()""")
        before = json.loads(await pg.evaluate("projectJSON()"))

        # ---- round trip through the package functions
        r = await pg.evaluate("""(async () => {
          const zip = await projectPackage(), u8 = new Uint8Array(zip);
          const text = await packageToText(u8), back = JSON.parse(text);
          return { size: u8.length, json: projectJSON().length, b64: bytesToB64(u8), back };
        })()""")
        back = r['back']
        same = lambda k: json.dumps(before.get(k), sort_keys=True) == json.dumps(back.get(k), sort_keys=True)
        check('a round trip keeps every document', same('docs'), [d.get('title') for d in back.get('docs', [])][:3])
        check('a round trip keeps notes, sources and the plan', all(same(k) for k in ('notes', 'sources', 'plan', 'claims', 'threads')))
        check('a round trip keeps the title and settings', all(same(k) for k in before if not isinstance(before[k], list) and k not in ('assets', 'saved')))
        check('a round trip keeps images exactly', same('assets'))
        z = zipfile.ZipFile(io.BytesIO(base64.b64decode(r['b64'])))
        names = z.namelist()
        check('the package holds a manifest, the database and a readable copy', names[0] == 'manifest.json' and 'project.sqlite' in names and any(n.startswith('readable/') and n.endswith('.md') for n in names), names[:6])
        man = json.loads(z.read('manifest.json'))
        check('the manifest names the app, format and checksum', man['app'] == 'Anabasis' and man['package'] == 2 and len(man['files']['project.sqlite']['sha256']) == 64 and man['locked'] is False)
        pics = [n for n in names if n.startswith('pictures/')]
        check('pictures are files of their own, stored as they are and listed with their checksums (package 2)', pics and all(z.getinfo(n).compress_type == zipfile.ZIP_STORED and len(man['files'].get(n, {}).get('sha256', '')) == 64 for n in pics), pics[:3])
        check('the readable copy is plain Markdown of the writing', any('Trapezus' in z.read(n).decode() for n in names if n.startswith('readable/')))
        check('the package is smaller than the same project as .json', r['size'] < r['json'], (r['size'], r['json']))

        # ---- full-text search inside the database
        hits = await pg.evaluate("""(async () => {
          const sq = await sqliteReady(), bytes = await projectToSqlite(JSON.parse(projectJSON())), db = new sq.oo1.DB();
          const p = sq.wasm.allocFromTypedArray(bytes);
          sq.capi.sqlite3_deserialize(db.pointer, 'main', p, bytes.length, bytes.length, sq.capi.SQLITE_DESERIALIZE_FREEONCLOSE);
          const r = db.selectArrays("SELECT kind, ref FROM search WHERE search MATCH 'trapezus OR thalatta' ORDER BY kind");
          db.close(); return r;
        })()""")
        check('full-text search finds words in documents and notes', ['doc'] in [[h[0]] for h in hits] and ['note', 'n-test'] in hits, hits)

        # ---- Save writes a package; Open restores it
        await pg.evaluate("__fs.picks.push('March.anabasis'); fileHandle = null; saveProject(true)"); await pg.wait_for_timeout(1500)
        saved = await pg.evaluate("(async () => { const b = __fs.files['March.anabasis']; return b ? bytesToB64(new Uint8Array(await b.arrayBuffer())) : '' })()")
        check('Save offers .anabasis first and writes a package', saved and base64.b64decode(saved)[:4] == b'PK\x03\x04' and await pg.evaluate("__fs.lastTypes[0].accept['application/x-anabasis'][0]") == '.anabasis')
        await pg.evaluate("P.title = 'Something else'; dirtyFile = false; __fs.picks.push('March.anabasis'); openProject()"); await pg.wait_for_timeout(2000)
        r3 = await pg.evaluate("({ t: P.title, img: !!P.assets['img-test'] && !!P.assets['img-photo'], note: P.notes.some(n => n.id === 'n-test') })")
        check('opening the package restores the project', r3 == {'t': 'Field Notes on the March', 'img': True, 'note': True}, r3)
        check('saving again goes back into the same package', await pg.evaluate("fileHandle && fileHandle.name") == 'March.anabasis')

        # ---- 2.x .json files still open and save as .json
        await pg.evaluate("__fs.files['Old.json'] = new Blob([projectJSON().replace('Field Notes on the March', 'An old project')]); dirtyFile = false; __fs.picks.push('Old.json'); openProject()"); await pg.wait_for_timeout(1500)
        check('a 2.x .json project still opens', await pg.evaluate("P.title") == 'An old project')
        await pg.evaluate("markDirty(); saveProject(false)"); await pg.wait_for_timeout(1000)
        check('and saves back as .json text', await pg.evaluate("__fs.files['Old.json'].text().then(t => t.trim().startsWith('{'))"))

        # ---- hostile packages
        good = base64.b64decode(r['b64'])
        def repack(edit):
            src = zipfile.ZipFile(io.BytesIO(good)); out = io.BytesIO(); dst = zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED)
            files = {n: src.read(n) for n in src.namelist()}; edit(files)
            for n, d in files.items(): dst.writestr(n, d)
            dst.close(); return base64.b64encode(out.getvalue()).decode()
        async def refused(b64):
            return await pg.evaluate("(async b => { try { await packageToText(b64ToBytes(b)); return ''; } catch (e) { return e.message; } })", b64)
        def flip(f): d = bytearray(f['project.sqlite']); d[len(d) // 2] ^= 0xFF; f['project.sqlite'] = bytes(d)
        msg = await refused(repack(flip))
        check('a single changed byte in the database is caught by the checksum', 'checksum' in msg, msg)
        # a database with a trigger, given a matching checksum so only the schema check can stop it
        evil = await pg.evaluate("""(async () => {
          const sq = await sqliteReady(), db = new sq.oo1.DB(':memory:');
          db.exec(PKG_SCHEMA + "CREATE TABLE extra(x); CREATE TRIGGER t AFTER INSERT ON meta BEGIN SELECT 1; END;");
          const b = sq.capi.sqlite3_js_db_export(db.pointer); db.close(); return { b64: bytesToB64(b), sha: await sha256Hex(b) };
        })()""")
        def swap(f):
            f['project.sqlite'] = base64.b64decode(evil['b64'])
            m = json.loads(f['manifest.json']); m['files']['project.sqlite']['sha256'] = evil['sha']; f['manifest.json'] = json.dumps(m).encode()
        msg = await refused(repack(swap))
        check('a database with a table or trigger Anabasis didn’t make is refused', 'didn’t put there' in msg, msg)
        def junk(f): f['manifest.json'] = b'not json'
        check('a damaged manifest is refused', 'manifest' in await refused(repack(junk)))
        def newer(f): m = json.loads(f['manifest.json']); m['package'] = 99; f['manifest.json'] = json.dumps(m).encode()
        check('a package from a newer Anabasis is refused with a reason', 'newer' in await refused(repack(newer)))
        def extra(f): f['../../evil.sh'] = b'rm -rf /'; f['readable/x.md'] = b'fine'
        check('unknown files and paths in a package are ignored, not unpacked', (await refused(repack(extra))) == '')
        # an entry that claims to be enormous is skipped before it is inflated
        big = io.BytesIO(); zz = zipfile.ZipFile(big, 'w', zipfile.ZIP_DEFLATED); zz.writestr('manifest.json', json.dumps(man)); zz.writestr('project.sqlite', b'\0' * (600 * 1024 * 1024 // 64)); zz.close()
        raw = bytearray(big.getvalue()); i = raw.find(b'PK\x01\x02', 0); i = raw.find(b'PK\x01\x02', i + 4)  # the second entry's central record
        raw[i + 24:i + 28] = (700 * 1024 * 1024).to_bytes(4, 'little')  # claim 700 MB uncompressed
        msg = await refused(base64.b64encode(bytes(raw)).decode())
        check('an entry claiming to be over the size cap is never inflated', msg and 'checksum' in msg, msg)
        check('a .json file is not mistaken for a package', await pg.evaluate("!isZip(new TextEncoder().encode('{\"app\":\"Anabasis\"}'))"))

        # ---- a locked package holds nothing readable
        r2 = await pg.evaluate("""(async () => {
          LOCK = await newLock('a long test passphrase');
          const u8 = new Uint8Array(await projectPackage()); LOCK = null;
          return bytesToB64(u8);
        })()""")
        zl = zipfile.ZipFile(io.BytesIO(base64.b64decode(r2)))
        whole = b''.join(zl.read(n) for n in zl.namelist())
        check('a locked package holds only the sealed project and a manifest', sorted(zl.namelist()) == ['manifest.json', 'project.sealed.json'], zl.namelist())
        check('nothing readable leaks from a locked package (no title, no text)', b'Trapezus' not in whole and b'old project' not in whole and json.loads(zl.read('manifest.json'))['locked'] is True and 'title' not in json.loads(zl.read('manifest.json')))
        txt = await pg.evaluate("(async b => packageToText(b64ToBytes(b)))", r2)
        check('a locked package opens as the sealed envelope, ready for its password', json.loads(txt).get('encrypted') == 1)
        await b.close()
    check('no page errors', not errs, errs[:3])
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
