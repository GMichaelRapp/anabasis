"""Stress: a marathon session. Eight hours of writing, editing and saving, sped up: 600 rounds, each standing for
about 48 seconds of work (the clock Anabasis reads is moved on to match, so its half-hourly backups, reminders and
writing record all happen). Each round types a sentence, sometimes adds a paragraph, a note, a citation or a
source, deletes a paragraph, moves to another chapter, and every tenth round saves the project. Passes when memory
stays level (the last hour within 30% of the second), nothing slows down (the last hour's rounds no slower than
1.5 times the second hour's), and nothing is lost: every sentence typed is in the project and in its saved file."""
import asyncio, random, re, statistics, time
from playwright.async_api import async_playwright
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from common import args, Server, Report, launch, new_page, run

A = args()
ROUNDS = 60 if A.quick else 600
CLOCK = """(() => { const real = Date.now.bind(Date); window.__skew = 0; Date.now = () => real() + window.__skew; })()"""
SETUP = """(() => {
  const w = 'the army marched north through the hills of Armenia in deep snow while the guides led them by night'.split(' ');
  const para = (c, i) => '<p>' + Array.from({ length: 90 }, (_, k) => w[(c * 5 + i + k) % w.length]).join(' ') + '.</p>';
  P.docs = []; for (let c = 1; c <= 12; c++) P.docs.push(Object.assign(newDoc('Chapter ' + c, Array.from({ length: 80 }, (_, i) => para(c, i)).join('')), { id: 'c' + c, order: c }));
  P.title = 'Marathon'; openDoc('c1', true); markDirty();
})()"""


async def main():
    rep = Report('marathon', A.browser); srv = Server(A.port); errs = []; rnd = random.Random(8)
    async with async_playwright() as pw:
        b = await launch(pw, A.browser)
        ctx, pg = await new_page(b, srv.url, errs)
        await pg.evaluate(CLOCK); await pg.evaluate(SETUP); await pg.wait_for_timeout(1500)
        mem = "performance.memory ? performance.memory.usedJSHeapSize / 1e6 : 0"
        typed, times, mems = [], [], []
        for r in range(ROUNDS):
            t0 = time.time()
            if r % 25 == 0:  # another chapter now and then
                await pg.evaluate(f"openDoc('c{1 + (r // 25) % 12}')")
            # type a sentence at the end of a paragraph, as a person does
            mk = f'q{r}x'
            await pg.evaluate("""(() => { const ps = editor.querySelectorAll('p'); const p = ps[Math.floor(ps.length * 0.6)]; const rg = document.createRange(); rg.selectNodeContents(p); rg.collapse(false); editor.focus(); getSelection().removeAllRanges(); getSelection().addRange(rg); })()""")
            await pg.keyboard.type(f' Then {mk} the column turned east.', delay=8)
            typed.append(mk)
            k = rnd.random()
            if k < 0.15: await pg.keyboard.press('Enter'); await pg.keyboard.type(f'A new paragraph, {mk}b.', delay=8); typed.append(mk + 'b')
            elif k < 0.22: await pg.evaluate("() => { const n = newNote(); n.title = 'Note ' + Date.now(); n.body = 'From the march.'; P.notes.push(n); markDirty(); renderNoteList(); }")
            elif k < 0.27: await pg.evaluate("() => { const s = { id: uid('s'), created: nowISO(), csl: { type: 'book', title: 'Book ' + Math.random().toString(36).slice(2, 7), author: [{ family: 'Ortiz', given: 'Sam' }], issued: { 'date-parts': [[1990]] } } }; P.sources.push(s); P.sources = normalize(P).sources; markDirty(); renderSourceList(); }")
            elif k < 0.32: await pg.evaluate("() => { if (!P.sources.length) return; editor.focus(); saveSelectionNow(); insertHTMLAtCursor(citeHTML([{ id: P.sources[P.sources.length - 1].id, locator: '12', label: 'page' }])); markDirty(); }")
            elif k < 0.36: await pg.evaluate("() => { const ps = [...editor.querySelectorAll('p')].filter(p => !/q\\d+x/.test(p.textContent)); if (ps.length > 20) { ps[3].remove(); editor.dispatchEvent(new Event('input', { bubbles: true })); } }")
            await pg.evaluate("window.__skew += 48000")  # 48 seconds of the session have passed
            await pg.wait_for_timeout(120)
            if r % 10 == 9: await pg.evaluate("(async () => { await persistLocal(); await projectPackage(); })()")
            times.append(time.time() - t0)
            if r % 10 == 0:
                await pg.evaluate("(async () => { if (window.gc) gc(); await new Promise(r => setTimeout(r, 50)); })()")
                mems.append(await pg.evaluate(mem))
        # everything typed is there, and in a saved package
        r = await pg.evaluate("""(async () => {
          syncEditor(); const all = P.docs.map(d => d.html).join(' ');
          const pk = await packageOpen(new Uint8Array(await projectPackage())); const saved = JSON.parse(pk.text).docs.map(d => d.html).join(' ');
          return { all, saved };
        })()""")
        lost = [m for m in typed if m not in r['all']]
        lost_saved = [m for m in typed if m not in r['saved']]
        hour = max(1, ROUNDS // 8)
        t2, t8 = statistics.median(times[hour:2 * hour]), statistics.median(times[-hour:])
        m2 = statistics.mean(mems[len(mems) // 8: len(mems) // 4] or mems[:1]); m8 = statistics.mean(mems[-max(1, len(mems) // 8):])
        rep.metric('rounds', ROUNDS); rep.metric('round, second hour (s)', round(t2, 2)); rep.metric('round, last hour (s)', round(t8, 2))
        if m2: rep.metric('memory, second hour (MB)', round(m2)); rep.metric('memory, last hour (MB)', round(m8))
        backups = await pg.evaluate("bkList().then(l => l.length)")
        rep.metric('automatic backups taken', backups)
        rep.check('nothing slows down', t8 <= t2 * 1.5 + 0.05, (t2, t8))
        if m2: rep.check('memory stays level', m8 <= m2 * 1.3 + 20, (round(m2), round(m8)))
        rep.check('every sentence typed is in the project', not lost, lost[:10])
        rep.check('…and in the saved file', not lost_saved, lost_saved[:10])
        rep.check('the half-hourly backups were taken', backups >= min(12, ROUNDS * 48 // 1800 - 1), backups)
        rep.check('no page errors', not errs, errs[:3])
        await b.close()
    srv.close()
    return rep.save()

run(main)
