"""3.0: the Oracle follows the thread (topics that are subjects, not "Maybe"; "he" for the person just named; "it" only for
the subject just before; a writer's motives; a chapter's real length; an author named after a claim pointing to where
the claim sits uncited; yes and no answered against what was asked; a pause going back to something you said you could
do), and Socrates listens (a circular definition, a passage that really pushes against the claim, a witness waved away,
ground given and taken back, a hedge, "I don't know" kept as an open question, the claim as you marked it)."""
import asyncio, re
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from env import URL
from playwright.async_api import async_playwright

PREFS = "localStorage.setItem('commonplace.prefs', JSON.stringify({ startHome: false, toured: true, seenVersion: '9.9.9', autoBackup: false, instNever: true }))"
SETUP = """() => { const d = curDoc(); d.title = 'Chapter 3: The retreat';
  editor.innerHTML = '<p><span class="rm" data-rm="cl_sup" data-k="cl">The retreat from Cunaxa was decided by supply, not by Persian pursuit.</span> The army could not carry more than a few days of grain.</p><p>Xenophon says the Kurds harried them in the mountains, but the army still lost more men to snow than to arrows.</p><p>Persian cavalry, however, shadowed the column for weeks and cut off foragers.</p>';
  onEdit(); syncEditor(); P.claims.push({ id: 'cl_sup', status: 'disp', note: '', checkedText: '', checkedAt: '', created: nowISO(), modified: nowISO() }); rmDirty();
  addDoc(newDoc('Chapter 4: The sea', '<p>' + 'Thalatta. '.repeat(400) + '</p>')); openDoc(d.id);
  P.sources.push({ id: 's_eng', type: 'book', csl: { type: 'book', title: 'Alexander the Great and the Logistics of the Macedonian Army', author: [{ family: 'Engels', given: 'Donald' }], issued: { 'date-parts': [[1978]] } }, tags: [], notes: '' }); }"""
SAY = "async (t) => { orcTurn(t); await new Promise(r => setTimeout(r, 30)); const o = ORC.log.filter(m => m.who === 'oracle'); return o[o.length - 1].text.replace(/\\s+/g, ' '); }"
SOC = "(t) => { socTalkAnswer(t); const L = SX.log.filter(x => x.who !== 'you'); return htmlToText(L[L.length - 1].html || L[L.length - 1].text || '').replace(/\\s+/g, ' '); }"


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
        await pg.evaluate(SETUP)
        say = lambda t: pg.evaluate(SAY, t)

        # ---- topics and pronouns
        r = await pg.evaluate("() => [orcTopic('Maybe the real problem is the chapter is too long.'), orcTopic('Perhaps the Kurds mattered less than I thought.'), orcTopic('Honestly the Battle of Cunaxa was a draw.')]")
        check('a capital at the start of a sentence isn’t a name: “Maybe”, “Perhaps”, “Honestly” are skipped', not r[0].startswith('Maybe') and r[1] == 'Kurds' and r[2] == 'Battle of Cunaxa', r)
        await pg.evaluate("() => openOracle()"); await pg.wait_for_timeout(300)
        r1 = await say("I think the retreat was decided by supply, not by the Persians.")
        r2 = await say("Engels did the numbers.")
        check('an author named after a claim: the Oracle points to where the draft makes it with nothing citing it', 'Engels' in r2 and re.search(r'no citation yet|nothing cites it yet', r2) and 'decided by supply' in r2 and 'Go to it' in r2, r2)
        r3 = await say("yes")
        check('“yes” to “was this author in a position to know?” is answered about that author', 'Engels' in r3 or 'witness' in r3, r3)
        await say("I'm not sure the Kurds matter as much as Xenophon says.")
        r4 = await say("He wants to make himself look good.")
        check('“he” is the person just named, and a writer’s motive is taken as a stake in the telling', 'Xenophon' in r4 and 'stake' in r4, r4)
        r5 = await say("no")
        check('…“no” to that is answered about the witness, with a way to note it', 'Xenophon' in r5 and 'Note it to check' in r5, r5)
        r6 = await say("Maybe the real problem is the chapter is too long.")
        check('a chapter “too long” gets its real count and how it compares', 'Chapter 3: The retreat' in r6 and re.search(r'is \d+ words now', r6) and 'Chapter 4: The sea' in r6, r6)
        r7 = await say("It's about 9000 words.")
        check('…a number said back is checked against the count, without repeating it all', 'By my count' in r7 and 'Chapter 4' not in r7, r7)
        r8 = await say("yes")
        check('a yes to a question that wasn’t yes-or-no is asked about', re.search(r'(Yes to what|Yes, what)', r8) and 'asked' in r8 or 'question was' in r8, r8)
        r9 = await say("Chapter nine is too long.")
        check('a chapter that doesn’t exist is said so, and the open one counted instead', 'can’t find a document called chapter nine' in r9, r9)
        await say("I guess I could cut the Kurds section.")
        r10 = await say("hmm")
        check('a pause goes back to something you said you could do, offered as a next step', 'cut the Kurds section' in r10 and 'Add it as a next step' in r10, r10)
        n0 = await pg.evaluate("(jr().log || []).filter(e => e.kind === 'next').length")
        await pg.evaluate("() => [...document.querySelectorAll('[data-oa]')].reverse().find(b => b.textContent === 'Add it as a next step').click()"); await pg.wait_for_timeout(200)
        r = await pg.evaluate("() => (jr().log || []).filter(e => e.kind === 'next').map(e => e.text)")
        check('…and the button files it in the journal as a next step', len(r) == n0 + 1 and r[-1] == 'Cut the Kurds section', r)
        log = await pg.evaluate("() => ORC.log.filter(m => m.who === 'oracle').map(m => m.text).join(' | ')")
        check('no reply turns “it” into an earlier subject it wasn’t about', 'Maybe the' not in log and "Kurds's" not in log and 'Xenophon is about' not in log, log[-400:])
        r = await say("What do you think?")
        check('reading back your words quotes them as you wrote them', '“It\'s about 9000 words.”' in r or 'Maybe the real problem' in r or 'cut the Kurds section' in r, r)
        # cut, then no
        await pg.evaluate("() => orcNew()")
        await say("I guess I could cut the section on the weather.")
        asked = await pg.evaluate("() => ORC.askKind")
        r = await say("no")
        check('“no” to “what does the piece lose?” offers the cut as a next step', asked == 'cut' and 'Add a next step: cut the section on the weather' in r, (asked, r))
        r = await pg.evaluate("() => { const out = []; for (let i = 0; i < 40; i++) { const q = orcTopicStem('Conquest'); if (q) out.push(q); } return out.filter(q => q.includes('___')); }")
        check('a question borrowed from Socrates never has a blank left in it', r == [], r[:3])
        r = await say('Xenophon wants to <img src=x onerror="window.PWN=1"> look good.')
        check('what you type is shown as text', not await pg.evaluate("() => !!document.querySelector('#orcLog img, .orc-b img') || window.PWN === 1"), r)

        # ---- Socrates
        await pg.evaluate("() => socTalkOpen('The retreat was decided by supply, not by the Persians.')"); await pg.wait_for_timeout(300)
        r = await pg.evaluate("() => { const L = SX.log.filter(x => x.who !== 'you'); return htmlToText(L[0].html || L[0].text || '').replace(/\\s+/g, ' '); }")
        check('Socrates says when you’ve marked the claim in the draft: its status and that nothing cites it', 'You marked this as a claim in “Chapter 3: The retreat”: contested, with nothing citing it yet' in r, r)
        s1 = await pg.evaluate(SOC, 'Supply means supply.')
        check('a definition that only repeats the word is sent back once', re.search(r'define itself|the word again', s1) and await pg.evaluate("SX.step") == 'define', s1)
        s2 = await pg.evaluate(SOC, 'The army turned back when food ran out, whatever the enemy did.')
        check('the passage held against the claim really pushes against it, not your own restatement', 'Persian cavalry, however' in s2 and 'was decided by supply' not in s2, s2)
        s3 = await pg.evaluate(SOC, 'That does not matter, Xenophon exaggerates.')
        check('a witness waved away is asked about: everywhere, or only here?', 'Xenophon' in s3 and re.search(r'everywhere|Everywhere', s3) and await pg.evaluate("SX.step") == 'counter', s3)
        s4 = await pg.evaluate(SOC, 'Fair point, the cavalry mattered too.')
        check('ground given is acknowledged, and the claim asked for again', re.search(r'bend|gave ground|learned something', s4), s4)
        s5 = await pg.evaluate(SOC, 'same')
        check('…ground given and then taken back is noticed', re.search(r'Which is it|take it all back|what must change', s5) and await pg.evaluate("SX.step") == 'revise', s5)
        s6 = await pg.evaluate(SOC, 'The retreat was mostly decided by supply.')
        check('a hedge in the new claim becomes the last question', '“mostly”' in s6, s6)
        s7 = await pg.evaluate(SOC, 'I dunno')
        r = await pg.evaluate("() => ({ still: document.querySelector('#socDone').textContent, btn: !!document.querySelector('#sxQ') })")
        check('“I don’t know” is kept as an open question, not taken as an answer', 'Still open' in r['still'] and 'If the retreat was mostly decided by supply, what accounts for the rest?' in r['still'] and r['btn'] and 'confident guess' in s7 or 'inquiry starts' in s7, (r, s7))
        await pg.click('#sxQ'); await pg.wait_for_timeout(200)
        r = await pg.evaluate("() => PLI().filter(i => i.type === 'question').map(i => i.title)")
        check('…and becomes a research question with one click', 'If the retreat was mostly decided by supply, what accounts for the rest?' in r, r)
        await pg.click('#sxSave'); await pg.wait_for_timeout(200)
        r = await pg.evaluate("() => { const e = jr().log.filter(x => (x.tags || []).includes('socrates')).pop(); return e ? e.text : ''; }")
        check('the journal entry keeps the claim’s status, before and after, and that it’s still open', 'contested' in r and 'After: The retreat was mostly decided by supply.' in r and 'Still open.' in r, r)
        # a hostile claim
        await pg.evaluate("""() => { socTalkOpen('The <img src=x onerror="window.PWN=2"> army was <b>starving</b> by the Tigris.'); socTalkAnswer('<img src=x onerror="window.PWN=3"> means hungry'); }"""); await pg.wait_for_timeout(300)
        r = await pg.evaluate("() => ({ img: !!document.querySelector('#socDlg img'), pwn: window.PWN || 0 })")
        check('what you type to Socrates is shown as text', not r['img'] and not r['pwn'], r)
        await b.close()
    check('no page errors', not errs, errs)
    print('ALL PASS' if ok else 'SOME FAILED')
    return ok

if __name__ == '__main__':
    raise SystemExit(0 if asyncio.run(main()) else 1)
