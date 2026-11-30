"""Stress: old files. Every Anabasis release ever published makes a project file of its own (its sample project
plus a document, note and source marked with its version), and this version opens each one, saves it as an
.anabasis package, and opens that again. Passes when every file opens and nothing is lost: the same documents,
notes and sources, the same words in every document, and the marked ones there.

The releases are downloaded from GitHub once and kept in tests/out/releases/."""
import asyncio, json, os, re, urllib.request
from playwright.async_api import async_playwright
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from common import args, Server, Report, launch, new_page, run, OUT, PREFS

A = args(lambda ap: ap.add_argument('--only', default='', help='comma-separated versions, such as 1.0.0,2.12.0'))
CACHE = OUT / 'releases'

MAKE = """(v => {
  const d = P.docs[0];
  d.html = (d.html || '') + `<p>MARKDOC${v.replace(/\\W/g, '')} The march to the sea, as version ${v} wrote it.</p>`;
  if (typeof openDoc === 'function') { try { openDoc(d.id, true); } catch (e) {} }
  P.notes = P.notes || [];
  const n = typeof newNote === 'function' ? newNote() : { id: 'n' + Date.now(), title: '', body: '' };
  n.title = 'MARKNOTE' + v.replace(/\\W/g, ''); n.body = 'A note kept since ' + v + '.'; P.notes.push(n);
  P.sources = P.sources || [];
  P.sources.push({ id: 'srcold', csl: { type: 'book', title: 'MARKSRC' + v.replace(/\\W/g, ''), author: [{ family: 'Xenophon' }], issued: { 'date-parts': [[1922]] }, publisher: 'Loeb' } });
  return typeof projectJSON === 'function' ? projectJSON() : JSON.stringify(P);
})"""

SHAPE = """(() => {
  const txt = h => { const b = document.createElement('div'); b.innerHTML = h || ''; return b.textContent.replace(/\\s+/g, ' ').trim(); };
  return { docs: P.docs.map(d => [d.title, txt(d.html)]), notes: P.notes.map(n => n.title || ''), sources: P.sources.map(s => (s.csl && s.csl.title) || '') };
})()"""


def releases():
    req = urllib.request.Request('https://api.github.com/repos/gmichaelrapp/anabasis/releases?per_page=100', headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'anabasis-stress'})
    if os.environ.get('GITHUB_TOKEN'): req.add_header('Authorization', 'Bearer ' + os.environ['GITHUB_TOKEN'])
    rel = json.load(urllib.request.urlopen(req, timeout=60))
    tags = [r['tag_name'] for r in rel if not r.get('draft') and any(a['name'] == 'anabasis.html' for a in r.get('assets', []))]
    return sorted(tags, key=lambda t: [int(x) if x.isdigit() else 0 for x in re.split(r'[.\-]', t.lstrip('v').replace('alpha', '0'))])


def fetch(tag):
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f'{tag}.html'
    if not f.exists():
        req = urllib.request.Request(f'https://github.com/gmichaelrapp/anabasis/releases/download/{tag}/anabasis.html', headers={'User-Agent': 'anabasis-stress'})
        f.write_bytes(urllib.request.urlopen(req, timeout=120).read())
    return f


def norm(t):  # what an editor may tidy: spaces, and the zero-width marks some versions left at a caret
    return re.sub(r'[​﻿]', '', re.sub(r'\s+', ' ', t)).strip()


async def main():
    rep = Report('old_files', A.browser); srv = Server(A.port); errs = []
    tags = releases()
    if A.only: tags = [t for t in tags if t.lstrip('v') in A.only.split(',')]
    if A.quick: tags = tags[:1] + tags[len(tags) // 2:len(tags) // 2 + 1] + tags[-1:]
    tags = [t for t in tags if not t.startswith('v3.')] + [t for t in tags if t.startswith('v3.')]
    rep.metric('releases', len(tags))
    old_srv = Server(A.port + 1, root=CACHE)
    problems = []
    async with async_playwright() as pw:
        b = await launch(pw, A.browser)
        for tag in tags:
            v = tag.lstrip('v')
            try: fetch(tag)
            except Exception as e: problems.append(f'{v}: couldn’t download ({e})'); continue
            # make the file in the old version
            oerrs = []
            ctx = await b.new_context(viewport={'width': 1440, 'height': 900}); await ctx.add_init_script(PREFS)
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: oerrs.append(str(e)[:200]))
            try:
                await pg.goto(f'http://localhost:{A.port + 1}/{tag}.html')
                await pg.wait_for_function("() => typeof P !== 'undefined' && P && Array.isArray(P.docs) && P.docs.length", timeout=60000)
                await pg.wait_for_timeout(800)
                text = await pg.evaluate(MAKE, v)
                # 3.0 test builds save packages: keep theirs too
                pkg = await pg.evaluate("(async () => typeof projectPackage === 'function' ? bytesToB64(new Uint8Array(await projectPackage())) : '')()")
            except Exception as e:
                problems.append(f'{v}: the old version couldn’t make a file ({str(e)[:150]})'); await ctx.close(); continue
            await ctx.close()
            old = json.loads(text)
            # open it here, save it as a package, open that
            ctx, cur = await new_page(b, srv.url, errs)
            try:
                got = await cur.evaluate("""(async ([t, v]) => {
                  dirtyFile = false; await loadProjectFile(new File([t], 'Old ' + v + '.json'));
                  return true;
                })""", [text, v])
                first = await cur.evaluate(SHAPE)
                pk = await cur.evaluate("(async () => bytesToB64(new Uint8Array(await projectPackage())))()")
                await cur.evaluate("(async b => { dirtyFile = false; await loadProjectFile(new File([b64ToBytes(b)], 'Again.anabasis')); })", pk)
                again = await cur.evaluate(SHAPE)
                if pkg:
                    await cur.evaluate("(async b => { dirtyFile = false; await loadProjectFile(new File([b64ToBytes(b)], 'Theirs.anabasis')); })", pkg)
                    theirs = await cur.evaluate(SHAPE)
                    if theirs != first: problems.append(f'{v}: its own .anabasis package opens differently from its .json')
            except Exception as e:
                problems.append(f'{v}: this version couldn’t open it ({str(e)[:150]})'); await ctx.close(); continue
            await ctx.close()
            tag_ = v.replace('.', '').replace('-', '')
            want = {'docs': len(old.get('docs', [])), 'notes': len(old.get('notes', [])), 'sources': len(old.get('sources', []))}
            have = {k: len(first[k]) for k in want}
            if have != want: problems.append(f'{v}: counts {want} became {have}')
            if not any(f'MARKDOC{tag_}' in t for _, t in first['docs']): problems.append(f'{v}: its marked words are missing from the document')
            if f'MARKNOTE{tag_}' not in first['notes']: problems.append(f'{v}: its marked note is missing')
            if f'MARKSRC{tag_}' not in first['sources']: problems.append(f'{v}: its marked source is missing')
            # the words of every document, as the old version saved them
            for od in old.get('docs', []):
                ot = norm(await_text(od.get('html', '')))
                match = next((norm(t) for title, t in first['docs'] if title == od.get('title')), None)
                if match is None: problems.append(f'{v}: document “{od.get("title")}” missing'); continue
                if ot != match:
                    i = next((k for k in range(min(len(ot), len(match))) if ot[k] != match[k]), min(len(ot), len(match)))
                    problems.append(f'{v}: words changed in “{od.get("title")}” at {i}: …{ot[max(0, i - 30):i + 30]!r} → …{match[max(0, i - 30):i + 30]!r}')
            if again != first: problems.append(f'{v}: saving as .anabasis and opening again changed something')
            print(f'  {v}: {have}', flush=True)
            if oerrs: print(f'    (errors in {v} itself: {oerrs[:2]})')
        await b.close()
    old_srv.close(); srv.close()
    rep.check(f'every release’s file opens here, and nothing is lost ({len(tags)} releases)', not problems, problems[:12])
    rep.check('no page errors in this version', not errs, errs[:3])
    return rep.save()


def await_text(h):  # the text an old document holds, read the way a browser would (tags out, entities decoded)
    import html as H
    h = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', h, flags=re.S | re.I)
    h = re.sub(r'<br\s*/?>', '', h, flags=re.I)
    return H.unescape(re.sub(r'<[^>]+>', '', h))

run(main)
