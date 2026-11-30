"""Stress: offline and back. The network drops, hangs and comes back while Anabasis looks things up: a source by
DOI, ISBN and web address, retraction checks against Crossref, and link checks against the Internet Archive.
Passes when nothing hangs (every lookup ends, a dead connection within 20 seconds), every message is plain (no
"Failed to fetch"), what an earlier check found isn't lost to a failed one, the project is otherwise unchanged,
and everything works again when the network returns.

The network is played by the test: every request to the outside is answered (or not) by a route in the browser,
so nothing leaves the machine."""
import urllib.parse
import asyncio, json, time
from playwright.async_api import async_playwright
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from common import args, Server, Report, launch, new_page, run

A = args()
MODE = {'m': 'up'}
CSL = {'type': 'article-journal', 'title': 'The retreat of the Ten Thousand', 'author': [{'family': 'Lee', 'given': 'Chen'}], 'issued': {'date-parts': [[2019]]}, 'DOI': '10.1000/xyz'}
OL = {'ISBN:9780140441758': {'title': 'The Persian Expedition', 'authors': [{'name': 'Xenophon'}], 'publish_date': '1972', 'publishers': [{'name': 'Penguin'}]}}
CITOID = [{'itemType': 'webpage', 'title': 'The march to the sea', 'url': 'https://example.org/march', 'accessDate': '2026-11-30'}]
WAYBACK = {'archived_snapshots': {'closest': {'available': True, 'url': 'http://web.archive.org/web/20251111000000/https://example.org/a', 'timestamp': '20251111000000', 'status': '200'}}}
XREF = {'message': {'DOI': '10.1000/xyz', 'updated-by': [{'type': 'retraction', 'DOI': '10.1000/ret', 'updated': {'date-parts': [[2024, 1, 2]]}}]}}


async def route(r):
    m, u = MODE['m'], r.request.url
    if m == 'down': return await r.abort('internetdisconnected')
    if m == 'hang': return  # never answered
    if m == 'flaky' and hash(u + str(time.time())) % 2: return await r.abort('connectionreset')
    if m == 'slow': await asyncio.sleep(4)
    host = urllib.parse.urlsplit(u).hostname or ''
    on = lambda d: host == d or host.endswith('.' + d)
    body = (CSL if on('doi.org') else OL if on('openlibrary.org') else CITOID if on('wikipedia.org')
            else WAYBACK if on('archive.org') else XREF if on('crossref.org') else {})
    await r.fulfill(status=200, content_type='application/json', body=json.dumps(body))


LOOKUPS = {  # name → what runs it in the page; each returns 'ok', or the message a person would see
    'DOI': "lookupId('10.1000/xyz').then(() => 'ok', e => e.message)",
    'ISBN': "lookupId('9780140441758').then(() => 'ok', e => e.message)",
    'web address': "citoid('https://example.org/march').then(() => 'ok', e => e.message)",
    'retraction check': "crossrefNotices('10.1000/xyz').then(() => 'ok', e => e.message)",
    'link check': "waybackLookup('https://example.org/a').then(() => 'ok', e => e.message)",
}
TECH = ('Failed to fetch', 'NetworkError', 'TypeError', 'AbortError', 'Load failed', 'signal is aborted')


async def main():
    rep = Report('offline', A.browser); srv = Server(A.port); errs = []
    async with async_playwright() as pw:
        b = await launch(pw, A.browser)
        ctx, pg = await new_page(b, srv.url, errs)
        await ctx.route(lambda u: not u.startswith('http://localhost'), route)
        # a project with web and DOI sources, checked once while the network is up
        await pg.evaluate("""() => {
          P.sources = P.sources.concat(Array.from({ length: 12 }, (_, i) => ({ id: 's' + i, created: nowISO(), csl: i % 2 ? { type: 'webpage', title: 'Page ' + i, URL: 'https://example.org/a' + i } : { type: 'article-journal', title: 'Article ' + i, DOI: '10.1000/x' + i } })));
          P.sources = normalize(P).sources; markDirty(); renderAll(); }""")
        await pg.wait_for_timeout(2500)
        # citations formatted first, both times (a slower browser may still be formatting them after the book opens)
        before = await pg.evaluate("() => { renderRefs(true); syncEditor(); return JSON.stringify(P.docs.map(d => d.html)) + JSON.stringify(P.notes); }")

        async def run_all(mode, limit):
            MODE['m'] = mode; out = {}
            async def one(k, js):
                t0 = time.time()
                try: v = await asyncio.wait_for(pg.evaluate(js), limit)
                except asyncio.TimeoutError: v = 'HUNG'
                out[k] = (v, round(time.time() - t0, 1))
            await asyncio.gather(*(one(k, js) for k, js in LOOKUPS.items()))
            return out

        r = await run_all('up', 15)
        rep.check('with the network up, every lookup works', all(v == 'ok' for v, _ in r.values()), r)
        # the checks that keep results: run both batches once, up
        async def batch(btn, busy):
            await pg.evaluate(f"() => {{ $('#{btn}').disabled = false; $('#{btn}').click(); }}")
            await pg.wait_for_function(f"() => !{busy}", timeout=120000)
        await pg.evaluate("openRetractions()"); await batch('rcRun', 'rcBusy'); await pg.evaluate("$('#rcDlg').close()")
        await pg.evaluate("openLinks()"); await batch('lkRun', 'lkBusy'); await pg.evaluate("$('#lkDlg').close()")
        found = await pg.evaluate("() => ({ rc: P.sources.filter(s => rcWorst(s)).length, lc: P.sources.filter(s => s.lc && s.lc.ts).length })")
        rep.check('the first checks find the retractions and the saved copies', found['rc'] >= 6 and found['lc'] >= 6, found)

        r = await run_all('down', 15)
        rep.check('network down: every lookup ends at once', all(v != 'HUNG' and t < 5 for v, t in r.values()), r)
        rep.check('…with a plain message', all(v != 'ok' and not any(x in v for x in TECH) for v, _ in r.values()), r)
        r = await run_all('hang', 40)
        rep.check('network hanging: every lookup gives up within 20 seconds or so', all(v != 'HUNG' and t <= 25 for v, t in r.values()), r)
        rep.check('…with a plain message', all(v != 'ok' and not any(x in v for x in TECH) for v, _ in r.values()), r)
        # the batch checks while the network is down: what they found before is kept
        MODE['m'] = 'down'
        await pg.evaluate("openRetractions()"); await batch('rcRun', 'rcBusy'); await pg.evaluate("$('#rcDlg').close()")
        await pg.evaluate("openLinks()"); await batch('lkRun', 'lkBusy'); await pg.evaluate("$('#lkDlg').close()")
        kept = await pg.evaluate("() => ({ rc: P.sources.filter(s => rcWorst(s)).length, lc: P.sources.filter(s => s.lc && s.lc.ts).length })")
        rep.check('a failed check keeps what the last one found (retractions and saved copies)', kept == found, kept)
        r = await run_all('flaky', 60)
        rep.check('a flaky network: nothing hangs', all(v != 'HUNG' for v, _ in r.values()), r)
        r = await run_all('slow', 30)
        rep.check('a slow network: lookups wait and work', all(v == 'ok' for v, _ in r.values()), r)
        r = await run_all('up', 15)
        rep.check('back online: everything works again', all(v == 'ok' for v, _ in r.values()), r)
        after = await pg.evaluate("() => { renderRefs(true); syncEditor(); return JSON.stringify(P.docs.map(d => d.html)) + JSON.stringify(P.notes); }")
        if before != after:
            import difflib
            print(''.join(list(difflib.unified_diff(before.split('<'), after.split('<'), n=0))[:20])[:1500])
        rep.check('the writing and notes are untouched throughout', before == after)
        rep.check('no page errors', not errs, errs[:3])
        await b.close()
    srv.close()
    return rep.save()

run(main)
