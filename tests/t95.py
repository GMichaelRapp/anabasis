"""3.0 security pass. Every importer is fed hostile files (markup meant to run, links meant to load, prototype keys,
malformed, deeply nested or enormous structure) through its own file input; every service Anabasis may ask is made to
answer with hostile data. Nothing may run, load from outside, reach a sink unescaped, pollute Object.prototype, crash
or hang. Also: a clip link from outside asks first and looks nothing up until you agree; a locked project's text index
is sealed; a locked project asks once before anything leaves it unsealed; CSV exports can't carry formulas; citation
data is tidied on the way in; Word files are read in an inert document; every saved web page is locked down."""
import asyncio, json, os, re, tempfile, time, urllib.parse
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
import fuzz_files
from playwright.async_api import async_playwright

PREFS = "localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '9.9.9', autoBackup: false, instNever: true }))"
# detectors: what the sanitizer had to take out at a sink (it shouldn't have to, for anything dangerous), elements with
# handlers or javascript: addresses put into the page, policy violations other than the parser's own reports, prototypes
HOOK = r"""() => { window.__leak = []; window.__csp = []; window.PWN = 0; window.__ins = [];
  window.TT_AUDIT = removed => removed.forEach(r => { const d = r.element ? 'el:' + r.element.nodeName : 'attr:' + r.attribute.name + '=' + String(r.attribute.value).slice(0, 60);
    if (/^el:(SCRIPT|IFRAME|OBJECT|EMBED|FRAME)|^attr:on|^attr:(href|src|xlink:href|action)=\s*javascript:/i.test(d)) window.__leak.push(d); });
  document.addEventListener('securitypolicyviolation', e => { if (!/^script-src-attr/.test(e.violatedDirective)) window.__csp.push(e.violatedDirective + ' ' + e.blockedURI); }, true);
  window.ask = async () => true; window.confirm = () => true;
  const bad = n => n && n.nodeType === 1 && [n, ...n.querySelectorAll('*')].some(e => [...e.attributes].some(a => /^on/i.test(a.name) || (/^(href|src|xlink:href|action|formaction)$/i.test(a.name) && /^\s*javascript:/i.test(a.value))));
  const wrap = (proto, name) => { const f = proto[name]; proto[name] = function (...args) { if (args.some(a => a && (a.nodeType === 11 ? [...a.childNodes].some(bad) : bad(a)))) window.__ins.push(name); return f.apply(this, args); }; };
  ['appendChild', 'insertBefore', 'replaceChild'].forEach(n => wrap(Node.prototype, n)); ['append', 'prepend', 'replaceWith', 'before', 'after', 'replaceChildren'].forEach(n => wrap(Element.prototype, n)); }"""
STATE = "() => ({ leak: window.__leak, csp: window.__csp, ins: window.__ins, pwn: window.PWN, proto: ({}).polluted || Object.prototype.polluted || null })"
CASES = [('fileCsl', 'evil.bib'), ('fileCsl', 'evil.ris'), ('fileCsl', 'evil.json'), ('fileCsl', 'deep.json'), ('fileCsl', 'garbage.bib'),
  ('fileMd', 'evil.md'), ('fileMd', 'notecards.md'), ('fileTranscript', 'evil.srt'), ('fileTranscript', 'evil.vtt'), ('fileTranscript', 'evil.docx'),
  ('fileFigure', 'evil.svg'), ('fileDocx', 'evil.docx'), ('fileDocx', 'garbage.docx'), ('filePdf', 'evil.epub'),
  ('zFile', 'zotero.json'), ('libFile', 'library.json'), ('rviFile', 'review.json'), ('rviFile', 'evil.docx'),
  ('fileTakeBack', 'takeback.json'), ('fileTakeBack', 'notjson.json'), ('fileOpen', 'garbage.anabasis'), ('fileOpen', 'notjson.json'), ('fileOpen', 'takeback.json')]
PW = 'window.PWN=(window.PWN||0)+1'
E = f'"><img src=x onerror="{PW}"><svg onload="{PW}"> javascript:{PW}'
NET = {'doi.org/': {'type': 'article-journal', 'title': E, 'author': [{'family': E, 'given': E}, E], 'container-title': [E], 'URL': f'javascript:{PW}', 'DOI': '10.1/' + E, 'issued': {'date-parts': [[E]]}, 'publisher': {'x': E}},
  'openlibrary.org/api': {'ISBN:9780306406157': {'title': E, 'authors': [{'name': E}], 'publishers': [{'name': E}], 'publish_date': E, 'url': f'javascript:{PW}'}},
  'wikipedia.org': [{'itemType': 'webpage', 'title': E, 'url': f'javascript:{PW}', 'author': [[E, E]], 'websiteTitle': E, 'date': E}],
  'api.crossref.org': {'message': {'type': 'retraction', 'title': ['Retracted: ' + E], 'updated-by': [{'type': E, 'DOI': E, 'label': E}, {'type': 'retraction', 'DOI': f'javascript:{PW}'}]}},
  'archive.org/wayback': {'archived_snapshots': {'closest': {'available': True, 'url': 'https://web.archive.org/web/20200101000000/https://x.example/"><img src=x onerror=' + PW + '>', 'timestamp': E, 'status': E}}}}


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    tmp = tempfile.mkdtemp(prefix='anabasis-fuzz-'); fuzz_files.make(tmp)
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        async def fresh(route_net=None):
            ctx = await b.new_context(viewport={'width': 1360, 'height': 860}); await ctx.add_init_script(PREFS)
            net = []
            async def route(r):
                u = r.request.url
                if u.startswith(('file:', 'data:', 'blob:')): return await r.continue_()
                if route_net:
                    for k, v in route_net.items():
                        if k in u and not ('doi.org/' == k and 'crossref' in u): return await r.fulfill(status=200, content_type='application/json', body=json.dumps(v), headers={'Access-Control-Allow-Origin': '*'})
                net.append(u[:100]); await r.abort()
            await ctx.route('**/*', route)
            pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:160])); pg.on('dialog', lambda d: asyncio.ensure_future(d.dismiss()))
            await pg.goto(URL); await pg.wait_for_timeout(800)
            return ctx, pg, net, errs

        # ---- every importer, hostile files through its own file input
        bad = []; slow = []
        for inp, fn in CASES:
            ctx, pg, net, errs = await fresh()
            await pg.evaluate("() => { editor.innerHTML = '<p>Cyrus gathered his army at Sardis.</p>'; onEdit(); syncEditor(); }"); await pg.evaluate(HOOK)
            t0 = time.time(); await pg.set_input_files('#' + inp, os.path.join(tmp, fn)); quiet = 0
            while time.time() - t0 < 12 and quiet < 4:
                await pg.wait_for_timeout(250)
                busy = await pg.evaluate("() => { const d = [...document.querySelectorAll('dialog[open]')]; d.forEach(x => { const b = x.querySelector('.primary, button[id$=Ok]'); if (b && !b.disabled) b.click(); }); return d.length > 0 || !!document.querySelector('.toast.busy'); }")
                quiet = 0 if busy else quiet + 1
            took = time.time() - t0
            await pg.evaluate("() => { try { renderSourceList(); renderNoteList(); switchTab('sources'); P.sources.slice(0, 25).forEach(s => openSource(s.id)); switchTab('notes'); P.notes.slice(0, 25).forEach(n => openNote(n.id)); } catch (e) { window.__rerr = String(e); } }")
            await pg.wait_for_timeout(300)
            r = await pg.evaluate(STATE); rerr = await pg.evaluate("() => window.__rerr || ''")
            if r['leak'] or r['csp'] or r['ins'] or r['pwn'] or r['proto'] or net or errs or rerr: bad.append((inp, fn, {k: v for k, v in dict(r, net=net, errs=errs, rerr=rerr).items() if v}))
            if took > 10: slow.append((fn, round(took, 1)))
            await ctx.close()
        check(f'{len(CASES)} hostile files through every importer: nothing runs, loads, leaks, pollutes or crashes', not bad, json.dumps(bad)[:1500])
        check('…and none of them hangs the app', not slow, slow)

        # ---- hostile answers from every service
        ctx, pg, net, errs = await fresh(NET); await pg.evaluate(HOOK)
        for q in ['10.1000/xyz123', '9780306406157', 'https://news.example/story']:
            await pg.evaluate("(q) => { $('#quickId').value = q; quickAdd(); }", q); await pg.wait_for_timeout(1200)
        await pg.evaluate("() => P.sources.forEach(s => { s.csl.DOI = s.csl.DOI || '10.1/abc'; s.csl.URL = 'https://x.example/a'; })")
        for opener, run in [("openDesk('retractions')", '#rcRun'), ("openDesk('links')", '#lkRun')]:
            await pg.evaluate(f"() => {{ try {{ {opener} }} catch (e) {{}} }}"); await pg.wait_for_timeout(300)
            await pg.evaluate(f"() => {{ const b = document.querySelector('{run}'); if (b) b.click(); }}"); await pg.wait_for_timeout(3000)
        await pg.evaluate("() => { switchTab('sources'); P.sources.forEach(s => openSource(s.id)); }"); await pg.wait_for_timeout(400)
        r = await pg.evaluate(STATE)
        links = await pg.evaluate("() => [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href')).filter(h => /^\\s*javascript:|[\"<>]/i.test(h))")
        dois = await pg.evaluate("() => P.sources.flatMap(s => (s.rc && s.rc.notices || []).filter(n => n.type !== 'notice').map(n => n.doi)).filter(d => d && !/^10\\.\\d{4,9}\\//.test(d))")
        check('hostile answers from DOI, Open Library, Wikipedia, Crossref and the Wayback Machine: nothing runs or leaks', not (r['leak'] or r['csp'] or r['ins'] or r['pwn'] or r['proto'] or errs), (r, errs))
        check('…no link from them is javascript: or carries a raw quote or bracket; a notice’s DOI must be a DOI', not links and not dois, (links[:3], dois[:3]))
        r = await pg.evaluate("() => P.sources.filter(s => /onerror/.test(s.csl.title || '')).map(s => [Array.isArray(s.csl.author) && s.csl.author.every(a => a && typeof a === 'object'), typeof s.csl['container-title'], typeof s.csl.publisher])")
        check('…and the citation data they give is tidied: names are lists of names, other fields are text', r and all(x[0] and x[1] in ('string', 'undefined') and x[2] in ('string', 'undefined') for x in r), r)
        await ctx.close()

        # ---- a clip link from outside
        ctx, pg, net, errs = await fresh()
        n0 = await pg.evaluate("P.sources.length")
        await pg.evaluate("() => { window.__asked = []; window.ask = async (t, m) => { window.__asked.push(m); return false; }; }")
        clip = {'v': 1, 'url': 'https://example.org/report', 'title': 'Annual report', 'site': 'Example', 'sel': 'A quoted passage.', 'doi': '10.1000/xyz'}
        await pg.evaluate("(c) => { location.hash = '#clip=' + encodeURIComponent(JSON.stringify(c)); }", clip); await pg.wait_for_timeout(800)
        r = await pg.evaluate("() => ({ n: P.sources.length, asked: window.__asked })")
        check('a clip arriving by a link from outside asks first; declined, nothing is added and nothing is looked up', r['n'] == n0 and r['asked'] and r['asked'][0].find('example.org') >= 0 and not net, (r, net))
        key = await pg.evaluate("clipKey()")
        await pg.evaluate("(c) => { location.hash = '#clip=' + encodeURIComponent(JSON.stringify(c)); }", dict(clip, k=key, doi='')); await pg.wait_for_timeout(800)
        r = await pg.evaluate("() => ({ n: P.sources.length, asked: window.__asked.length, src: /k:\"[0-9a-f]{32}\"/.test(clipperSource()) })")
        check('…one from this browser’s own clipper bookmark (with its key) goes straight in, and the bookmark carries the key', r['n'] == n0 + 1 and r['asked'] == 1 and r['src'], r)
        for c in [{'url': 'javascript:alert(1)', 'title': 'x'}, {'url': 'not a url'}, [1, 2], 'str', {'url': 'https://e.example/', 'authors': 'not a list', 'title': {'x': 1}, 'sel': 'x' * 50000, 'k': key}]:
            await pg.evaluate("(c) => { location.hash = '#clip=' + encodeURIComponent(JSON.stringify(c)); }", c); await pg.wait_for_timeout(300)
        r = await pg.evaluate("() => ({ n: P.sources.length, last: P.sources[P.sources.length - 1].csl, note: (P.notes[0] || {}).body || '' })")
        check('…a clip with a bad address is dropped; odd fields are cleaned and the quotation capped', r['n'] == n0 + 2 and r['last']['URL'] == 'https://e.example/' and 'title' not in r['last'] and len(r['note']) <= 20000 and not errs, (r['n'], r['last'], len(r['note']), errs))
        await ctx.close()

        # ---- citation data tidied, CSV formulas defused, Word read inertly
        ctx, pg, net, errs = await fresh()
        r = await pg.evaluate("""() => { const t = cslTidy({ type: 'book', title: ['A', 'B'], author: 'Lee, Chen and Ortiz, Sam', editor: [null, 5, { family: 'Whitfield', given: { x: 1 } }], issued: '1999', accessed: { 'date-parts': [['2020', 'x', 3]] }, publisher: { evil: 1 }, ['__proto__']: { polluted: 1 }, note: 'x'.repeat(30000) });
          return { title: t.title, authors: t.author, editors: t.editor, issued: t.issued, acc: t.accessed, pub: 'publisher' in t, note: t.note.length, proto: ({}).polluted || null, bad: cslTidy('x'), arr: cslTidy([1]) }; }""")
        check('citation data is tidied: text names become names, bad names and objects dropped, dates checked, text capped',
              r['title'] == 'A' and len(r['authors']) == 2 and r['authors'][0]['family'] == 'Lee' and r['editors'] == [{'family': 'Whitfield'}] and r['issued'].get('date-parts') == [[1999]] and r['acc'] == {'date-parts': [[2020, 3]]} and not r['pub'] and r['note'] == 20000 and r['proto'] is None and r['bad'] == {'type': 'book'} and r['arr'] == {'type': 'book'}, r)
        r = await pg.evaluate("() => [csvSafe('=HYPERLINK(\"https://evil.example\")'), csvSafe('+cmd|x'), csvSafe('@SUM(1)'), csvSafe('-5'), csvSafe('+3.2%'), csvSafe('-1,200.50'), csvSafe('plain'), csvSafe('- a list item'), datasetCSV({ cols: ['a', 'b'], rows: [['=1+1', '-2']] })]")
        check('CSV exports can’t carry a formula: =, +, -, @ get an apostrophe; plain numbers are left alone',
              r[:8] == ["'=HYPERLINK(\"https://evil.example\")", "'+cmd|x", "'@SUM(1)", '-5', '+3.2%', '-1,200.50', 'plain', "'- a list item"] and r[8] == "a,b\n'=1+1,-2", r)
        src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'app.js'), encoding='utf-8').read()
        check('a Word file’s HTML is read in an inert document until it is cleaned', "const tmp = new DOMParser().parseFromString('<body>' + r.value + '</body>', 'text/html').body;" in src)
        await ctx.close()

        # ---- a locked project: its text index is sealed, and nothing leaves it unsealed without asking
        ctx, pg, net, errs = await fresh()
        await pg.evaluate("async () => { LOCK = await newLock('correct horse battery'); LOCK_OUT_OK = false; }")
        r = await pg.evaluate("""async () => { const s = P.sources[0]; await ftxStore.set(s.id, { name: 'x.pdf', pages: ['The secret text of page one.'] });
          const raw = await idbReq('readonly', st => st.get('ftx:' + s.id)), back = await ftxStore.get(s.id);
          return { sealed: !!(raw && raw.sealed), plain: JSON.stringify(raw).includes('secret text'), back: back && back.pages[0] }; }""")
        check('a locked project’s search index of its PDFs is sealed in the browser, and opens with its key', r['sealed'] and not r['plain'] and r['back'] == 'The secret text of page one.', r)
        r = await pg.evaluate("""async () => { const asked = []; window.ask = async (t, m) => { asked.push(t + ' | ' + m); return false; }; let made = 0; const u0 = URL.createObjectURL; URL.createObjectURL = b => { made++; return u0(b); };
          download('notes.md', '# Notes', 'text/markdown'); await new Promise(r => setTimeout(r, 200)); const first = made;
          download('p.json', await projectFileText(), 'application/json'); download('x - recovery key.txt', 'KEY', 'text/plain'); await new Promise(r => setTimeout(r, 200));
          const sealedMade = made - first; window.ask = async (t, m) => { asked.push(t); return true; };
          download('notes.md', '# Notes', 'text/markdown'); await new Promise(r => setTimeout(r, 200)); download('more.md', '# More', 'text/markdown'); await new Promise(r => setTimeout(r, 200));
          const lib = await libAdd([]); URL.createObjectURL = u0;
          return { asked, first, sealedMade, after: made, lib }; }""")
        check('a locked project asks before a file leaves it unsealed; declined, nothing is written', r['first'] == 0 and 'won’t be locked' in r['asked'][0] and 'notes.md' in r['asked'][0], r)
        check('…a sealed project file and its recovery key go without asking', r['sealedMade'] == 2, r)
        check('…once agreed, it doesn’t ask again that session (library included)', r['after'] == 4 and len(r['asked']) == 2 and not r['lib'].get('cancelled'), r)
        await pg.evaluate("async () => { LOCK = await newLock('correct horse battery'); LOCK_OUT_OK = false; }")
        r = await pg.evaluate("async () => { let asked = 0; window.ask = async () => { asked++; return false; }; const r = await libAdd(P.sources); return { asked, r }; }")
        check('…saving a locked project’s sources to the shared library asks first', r['asked'] == 1 and r['r'].get('cancelled'), r)
        await ctx.close()

        # ---- every saved web page is locked down
        ctx, pg, net, errs = await fresh()
        pages = await pg.evaluate("""async () => { editor.innerHTML = '<p>Cyrus gathered his army.</p>'; onEdit(); syncEditor(); const out = {};
          out.standalone = pageCSP(exportStandaloneHTML(curDoc())); out.review = pageCSP(reviewPageHTML(curDoc(), 'Please look', 'full')); out.comments = pageCSP(reviewPageHTML(curDoc(), 'Please look', 'comments'));
          const keep = []; const d0 = window.download; window.download = (n, t, ty) => keep.push([n, typeof t === 'string' ? pageCSP(t) : '', ty]); try { await exportDashboard(projectDashboard()); } catch (e) {} window.download = d0;
          keep.filter(k => k[2] === 'text/html').forEach(k => out[k[0]] = k[1]); return out; }""")
        probs = {}
        for k, h in pages.items():
            m = re.search(r'http-equiv="Content-Security-Policy" content="([^"]*)"', h); csp = m.group(1) if m else ''
            miss = [x for x in ["default-src 'none'", "base-uri 'none'", "form-action 'none'"] if x not in csp]
            ext = re.findall(r'\ssrc="https?:', h); inl = re.findall(r'\son[a-z]+="', h)
            if miss or ext or inl or "'unsafe-inline'" in re.sub(r"style-src 'unsafe-inline'", '', csp): probs[k] = (miss, ext[:2], inl[:2])
        check(f'every saved web page ({len(pages)} kinds) carries a strict policy: nothing from outside, no forms, no base, only its own scripts', len(pages) >= 4 and not probs, probs)
        await ctx.close()
        await b.close()
    print('ALL PASS' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    raise SystemExit(0 if asyncio.run(main()) else 1)
