"""3.0 visuals: the slope chart (rises and falls, labels kept apart, the check's note, a tile kind), datasets built from
the project (words, citations, days, sources, notes; read-only; a dashboard of the project), timelines with groups and
eras (BCE ranges, era names kept apart, starting by hand, adding and removing rows), maps with free text, dragged labels
with leader lines, a north arrow and a scale bar that can't overlap itself, and hostile figure settings from a file."""
import asyncio
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from playwright.async_api import async_playwright

PREFS = "localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '9.9.9', autoBackup: false, instNever: true }))"
SLOPE = "Country, 2014, 2024\\nPoland, 1.9, 4.1\\nGermany, 1.2, 2.1\\nFrance, 1.8, 2.1\\nItaly, 1.1, 1.5\\nTurkey, 1.4, 1.3"


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1360, 'height': 860}); await ctx.add_init_script(PREFS)
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200])); await pg.goto(URL); await pg.wait_for_timeout(1000)

        # ---- slope chart
        r = await pg.evaluate("""() => { const spec = { kind: 'slope', data: '%s', fmt: 'd1', aspect: 'wide' }, out = vizSVG(spec), t = document.createElement('template'); t.innerHTML = out.svg;
          const svg = t.content.querySelector('svg'), lines = [...svg.querySelectorAll('line')].filter(l => l.getAttribute('stroke-width') && +l.getAttribute('stroke-width') >= 2);
          const right = [...svg.querySelectorAll('text')].filter(x => x.getAttribute('text-anchor') === 'start').map(x => +x.getAttribute('y')).sort((a, b) => a - b);
          return { n: lines.length, cols: [...new Set(lines.map(l => l.getAttribute('stroke')))], gap: Math.min(...right.slice(1).map((y, i) => y - right[i])), note: vizCheck(spec).note || '', opt: !!document.querySelector('#chType option[value=slope]'), tile: normTile({ type: 'chart', kind: 'slope' }).kind }; }""" % SLOPE)
        check('a slope chart draws a line per row, rises and falls in two colors', r['n'] == 5 and len(r['cols']) == 2, r)
        check('…its end labels stay at least 15px apart, even for near ties', r['gap'] >= 15, r)
        check('…the check says how many rose and fell, and it is a chart choice and a tile kind', '4 rose' in r['note'] and '1 fell' in r['note'] and r['opt'] and r['tile'] == 'slope', r)

        # ---- datasets from this project, and a dashboard of it
        await pg.evaluate("""() => { const d = curDoc(); d.title = 'Chapter 1'; editor.innerHTML = '<p>' + 'word '.repeat(300) + '</p>'; onEdit(); syncEditor(); addDoc(newDoc('Chapter <i class="pwn">2</i>', '<p>' + 'word '.repeat(120) + '</p>'));
          P.stats.days[todayKey()] = { a: 450, n: 1 }; }""")
        r = await pg.evaluate("""() => { const w = dsById('proj:words'), d = dsById('proj:days'), s = dsById('proj:srctype'), n = dsById('proj:notekind');
          return { w: w && w.rows.map(x => x.slice(0, 2)), live: !!(w && w.live), days: d && d.rows.length, today: d && d.rows[d.rows.length - 1][1], s: !!s, n: !!n, bogus: dsById('proj:nope') || null, cols: w && w.cols }; }""")
        check('“words by chapter” comes from the documents as they are', r['w'] and r['w'][0][0] == 'Chapter 1' and int(r['w'][0][1]) == 300 and int(r['w'][1][1]) == 120 and r['live'], r)
        check('…and the last 90 days, sources by type, notes by kind; an unknown name gives nothing', r['days'] == 90 and int(r['today']) == 450 and r['s'] and r['n'] and r['bogus'] is None, r)
        await pg.evaluate("() => openDesk('data')"); await pg.wait_for_timeout(400)
        r = await pg.evaluate("() => ({ list: document.querySelector('#deskBody').textContent.includes('From this project'), btn: [...document.querySelectorAll('#deskBody button')].some(x => x.textContent === 'Dashboard of this project') })")
        check('the data side panel lists them under “From this project”, with a dashboard button', r['list'] and r['btn'], r)
        await pg.evaluate("() => [...document.querySelectorAll('#deskBody button')].find(x => x.textContent === 'Dashboard of this project').click()"); await pg.wait_for_timeout(1500)
        r = await pg.evaluate("""() => { const db = (P.dashboards || []).slice(-1)[0]; return { tiles: db && db.tiles.length, kinds: db && db.tiles.map(t => t.type).join(','), ds: db && db.tiles.filter(t => t.ds).every(t => /^proj:/.test(t.ds)), shown: document.querySelectorAll('#dbGrid .db-tile').length, html: !document.querySelector('#dbGrid') || !!document.querySelector('#dbGrid .pwn, #deskBody .pwn') }; }""")
        check('“Dashboard of this project” makes stat and chart tiles that all read the project', r['tiles'] == 10 and 'stat' in r['kinds'] and 'chart' in r['kinds'] and r['ds'] and r['shown'] == 10, r)
        check('…and a chapter title with markup in it is shown as text', not r['html'], r)
        r = await pg.evaluate("() => { const h = dataSetView(dsById('proj:words')); return { edit: /contenteditable|data-cell|<input/.test(h), tools: document.querySelector('#deskTools').textContent }; }")
        check('a project dataset is shown read-only, with only “Insert as table”', not r['edit'] and 'Insert as table' in r['tools'], r)

        # ---- timelines: BCE ranges, groups, eras
        r = await pg.evaluate("""() => { const k = s => { const r = dateRangeKeys(s); return r && [Math.round(keyYear(r[0])), r[1] === null ? null : Math.round(keyYear(r[1]))]; };
          return [k('431–404 BCE'), k('401 BCE'), k('50 BCE – 20 CE'), k('1914–1918'), k('44 BC to 14 AD')]; }""")
        check('date ranges: “431–404 BCE” is BCE at both ends; mixed BCE–CE and plain ranges are right', r == [[-431, -404], [-401, None], [-50, 20], [1914, 1918], [-44, 14]], r)
        r = await pg.evaluate("""() => { const out = timelineSVG({ w: 960, events: [{ date: '401 BCE', label: 'Cunaxa', lane: 'Battles' }, { date: '400 BCE', label: 'The generals seized', lane: 'Politics' }, { date: '399 BCE', label: 'Socrates', lane: 'Politics' }, { date: '404 BCE', label: 'Athens surrenders' }],
            eras: [{ date: '431–404 BCE', label: 'Peloponnesian War' }, { date: '403–401 BCE', label: 'The Thirty and after' }, { date: '401–399 BCE', label: 'The Anabasis' }, { date: '', label: 'no date' }] });
          const t = document.createElement('template'); t.innerHTML = out.svg; const svg = t.content.querySelector('svg'), txt = [...svg.querySelectorAll('text')].map(x => x.textContent);
          const eraT = [...svg.querySelectorAll('text')].filter(x => ['Peloponnesian War', 'The Thirty and after', 'The Anabasis'].includes(x.textContent)).map(x => [+x.getAttribute('x'), +x.getAttribute('y'), x.textContent.length * 3.4 + 4]);
          let clash = false; eraT.forEach((a, i) => eraT.forEach((c, j) => { if (i < j && a[1] === c[1] && Math.abs(a[0] - c[0]) < a[2] + c[2]) clash = true; }));
          const ticks = txt.filter(x => /^\\d+( BCE)?$/.test(x));
          return { legend: ['Battles', 'Politics'].every(x => txt.includes(x)), eras: eraT.length, clash, noDate: txt.includes('no date'), ticks, gray: svg.innerHTML.includes('#8a8f98') }; }""")
        check('a timeline colors events by group, with a key, and ungrouped ones gray', r['legend'] and r['gray'], r)
        check('…eras shade their span; names that would collide go to a second row; an era with no date is left out', r['eras'] == 3 and not r['clash'] and not r['noDate'], r)
        check('…and the axis stays in BCE', all(t.endswith('BCE') for t in r['ticks'] if t != '0') and r['ticks'], r['ticks'])
        await pg.evaluate("() => { P.notes.forEach(n => n.date = ''); specTarget = null; openTimelineFig(); }"); await pg.wait_for_timeout(300)
        r = await pg.evaluate("() => ({ open: $('#tfDlg').open, rows: document.querySelectorAll('#tfList .tf-ev').length, lane: !!document.querySelector('#tfList .tf-lane') })")
        check('with no dated notes, the timeline opens with one empty event to fill in', r['open'] and r['rows'] == 1 and r['lane'], r)
        await pg.click('#tfAddEv'); await pg.click('#tfAddEra'); await pg.wait_for_timeout(200)
        await pg.evaluate("""() => { const set = (sel, v) => { const el = document.querySelector(sel); el.value = v; el.dispatchEvent(new Event('input', { bubbles: true })); };
          set('#tfList [data-i="0"][data-f=date]', '401 BCE'); set('#tfList [data-i="0"][data-f=label]', 'Cunaxa'); set('#tfList [data-i="0"][data-f=lane]', 'Battles');
          set('#tfEras [data-e="0"][data-f=date]', '401–399 BCE'); set('#tfEras [data-e="0"][data-f=label]', 'The Anabasis'); }"""); await pg.wait_for_timeout(500)
        r = await pg.evaluate("() => ({ ev: tfSpec.events.length, era: tfSpec.eras.length, lane: tfSpec.events[0].lane, prev: document.querySelector('#tfStage').textContent.includes('The Anabasis') })")
        check('adding an event and an era adds rows; what you type shows in the preview', r['ev'] == 2 and r['era'] == 1 and r['lane'] == 'Battles' and r['prev'], r)
        await pg.click('#tfList [data-tfdel="1"]'); await pg.click('#tfEras [data-tfera="0"]'); await pg.wait_for_timeout(200)
        r = await pg.evaluate("() => [tfSpec.events.length, tfSpec.eras.length]")
        check('× removes an event or an era', r == [1, 0], r)
        await pg.click('#tfCancel')

        # ---- maps: free text, dragged labels, north arrow, scale bar
        r = await pg.evaluate("""() => { const m = blankMap(); m.view = { center: [40, 41], scale: 2200 }; m.north = true;
          m.markers = [{ id: 'mk1', lon: 39.72, lat: 41.0, label: 'Trapezus', sym: 'star', key: '', pos: 'r', ldx: 40, ldy: -40 }, { id: 'mk2', lon: 44.5, lat: 40.2, label: 'Erevan', sym: 'dot', key: '', pos: 'l' }];
          m.texts = [{ id: 't1', lon: 36, lat: 43, text: 'Black Sea', style: 'sea' }, { id: 't2', lon: 38.5, lat: 40.1, text: 'The route\\nnorth\\n<b>3</b>\\nfour', style: 'note' }, { id: 't3', lon: 42.5, lat: 39.4, text: 'Armenia', style: 'nope' }];
          const out = mapSVG(m), t = document.createElement('template'); t.innerHTML = out.svg; const svg = t.content.querySelector('svg');
          const tx = id => svg.querySelector(`text[data-item="${id}"]`), lab = svg.querySelector('[data-lab="mk1"]');
          const scale = [...svg.querySelectorAll('text')].filter(x => /km/.test(x.textContent) || x.textContent === '0');
          return { sea: tx('t1') && tx('t1').getAttribute('font-style'), lines: tx('t2') && tx('t2').querySelectorAll('tspan').length, b: !!(tx('t2') && tx('t2').querySelector('b')), raw: tx('t2') && tx('t2').textContent, upper: tx('t3') && tx('t3').textContent,
            leader: [...svg.querySelectorAll('line')].some(l => Math.abs(+l.getAttribute('x2') - +l.getAttribute('x1') - 40) < 1), lab: lab && lab.getAttribute('text-anchor'), erevan: svg.querySelector('[data-lab="mk2"]').getAttribute('text-anchor'),
            north: !!svg.querySelector('[aria-label=North]'), scale: scale.map(x => [x.textContent, +x.getAttribute('x'), x.getAttribute('text-anchor')]) }; }""")
        check('text on a map: a sea in italics, at most three lines, markup shown as text, an unknown style as a region', r['sea'] == 'italic' and r['lines'] == 3 and not r['b'] and '<b>3</b>' in r['raw'] and 'four' not in r['raw'] and r['upper'] == 'ARMENIA', r)
        check('a dragged label sits where it was put, with a leader line; others keep their side', r['leader'] and r['lab'] == 'middle' and r['erevan'] == 'end', r)
        check('a north arrow when chosen', r['north'], r)
        sc = r['scale']
        if len(sc) == 2:
            zero = [x for x in sc if x[0] == '0'][0]; km = [x for x in sc if x[0] != '0'][0]
            fine = km[1] - len(km[0]) * 5.6 > zero[1] + 8
        else:
            fine = len(sc) == 1 and 'km' in sc[0][0]
        check('the scale bar\'s “0” and its distance never overlap', fine, sc)

        # the map editor: the text tool, its style list, moving a label, choosing a side again
        await pg.evaluate("() => { specTarget = null; openMap(); }"); await pg.wait_for_timeout(1500)
        await pg.click('#mpTools [data-m=text]'); box = await pg.locator('#mpStage svg').bounding_box()
        await pg.mouse.click(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2); await pg.wait_for_timeout(300)
        await pg.fill('#askInput', 'Steppe'); await pg.click('#askOk'); await pg.wait_for_timeout(500)
        r = await pg.evaluate("() => ({ texts: (MP.texts || []).map(t => t.text), opt: [...document.querySelectorAll('#mpSide select[data-f=style] option')].map(o => o.value), drawn: !!document.querySelector('#mpStage text[data-item]') })")
        check('the Text tool asks for the words and puts them where you clicked, with a style to choose', r['texts'] == ['Steppe'] and 'sea' in r['opt'] and 'note' in r['opt'] and r['drawn'], r)
        await pg.evaluate("() => { MP.markers.push({ id: 'mkA', lon: MP.view.center[0], lat: MP.view.center[1], label: 'Here', sym: 'dot', key: '', pos: 'r', ldx: 30, ldy: 30 }); mpRender(); mpPanel(); }"); await pg.wait_for_timeout(300)
        await pg.evaluate("() => { const s = document.querySelector('#mpSide [data-id=mkA] [data-f=pos]'); if (s) { s.value = 'l'; s.dispatchEvent(new Event('input', { bubbles: true })); s.dispatchEvent(new Event('change', { bubbles: true })); } }"); await pg.wait_for_timeout(300)
        r = await pg.evaluate("() => { const m = MP.markers.find(x => x.id === 'mkA'); return [m.pos, 'ldx' in m]; }")
        check('choosing a side for a moved label puts it back beside its marker', r == ['l', False], r)
        await pg.click('#mpCancel')

        # ---- hostile figure settings, as a crafted project file would hold them
        r = await pg.evaluate("""() => { window.PWN = 0; const bad = 'x"><img src=x onerror="PWN=1">', PNG = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==';
          const p = normalize({ title: 'T', docs: [{ id: 'd1', title: 'D', html: '<figure><img data-asset="a1"></figure><figure><img data-asset="a2"></figure>' }], notes: [], sources: [], assets: { a1: { type: 'map', data: PNG, spec: { type: 'map', w: 960, h: 600, view: { center: ['x', 1], scale: 'big' }, keys: [], countries: { '<x>': 'k1', Spain: 5 },
              markers: [{ id: bad, lon: 10, lat: 50, label: '<img src=x onerror=PWN=2>', sym: 'evil', pos: 'zz', ldx: 'a', ldy: 3 }, { id: 'ok', lon: 'NaN', lat: 50 }], routes: [{ id: bad, pts: [[1, 2], ['a', 3]] }], areas: 'no',
              texts: [{ id: bad, lon: 12, lat: 48, text: { toString: 1 }, style: '__proto__' }, { id: 't2', lon: 12, lat: 46, text: '<script>PWN=3</script>'.repeat(20), style: 'sea' }], north: 'yes' } },
            a2: { type: 'timeline', data: PNG, spec: { type: 'timeline', events: [{ id: bad, date: 1, label: '<img src=x onerror=PWN=4>', lane: { a: 1 } }, 'junk'], eras: [{ date: '1–2', label: 'x'.repeat(500) }, ...Array(30).fill({ date: '1', label: 'e' })] } } } });
          return { id: p.assets.a1.spec.markers[0].id, specs: [p.assets.a1.spec, p.assets.a2.spec] }; }""")
        check('loading a project already strips quotes and brackets from figure ids', '"' not in r['id'] and '<' not in r['id'], r['id'])
        await pg.evaluate("(s) => { openSpecEditor(s, null); }", r['specs'][0]); await pg.wait_for_timeout(1500)
        r2 = await pg.evaluate("""() => ({ open: $('#mpDlg').open, pwn: window.PWN, imgs: document.querySelectorAll('#mpStage img, #mpSide img').length, ids: MP.markers.map(m => m.id).concat((MP.texts || []).map(t => t.id)).every(x => /^[\\w-]{1,40}$/.test(x)),
            n: MP.markers.length, sym: MP.markers[0].sym, pos: MP.markers[0].pos, ldx: 'ldx' in MP.markers[0], style: MP.texts.map(t => t.style), tlen: Math.max(...MP.texts.map(t => t.text.length)), pts: MP.routes[0].pts.length, areas: Array.isArray(MP.areas), north: MP.north, view: MP.view.center, cty: Object.keys(MP.countries) })""")
        check('a hostile map spec opens safely: nothing runs, ids are plain, bad markers dropped', r2['open'] and r2['pwn'] == 0 and r2['imgs'] == 0 and r2['ids'] and r2['n'] == 1, r2)
        check('…unknown symbols, sides, styles and offsets fall back; text is capped; bad points dropped', r2['sym'] == 'dot' and r2['pos'] == 'r' and not r2['ldx'] and r2['style'] == ['place', 'sea'] and r2['tlen'] <= 120 and r2['pts'] == 1 and r2['areas'] and r2['north'] is False and r2['view'] == [33, 48] and r2['cty'] == [], r2)
        await pg.click('#mpCancel')
        await pg.evaluate("(s) => { openSpecEditor(s, null); }", r['specs'][1]); await pg.wait_for_timeout(600)
        r2 = await pg.evaluate("() => ({ open: $('#tfDlg').open, pwn: window.PWN, imgs: document.querySelectorAll('#tfStage img, #tfList img').length, ev: tfSpec.events.length, lane: tfSpec.events[0].lane, date: tfSpec.events[0].date, eras: tfSpec.eras.length, elen: tfSpec.eras[0].label.length })")
        check('a hostile timeline spec opens safely: nothing runs, junk dropped, eras capped at 12 and their names at 60', r2['open'] and r2['pwn'] == 0 and r2['imgs'] == 0 and r2['ev'] == 1 and r2['lane'] == '' and r2['date'] == '1' and r2['eras'] == 12 and r2['elen'] == 60, r2)
        await pg.click('#tfCancel'); await pg.wait_for_timeout(300)
        check('nothing from the hostile settings ran', await pg.evaluate("window.PWN") == 0)
        await b.close()
    check('no page errors', not errs, errs)
    print('ALL PASS' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    raise SystemExit(0 if asyncio.run(main()) else 1)
