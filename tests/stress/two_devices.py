"""Stress: two devices. One project edited in two browsers and merged back and forth 50 times, through real
.anabasis packages: edits to different paragraphs, different sentences of one paragraph, the same sentence (kept
twice), new and deleted paragraphs, new notes. Passes when nothing is lost or garbled and the two copies end the
same.

Every edit writes a marker word (a12, b31...) that must survive: in the end each marker a device wrote is in both
copies, unless that device later deleted the paragraph it was in and the other copy never touched it."""
import asyncio, random, re
from playwright.async_api import async_playwright
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from common import args, Server, Report, launch, new_page, run

A = args()
ROUNDS = 10 if A.quick else 50
VOCAB = 'the army marched north through the hills of Armenia in deep snow and the guides led them by night past villages where the people hid their stores'.split()

SETUP = """(n => {
  const para = (c, i) => `<p>Chapter ${c} paragraph ${i}. The army marched north. The guides led them by night.</p>`;
  P.docs = []; for (let c = 1; c <= n; c++) P.docs.push(Object.assign(newDoc('Chapter ' + c, Array.from({ length: 12 }, (_, i) => para(c, i + 1)).join('')), { id: 'd' + c, order: c }));
  P.title = 'Two devices'; openDoc('d1', true); markDirty(); return P.id;
})"""

EDIT = """(([side, ops]) => {
  // each op: [doc, kind, para index, marker]; edits go in through the document's HTML, as typing does
  const done = [];
  for (const [d, kind, i, m] of ops) {
    const doc = P.docs.find(x => x.id === d); if (!doc) continue;
    const box = document.createElement('div'); box.innerHTML = doc.html;
    const ps = [...box.querySelectorAll('p')]; if (!ps.length) continue;
    const p = ps[i % ps.length];
    if (kind === 'word') { const s = p.textContent.split('. '); s[0] = s[0] + ' ' + m; p.textContent = s.join('. '); }
    else if (kind === 'sentence') { const s = p.textContent.split('. '); const k = Math.min(s.length - 1, 1 + (i % Math.max(1, s.length - 1))); s[k] = /^\\w+/.test(s[k] || '') ? s[k].replace(/^(\\w+)/, '$1 ' + m) : m + ' ' + (s[k] || ''); p.textContent = s.join('. '); }
    else if (kind === 'same') { const s = p.textContent.split('. '); s[s.length - 1] = s[s.length - 1].replace(/\\.$/, '') + ' ' + m + '.'; p.textContent = s.join('. '); }
    else if (kind === 'new') { const q = document.createElement('p'); q.textContent = `New paragraph ${m} by ${side}.`; p.after(q); }
    else if (kind === 'delete' && ps.length > 4) { done.push(['deleted', p.textContent]); p.remove(); continue; }
    done.push([box.innerHTML.includes(m) ? kind : 'missed', m]);
    doc.html = box.innerHTML; doc.modified = nowISO();
  }
  if (Math.random() < 0.3) P.notes.push(Object.assign(newNote(), { title: 'Note from ' + side, body: side + ' note' }));
  if (curDocId) openDoc(curDocId, true);
  markDirty(); return done;
})"""

PACK = "(async () => bytesToB64(new Uint8Array(await projectPackage())))()"
MERGE = """(async b => {
  const st = await Promise.race([mergeCopy(new File([b64ToBytes(b)], 'Other.anabasis')), new Promise(r => setTimeout(() => r('timeout'), 30000))]);
  return st === 'timeout' ? 'timeout' : 'ok';
})"""
TEXT = "(() => { syncEditor && syncEditor(); return P.docs.map(d => { const b = document.createElement('div'); b.innerHTML = d.html; return [...b.querySelectorAll('p,h1,h2,h3')].map(p => p.textContent.replace(/\\s+/g, ' ').trim()); }); })()"


async def main():
    rep = Report('two_devices', A.browser); srv = Server(A.port); errs = []
    rnd = random.Random(2026)
    async with async_playwright() as pw:
        b = await launch(pw, A.browser)
        ca, a = await new_page(b, srv.url, errs); cb, bb = await new_page(b, srv.url, errs)
        pid = await a.evaluate(SETUP + '(5)')
        pk = await a.evaluate(PACK)
        await bb.evaluate("(async b => { dirtyFile = false; await loadProjectFile(new File([b64ToBytes(b)], 'Two devices.anabasis')); })", pk)
        await bb.evaluate("() => { window.ask = async () => true; }")
        same = await bb.evaluate('P.id') == pid
        rep.check('the second device opens the same project', same)
        written = {'a': set(), 'b': set()}; deleted = {'a': [], 'b': []}; timeouts = 0; times = []; missed = []
        n = 0
        for r in range(ROUNDS):
            for side, pg in (('a', a), ('b', bb)):
                ops = []
                for _ in range(rnd.randint(1, 4)):
                    n += 1; m = f'{side}{n}'
                    kind = rnd.choices(['word', 'sentence', 'same', 'new', 'delete'], [4, 3, 2, 2, 1])[0]
                    ops.append([f'd{rnd.randint(1, 5)}', kind, rnd.randint(0, 11), m])
                done = await pg.evaluate(EDIT, [side, ops])
                if _os.environ.get('WATCH'): print(r, side, ops, done)
                for k, v in done:
                    if k == 'missed': missed.append(v)
                    elif k == 'deleted': deleted[side].append(v)
                    else: written[side].add(v)
            # who sends to whom this round: a → b, b → a, or both ways
            way = rnd.choice(['ab', 'ba', 'both'])
            pairs = [(a, bb)] if way == 'ab' else [(bb, a)] if way == 'ba' else [(a, bb), (bb, a)]
            for src, dst in pairs:
                t0 = asyncio.get_event_loop().time()
                st = await dst.evaluate(MERGE, await src.evaluate(PACK))
                times.append(asyncio.get_event_loop().time() - t0); timeouts += st == 'timeout'
            if _os.environ.get('WATCH'):
                w = _os.environ['WATCH']
                for nm, pg in (('A', a), ('B', bb)):
                    t = await pg.evaluate(TEXT); print('   ', r, way, nm, [p for d in t for p in d if w in p or 'paragraph 7' in p and False])
        # end: both ways, twice, so each has the other's last word
        for _ in range(2):
            await bb.evaluate(MERGE, await a.evaluate(PACK)); await a.evaluate(MERGE, await bb.evaluate(PACK))
        ta, tb = await a.evaluate(TEXT), await bb.evaluate(TEXT)
        rep.metric('merges', len(times)); rep.metric('slowest merge (s)', round(max(times), 2)); rep.metric('average merge (s)', round(sum(times) / len(times), 2))
        rep.check('every edit landed where it was made (the test itself)', not missed, missed[:10])
        rep.check(f'{len(times)} merges, none stuck', timeouts == 0, timeouts)
        rep.check('the two copies end the same', ta == tb, next(((i, x, y) for i, (x, y) in enumerate(zip(ta, tb)) if x != y), None))
        alltext = ' '.join(' '.join(d) for d in ta)
        words = set(re.findall(r'\b[ab]\d+\b', alltext))
        lost = sorted(m for side in 'ab' for m in written[side] if m not in words)
        # a marker can go only with a paragraph one side deleted
        gone_ok = [m for m in lost if any(m in t for side in 'ab' for t in deleted[side])]
        really_lost = [m for m in lost if m not in gone_ok]
        rep.metric('edits', sum(len(v) for v in written.values())); rep.metric('paragraph deletions', sum(len(v) for v in deleted.values()))
        rep.check('no edit lost', not really_lost, really_lost[:20])
        known = set(VOCAB) | {'Chapter', 'paragraph', 'The', 'New', 'by', 'a', 'b', 'army', 'marched', 'north', 'guides', 'led', 'them', 'night'}
        odd = set()
        for d in ta:
            for p in d:
                for w in re.findall(r"[A-Za-z]+\d*", p):
                    if not (w in known or re.fullmatch(r'[ab]\d+', w) or w.isdigit()): odd.add(w)
        rep.check('no garbled words', not odd, sorted(odd)[:20])
        notes = await a.evaluate("P.notes.length"), await bb.evaluate("P.notes.length")
        rep.check('notes from both devices on both', notes[0] == notes[1], notes)
        rep.check('no page errors', not errs, errs[:3])
        await b.close()
    srv.close()
    return rep.save()

run(main)
