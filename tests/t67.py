"""3.0 alpha, templates and matter: paper details (affiliation, author note, funding, conflicts, running head) in the
title block and in HTML, Markdown, Word and PDF; the parts library (front, inside a chapter, back, papers, reports);
screenplays (elements, Tab and Enter, scene headings typed, capitals on export, Word margins, Fountain out and in);
script cues; the new kinds of project; and hostile input kept as text."""
import asyncio, json, re, sys, zipfile
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL, OUT
from playwright.async_api import async_playwright

FOUNTAIN = """Title: The Long Retreat
Credit: Written by
Author: Dana Whitfield
Draft date: November 2026

FADE IN:

EXT. MOUNTAIN PASS - DAWN

Snow. A column of soldiers climbs toward the ridge. **Silence.**

XENOPHON
(quietly)
Keep them moving.

LYKIOS
What's that noise, up ahead?

[[A note for the writer, not the page.]]

/* A boneyard scene,
cut for now. */

.THE RIDGE

They reach the top. The SEA below.

CUT TO:

# Act two

= The sea at last

> THE END <
"""


async def main():
    ok = True
    def check(name, cond, extra=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else ''); ok = ok and bool(cond)
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1440, 'height': 900}, accept_downloads=True)
        await ctx.add_init_script("delete window.showSaveFilePicker; delete window.showOpenFilePicker; localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '99.0.0' }))")
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        await pg.goto(URL); await pg.wait_for_timeout(1500)

        # ---- paper details
        await pg.click('#btnPageSetup'); await pg.wait_for_timeout(150); await pg.click('#suPaperBtn'); await pg.wait_for_timeout(150)
        check('Page setup opens Paper details with every field', await pg.evaluate("$$('#paperFields input, #paperFields textarea').length") == 7)
        await pg.fill('#pp-affil', 'Department of History, Clovis College\nInstitute for <b>Strategy</b>')
        await pg.fill('#pp-orcid', '0000-0002-1825-0097')
        await pg.fill('#pp-funding', 'This work was supported by the Example Foundation.')
        await pg.fill('#pp-coi', 'The author has no conflicts of interest to disclose.')
        await pg.fill('#pp-corr', 'Dana Whitfield, Clovis College, dana@example.org')
        await pg.fill('#pp-runhead', 'The Long Retreat')
        await pg.click('#paperOk'); await pg.wait_for_timeout(150)
        await pg.evaluate("$('#setupDlg').open && $('#setupDlg').close()")
        await pg.evaluate("curDoc().meta.author = 'Dana Whitfield'; $('#titleBlock').innerHTML = titleBlockHTML(curDoc())")
        tb = await pg.evaluate("({ html: $('#titleBlock').innerHTML, text: $('#titleBlock').innerText })")
        check('the title block shows each affiliation on its own line', tb['html'].count('class="tb-affil"') == 2 and 'Clovis College' in tb['text'], tb['text'][:200])
        check('…and an author note in APA order: ORCID, funding, conflicts, correspondence', re.search(r'Author note.*orcid\.org/0000-0002-1825-0097.*Example Foundation.*no conflicts.*Correspondence concerning this paper should be addressed to Dana Whitfield', tb['text'], re.S | re.I) is not None, tb['text'])
        check('…with what you type kept as text, never markup', '&lt;b&gt;Strategy&lt;/b&gt;' in tb['html'] and '<b>Strategy' not in tb['html'])
        html = await pg.evaluate("exportStandaloneHTML(curDoc())")
        check('HTML export carries the paper details', 'tb-note' in html and 'Example Foundation' in html)
        md = await pg.evaluate("exportMarkdown(curDoc())")
        check('Markdown carries the affiliation and author note', 'Department of History, Clovis College; Institute for' in md and '**Author note.**' in md and 'Example Foundation' in md, md[:400])
        paged = await pg.evaluate("exportPagedPDF(curDoc())")
        check('the PDF running head is the one you set', '<p class="rh">The Long Retreat</p>' in paged)
        async with pg.expect_download() as d: await pg.evaluate("exportDocx(curDoc())")
        p = OUT + '/t67-paper.docx'; await (await d.value).save_as(p)
        z = zipfile.ZipFile(p); dx = z.read('word/document.xml').decode(); hx = ''.join(z.read(n).decode() for n in z.namelist() if n.startswith('word/header'))
        check('Word: the author note is on the title page', 'Author note' in dx and 'Example Foundation' in dx)
        check('Word: the running head is in the page header, in capitals', 'THE LONG RETREAT' in hx, hx[:200])

        # ---- the parts library
        await pg.evaluate("openTemplates()"); await pg.wait_for_timeout(150)
        r = await pg.evaluate("({ groups: $$('#tplList .tpl-h').map(h => h.textContent), n: $$('#tplList .tpl').length })")
        check('Templates are grouped: front, inside a chapter, chapters, back, papers, reports, scripts', r['groups'] == ['Front matter', 'Inside a chapter', 'Chapters', 'Back matter', 'For papers', 'For reports and white papers', 'For video and podcast scripts'] and r['n'] >= 50, r)
        await pg.click('#tplList [data-t=dramatis]'); await pg.wait_for_timeout(200)
        r = await pg.evaluate("({ t: curDoc().title, role: curDoc().role, table: !!editor.querySelector('table th') })")
        check('Dramatis personae starts a front-matter document with a table to fill in', r == {'t': 'Dramatis Personae', 'role': 'front', 'table': True}, r)
        await pg.evaluate("openDoc(P.docs[0].id)"); await pg.wait_for_timeout(200)
        await pg.evaluate("(() => { const p = editor.querySelector('p'); const r = document.createRange(); r.selectNodeContents(p); r.collapse(false); getSelection().removeAllRanges(); getSelection().addRange(r); saveSelectionNow(); })()")
        n0 = await pg.evaluate("P.docs.length")
        await pg.evaluate("openTemplates()"); await pg.click('#tplList [data-t=bluf]'); await pg.wait_for_timeout(200)
        await pg.evaluate("openTemplates()"); await pg.click('#tplList [data-t=sidebar]'); await pg.wait_for_timeout(200)
        r = await pg.evaluate("({ n: P.docs.length, h: $$('h2', editor).map(h => h.textContent), box: !!editor.querySelector('blockquote.box'), saved: curDoc().html.includes('Bottom Line Up Front') })")
        check('report and chapter sections go into the document at the cursor, not a new one', r['n'] == n0 and 'Bottom Line Up Front' in r['h'] and r['box'] and r['saved'], r)
        await pg.evaluate("openTemplates()"); await pg.click('#tplList [data-t=about-org]'); await pg.wait_for_timeout(200)
        check('About the organization becomes back matter', await pg.evaluate("curDoc().title === 'About the Organization' && curDoc().role === 'back'"))

        # ---- screenplays
        await pg.evaluate("openTemplates()"); await pg.click('#tplList [data-t=__screenplay]'); await pg.wait_for_timeout(250)
        r = await pg.evaluate("({ form: curDoc().form, font: curDoc().layout.font, cls: $('#page').className, picker: !$('#spEl').classList.contains('hidden'), kinds: $$('p', editor).map(spKind) })")
        check('a screenplay document opens in Courier, with the element picker', r['form'] == 'screenplay' and r['font'] == 'courier' and 'screenplay' in r['cls'] and 'f-courier' in r['cls'] and r['picker'], r)
        check('…started with fade in, a scene, action, a character and dialogue', r['kinds'] == ['trans', 'scene', 'action', 'char', 'dial'], r['kinds'])
        # Tab on the action line, Enter after a character
        await pg.evaluate("(() => { const p = $$('p', editor)[2]; const r = document.createRange(); r.selectNodeContents(p); r.collapse(false); getSelection().removeAllRanges(); getSelection().addRange(r); })()")
        await pg.keyboard.press('Tab'); await pg.wait_for_timeout(80)
        k1 = await pg.evaluate("spKind($$('p', editor)[2])")
        await pg.keyboard.press('Shift+Tab'); await pg.wait_for_timeout(80)
        k2 = await pg.evaluate("spKind($$('p', editor)[2])")
        check('Tab turns action into a character, Shift+Tab back', k1 == 'char' and k2 == 'action', (k1, k2))
        await pg.evaluate("(() => { const p = $$('p', editor)[3]; const r = document.createRange(); r.selectNodeContents(p); r.collapse(false); getSelection().removeAllRanges(); getSelection().addRange(r); })()")
        await pg.keyboard.press('Enter'); await pg.wait_for_timeout(120); await pg.keyboard.type('(beat)'); await pg.wait_for_timeout(80)
        k3 = await pg.evaluate("spKind($$('p', editor)[4])")
        check('Enter after a character goes to dialogue', k3 == 'dial', k3)
        await pg.keyboard.press('Tab'); await pg.wait_for_timeout(60)
        check('…and Tab there makes it a parenthetical', await pg.evaluate("spKind($$('p', editor)[4])") == 'paren')
        await pg.evaluate("(() => { const p = editor.lastElementChild; const r = document.createRange(); r.selectNodeContents(p); r.collapse(false); getSelection().removeAllRanges(); getSelection().addRange(r); })()")
        await pg.keyboard.press('Enter'); await pg.wait_for_timeout(120); await pg.keyboard.type('int. the ridge - night'); await pg.wait_for_timeout(120)
        check('typing INT. starts a scene heading by itself', await pg.evaluate("spKind(editor.lastElementChild)") == 'scene')
        await pg.evaluate("syncEditor()")
        x = await pg.evaluate("buildExport(curDoc(), 'html').body")
        check('exports set scene headings and characters in capitals, and wrap parentheticals', 'INT. THE RIDGE - NIGHT' in x and '>NAME<' in x and '((beat))' not in x and '(beat)' in x, re.findall(r'<p class="sp-[^"]+">[^<]*</p>', x)[:8])
        fx = await pg.evaluate("toFountain(curDoc())")
        check('Fountain export: a scene heading, a character and dialogue held together', 'INT. THE RIDGE - NIGHT' in fx and re.search(r'\nNAME\n\(beat\)\nWhat they say\.', fx) is not None and fx.startswith('Title: Screenplay'), fx)
        async with pg.expect_download() as d: await pg.evaluate("exportDocx(curDoc())")
        p = OUT + '/t67-screenplay.docx'; await (await d.value).save_as(p)
        dx = zipfile.ZipFile(p).read('word/document.xml').decode()
        check('Word: Courier, the character indented 2.2 inches, dialogue 1 inch', 'Courier New' in dx and 'w:left="3168"' in dx and 'w:left="1440"' in dx and 'w:right="2160"' in dx)
        # Fountain in
        r = await pg.evaluate("((t) => { const r = fromFountain(t); const d = document.createElement('div'); d.innerHTML = r.html; return { title: r.title, author: r.author, date: r.date, els: $$('p', d).map(p => [spKind(p), p.textContent]), html: r.html }; })", FOUNTAIN)
        els = r['els']
        check('Fountain import reads the title page', r['title'] == 'The Long Retreat' and r['author'] == 'Dana Whitfield' and r['date'] == 'November 2026', r)
        check('…scenes, forced scenes, characters, parentheticals, dialogue and transitions', els[:8] == [['trans', 'FADE IN:'], ['scene', 'EXT. MOUNTAIN PASS - DAWN'], ['action', 'Snow. A column of soldiers climbs toward the ridge. Silence.'], ['char', 'XENOPHON'], ['paren', '(quietly)'], ['dial', 'Keep them moving.'], ['char', 'LYKIOS'], ['dial', "What's that noise, up ahead?"]] and ['scene', 'THE RIDGE'] in els and ['trans', 'CUT TO:'] in els, els)
        check('…bold kept, notes, boneyard, sections and synopses left out, centered text centered', '<b>Silence.</b>' in r['html'] and 'note for the writer' not in r['html'] and 'boneyard' not in r['html'] and 'Act two' not in r['html'] and 'sea at last' not in r['html'] and 'text-align: center;">THE END' in r['html'])
        rt = await pg.evaluate("((t) => { const r = fromFountain(t); const d = newScreenplay(r.title); d.html = r.html; d.meta.author = r.author; return fromFountain(toFountain(d)).html === r.html; })", FOUNTAIN)
        check('a screenplay survives Fountain out and back in', rt)
        bad = await pg.evaluate("""(() => { const r = fromFountain('INT. HOUSE\\n\\n<img src=x onerror=alert(1)>\\n\\nBOB\\n<script>bad()</script>'); return r.html; })()""")
        check('Fountain text that looks like markup stays text', '<img' not in bad and '<script' not in bad and '&lt;script&gt;' in bad, bad)

        # ---- script cues
        await pg.evaluate("openDoc(P.docs[0].id)"); await pg.wait_for_timeout(200)
        await pg.evaluate("(() => { const p = editor.querySelector('p'); const r = document.createRange(); r.selectNodeContents(p); r.collapse(false); getSelection().removeAllRanges(); getSelection().addRange(r); })()")
        await pg.evaluate("openInsertMenu(false)"); await pg.wait_for_timeout(100)
        r = await pg.evaluate("({ h: $$('.ins-menu .mh').map(x => x.textContent), cues: $$('.ins-menu [data-i^=cue-]').length })")
        check('Insert has script cues', 'Script cues' in r['h'] and r['cues'] == 8, r)
        await pg.click('.ins-menu [data-i="cue-VO"]'); await pg.wait_for_timeout(150)
        check('…and a cue goes in as a bold label the teleprompter and script tools know', await pg.evaluate("[...editor.querySelectorAll('p')].some(p => /^VO:/.test(p.textContent) && p.querySelector('b') && SCRIPT_CUE.test(p.textContent))"))

        # ---- new kinds of project
        await pg.evaluate("dirtyFile = false; openNewProject()"); await pg.wait_for_timeout(200)
        kinds = await pg.evaluate("$$('#npKinds .np-kind').map(b => b.dataset.k)")
        check('New project offers papers, theses, proposals, reviews, memoir, guides, podcasts and screenplays', all(k in kinds for k in ['paper', 'thesis', 'proposal', 'review', 'memoir', 'guide', 'podcast', 'screenplay']), kinds)
        bad = await pg.evaluate("Object.values(PKINDS).filter(k => k.tpl && !PLAN_TEMPLATES[k.tpl]).map(k => k.label)")
        check('every kind has its outline template', not bad, bad)
        await pg.click('#npKinds [data-k=paper]'); await pg.fill('#npTitle', 'Retreat and Memory'); await pg.click('#npOk'); await pg.wait_for_timeout(400)
        r = await pg.evaluate("({ kind: P.goal.kind, style: P.docs[0].style, tb: P.docs[0].meta.showTitleBlock, plan: (P.plan.items || []).map(i => i.title) })")
        check('a paper project starts in APA with a title block and an IMRaD plan', r['kind'] == 'paper' and r['style'] == 'apa' and r['tb'] and 'Method' in r['plan'] and 'Results' in r['plan'], r)
        await pg.evaluate("dirtyFile = false; openNewProject()"); await pg.wait_for_timeout(200)
        await pg.click('#npKinds [data-k=screenplay]'); await pg.fill('#npTitle', 'The Sea'); await pg.click('#npOk'); await pg.wait_for_timeout(400)
        check('a screenplay project starts with a screenplay document', await pg.evaluate("P.docs[0].form === 'screenplay' && P.docs[0].title === 'The Sea' && $$('p.sp-scene', editor).length === 1"))

        # ---- a hostile project file
        r = await pg.evaluate("""(() => { const o = JSON.parse(projectJSON()); o.docs[0].form = '<script>'; o.docs[0].meta.paper = { affil: '<img src=x onerror=alert(1)>', runhead: 'x'.repeat(500), evil: 'y' };
          const n = normalize(o), d = n.docs[0]; return { form: 'form' in d, affil: d.meta.paper.affil, rh: d.meta.paper.runhead.length, keys: Object.keys(d.meta.paper).sort() }; })()""")
        check('a crafted file: unknown forms dropped, paper details trimmed to known fields', not r['form'] and r['rh'] == 80 and 'evil' not in r['keys'], r)
        await b.close()
    check('no page errors', not errs, errs[:3])
    print('ALL OK' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    _sys.exit(0 if asyncio.run(main()) else 1)
