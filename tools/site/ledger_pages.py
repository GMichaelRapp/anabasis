"""The release ledger and Check your copy (3.0): two pages of the product site, built from GitHub's list of releases.

    releases/index.html    every published release: its version, date and the SHA-256 fingerprint of its anabasis.html
    releases/ledger.json   the same list as data
    check/index.html       pick an anabasis.html and the page works out its fingerprint and finds it in the list

The list comes from GitHub's own digests of each release's anabasis.html (the same ones Help → About this copy
checks against), read when the site is built and written into the pages. So the check page makes no connections
at all: its policy forbids them, the file never leaves the computer, and the only script is its own, pinned by hash.

The source is a path to GitHub's releases JSON (a list, or several lists from paging, run together), or "github"
to fetch it. Every value is checked before it goes in a page: a tag that isn't a version, a date that isn't a date
or a digest that isn't SHA-256 leaves that release out. Without a list the pages say so and point to GitHub.
"""
import base64, datetime, hashlib, html as H, json, os, re, urllib.request
from pathlib import Path

REPO = 'https://github.com/gmichaelrapp/anabasis'
API = 'https://api.github.com/repos/gmichaelrapp/anabasis/releases?per_page=100&page={}'
TAG = re.compile(r'^v(\d{1,4}\.\d{1,4}\.\d{1,4}(?:-[0-9A-Za-z]{1,20}(?:\.[0-9A-Za-z]{1,20}){0,4})?)$')
DIGEST = re.compile(r'^sha256:([0-9a-f]{64})$')
DATE = re.compile(r'^(\d{4}-\d{2}-\d{2})T')


def vkey(v):
    """Sort key for versions: 3.0.0 after 3.0.0-alpha.10, which comes after 3.0.0-alpha.2."""
    core, _, pre = v.partition('-')
    parts = [(0, int(p), '') if p.isdigit() else (1, 0, p) for p in pre.split('.')] if pre else []
    return [int(x) for x in core.split('.')], ([(0,)] + parts) if pre else [(1,)]


def fetch():
    out = []
    for page in range(1, 11):
        req = urllib.request.Request(API.format(page), headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'anabasis-site-build'})
        if os.environ.get('GITHUB_TOKEN'): req.add_header('Authorization', 'Bearer ' + os.environ['GITHUB_TOKEN'])
        with urllib.request.urlopen(req, timeout=30) as r: got = json.load(r)
        if not isinstance(got, list): raise ValueError('GitHub sent something other than a list of releases')
        out += got
        if len(got) < 100: break
    return out


def read_source(src):
    if not src: return None
    if src == 'github': return fetch()
    text = Path(src).read_text(encoding='utf-8')
    try: data = json.loads(text)
    except json.JSONDecodeError:  # pages written one after another
        dec, data, i = json.JSONDecoder(), [], 0
        while i < len(text):
            if text[i].isspace(): i += 1; continue
            part, i = dec.raw_decode(text, i); data += part if isinstance(part, list) else []
    return data if isinstance(data, list) else None


def normalize(releases):
    """GitHub's releases to the ledger: published releases only, each value checked, newest first."""
    seen, out = set(), []
    for r in releases or []:
        if not isinstance(r, dict) or r.get('draft'): continue
        m = TAG.match(str(r.get('tag_name', '')))
        d = DATE.match(str(r.get('published_at') or ''))
        asset = next((a for a in (r.get('assets') or []) if isinstance(a, dict) and a.get('name') == 'anabasis.html'), None)
        h = DIGEST.match(str(asset.get('digest') or '')) if asset else None
        if not (m and d and h) or m.group(1) in seen: continue
        try: datetime.date.fromisoformat(d.group(1))
        except ValueError: continue
        seen.add(m.group(1))
        out.append({'version': m.group(1), 'date': d.group(1), 'test': r.get('prerelease') is True, 'sha256': h.group(1)})
    return sorted(out, key=lambda x: vkey(x['version']), reverse=True)


def ledger(src, built):
    """{'releases': [...], 'latest': newest stable, 'built': date} or None when there's no list."""
    rel = normalize(read_source(src))
    if not rel: return None
    stable = [r['version'] for r in rel if not r['test']]
    return {'built': built, 'latest': stable[0] if stable else '', 'releases': rel}


def long_date(d):
    y, m, dd = d.split('-')
    return f"{int(dd)} {['January','February','March','April','May','June','July','August','September','October','November','December'][int(m) - 1]} {y}"


CSS = """@font-face{font-family:Atkinson;src:url(fonts/atkinson-hyperlegible-next-latin-400-normal.woff2) format("woff2");font-weight:400}
@font-face{font-family:Atkinson;src:url(fonts/atkinson-hyperlegible-next-latin-700-normal.woff2) format("woff2");font-weight:700}
@font-face{font-family:Alegreya;src:url(fonts/alegreya-latin-700-normal.woff2) format("woff2");font-weight:700}
:root{color-scheme:light;--bg:#E7EBE4;--panel:#F4F6F1;--line:#C6CFC3;--ink:#16202C;--muted:#4A5763;--accent:#24456E;--ok:#2E7D5B;--bad:#A3271B;--warn:#8A5A00;--contour:url(img/contour-light.svg)}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--bg:#101720;--panel:#17202B;--line:#2D3947;--ink:#E3E8EE;--muted:#AAB5C1;--accent:#9DBBE3;--ok:#7CCBA2;--bad:#F2998B;--warn:#E0B04F;--contour:url(img/contour-dark.svg)}}
*,*::before,*::after{box-sizing:border-box}
body{margin:0;background:var(--bg) var(--contour) 0 0/640px 640px;color:var(--ink);font:17px/1.6 Atkinson,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:46rem;margin:0 auto;padding:2.5rem 1.25rem 4rem}
h1{font:700 clamp(2rem,5vw,2.6rem)/1.1 Alegreya,Georgia,serif;margin:.6rem 0 1rem}
h2{font:700 1.35rem/1.2 Alegreya,Georgia,serif;margin:2.2rem 0 .5rem}
a{color:var(--accent)}a:focus-visible,button:focus-visible,label:focus-within{outline:3px solid var(--accent);outline-offset:2px}
.lede{font-size:1.1rem}.muted{color:var(--muted)}.small{font-size:.9rem}
code{font:.92em/1.5 ui-monospace,"SF Mono",Menlo,Consolas,monospace;overflow-wrap:anywhere}
pre{background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:.7rem .9rem;overflow-x:auto;margin:.4rem 0 1rem}
pre code{overflow-wrap:normal}
.sheet{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:1.1rem 1.25rem}
.back{margin:0}
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
"""

LEDGER_CSS = """table{width:100%;border-collapse:collapse;margin:1rem 0;font-size:.95rem}
caption{text-align:left;color:var(--muted);font-size:.9rem;padding-bottom:.4rem}
th{text-align:left;font-weight:700;border-bottom:2px solid var(--ink);padding:.4rem .6rem .4rem 0}
td{border-bottom:1px solid var(--line);padding:.55rem .6rem .55rem 0;vertical-align:top}
td.v{white-space:nowrap}td.v b{font-size:1.05rem}td.d{white-space:nowrap}
.tag{display:inline-block;font-size:.8rem;border:1px solid var(--line);border-radius:4px;padding:0 .35rem;margin-left:.3rem;color:var(--muted)}
td.h code{font-size:.82rem;color:var(--ink)}
td.l{white-space:nowrap;font-size:.9rem}
@media (max-width:40rem){thead{display:none}table,tbody,tr,td,caption{display:block}tr{border-bottom:1px solid var(--line);padding:.6rem 0}td{border:0;padding:.1rem 0}td.d{color:var(--muted)}}
"""

CHECK_CSS = """.drop{display:block;border:2px dashed var(--line);border-radius:10px;padding:2rem 1.25rem;text-align:center;background:var(--panel);cursor:pointer}
.drop.over{border-color:var(--accent);border-style:solid}
.drop b{display:block;font:700 1.3rem/1.3 Alegreya,Georgia,serif;margin-bottom:.3rem}
.drop input{position:absolute;width:1px;height:1px;opacity:0}
.pick{display:inline-block;margin-top:.8rem;min-height:44px;padding:.55rem 1.2rem;border-radius:6px;background:var(--accent);color:var(--bg);font-weight:700}
#result:empty{display:none}
#result{margin:1.5rem 0}#result:focus{outline:none}
.verdict{display:flex;gap:1rem;align-items:flex-start;border:1px solid var(--line);border-left:6px solid var(--muted);border-radius:8px;padding:1rem 1.2rem;background:var(--panel)}
.verdict svg{flex:none;width:34px;height:34px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round;margin-top:.2rem}
.verdict h2{margin:0 0 .3rem}.verdict p{margin:.35rem 0}
.verdict.ok{border-left-color:var(--ok)}.verdict.ok svg{color:var(--ok)}
.verdict.bad{border-left-color:var(--bad)}.verdict.bad svg{color:var(--bad)}
.verdict.warn{border-left-color:var(--warn)}.verdict.warn svg{color:var(--warn)}
.fp code{font-size:.85rem}
"""

ICON = {  # the shield from Help → About this copy
    'ok': '<path d="M12 3l7 3v5c0 4.5-3 8.3-7 10-4-1.7-7-5.5-7-10V6z"/><path d="m8.5 12 2.5 2.5 4.5-5"/>',
    'bad': '<path d="M12 3l7 3v5c0 4.5-3 8.3-7 10-4-1.7-7-5.5-7-10V6z"/><path d="m9.5 9.5 5 5m0-5-5 5"/>',
    'warn': '<path d="M12 3l7 3v5c0 4.5-3 8.3-7 10-4-1.7-7-5.5-7-10V6z"/><path d="M12 8v5M12 16.5v.01"/>',
}

# The check page's one script. It reads the list from the page, fingerprints the file with the browser's own
# SHA-256, and writes the answer with textContent only (the page's policy allows no other way to add markup).
CHECK_JS = r"""(() => {
'use strict';
const data = JSON.parse(document.getElementById('ledger').textContent);
const byHash = new Map(data.releases.map(r => [r.sha256, r])), byVersion = new Map(data.releases.map(r => [r.version, r]));
const out = document.getElementById('result'), input = document.getElementById('file'), drop = document.getElementById('drop');
const ICON = JSON.parse(document.getElementById('icons').textContent), NS = 'http://www.w3.org/2000/svg';
const MAX = 200e6;
const MONTHS = ['January','February','March','April','May','June','July','August','September','October','November','December'];
const day = d => { const [y, m, dd] = d.split('-'); return `${+dd} ${MONTHS[+m - 1]} ${y}`; };
const el = (tag, text) => { const e = document.createElement(tag); if (text != null) e.textContent = text; return e; };
const link = (text, href) => { const a = el('a', text); a.href = href; return a; };
const para = (...parts) => { const p = el('p'); p.append(...parts); return p; };
function icon(kind) {
  const svg = document.createElementNS(NS, 'svg'); svg.setAttribute('viewBox', '0 0 24 24'); svg.setAttribute('aria-hidden', 'true');
  ICON[kind].forEach(d => { const p = document.createElementNS(NS, 'path'); p.setAttribute('d', d); svg.append(p); });
  return svg;
}
function show(kind, head, lines, hash) {
  const box = el('div'), body = el('div');
  box.className = 'verdict ' + kind;
  body.append(el('h2', head), ...lines.map(l => typeof l === 'string' ? el('p', l) : l));
  if (hash) { const p = para('Its fingerprint (SHA-256): ', el('code', hash)); p.className = 'fp small'; body.append(p); }
  box.append(icon(kind), body); out.replaceChildren(box); out.focus();
}
async function check(f) {
  if (!f) return;
  if (f.size > MAX) return show('bad', 'This file is too big to be Anabasis.', [`It’s ${Math.round(f.size / 1e6)} MB. Anabasis is a single file of about 30 MB.`]);
  out.replaceChildren(el('p', 'Working out its fingerprint…'));
  let buf, hash;
  try { buf = await f.arrayBuffer(); hash = [...new Uint8Array(await crypto.subtle.digest('SHA-256', buf))].map(b => b.toString(16).padStart(2, '0')).join(''); }
  catch (e) { return show('bad', 'This file couldn’t be read.', ['Choose it again. If it’s in a cloud folder, make sure it has finished downloading.']); }
  const r = byHash.get(hash), latest = data.latest;
  if (r && r.test) return show('ok', `This is Anabasis ${r.version}, exactly as published.`, [`A test build, published on ${day(r.date)}. Test builds are for trying things out, not for your only copy of anything.`], hash);
  if (r) return show('ok', `This is Anabasis ${r.version}, exactly as published.`, [
    `Published on ${day(r.date)}. Not one byte of it has been changed.`,
    r.version === latest ? 'It’s the newest version.' : para(`A newer version, ${latest}, is out. `, link('Download it', 'anabasis.html'), ', or open ', link('the web app', 'app/'), '.')], hash);
  const m = /const APP_VERSION = '([0-9A-Za-z.\-]{1,40})'/.exec(new TextDecoder().decode(buf));
  const fix = para('Don’t open your projects in it. ', link('Download Anabasis', 'anabasis.html'), ' from here, or use ', link('the web app', 'app/'), '.');
  const own = 'If you built it yourself from the source code, that’s expected: only published releases are in the list.';
  if (m && byVersion.has(m[1])) return show('bad', 'This file has been changed.', [`It says it’s Anabasis ${m[1]}, but it isn’t the file published as ${m[1]}: something in it is different, even if only one character.`, fix, own], hash);
  if (m) return show('warn', 'This file isn’t in the list of releases.', [`It says it’s Anabasis ${m[1]}, a version that isn’t in this list, which was made on ${day(data.built)}. If ${m[1]} came out after that, check it in Anabasis itself instead: Help → About this copy → Check a file.`, fix, own], hash);
  show('bad', 'This isn’t a copy of Anabasis.', ['It doesn’t match any release, and nothing in it says it’s Anabasis. Check you picked anabasis.html, the file you downloaded.'], hash);
}
input.addEventListener('change', () => { check(input.files[0]); input.value = ''; });
['dragenter', 'dragover'].forEach(t => drop.addEventListener(t, e => { e.preventDefault(); drop.classList.add('over'); }));
['dragleave', 'drop'].forEach(t => drop.addEventListener(t, () => drop.classList.remove('over')));
drop.addEventListener('drop', e => { e.preventDefault(); check(e.dataTransfer.files[0]); });
addEventListener('dragover', e => e.preventDefault()); addEventListener('drop', e => e.preventDefault());  // a file dropped beside the box isn't opened instead
})();
"""

CHECK_HASH = "'sha256-" + base64.b64encode(hashlib.sha256(CHECK_JS.encode('utf-8')).digest()).decode() + "'"
CHECK_CSP = ("default-src 'none'; script-src " + CHECK_HASH + "; style-src 'unsafe-inline'; img-src 'self'; font-src 'self'; "
             "base-uri 'self'; form-action 'none'; require-trusted-types-for 'script'; trusted-types 'none'")


def _json(o):  # safe inside <script type="application/json">: no "</script>" or "<!--" can be written out
    return json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')


def _head(title, base, css, extra=''):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><base href="{H.escape(base)}">{extra}
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{H.escape(title)}</title>
<link rel="icon" href="img/icon.svg">
<style>
{CSS}{css}</style></head>
<body><main>
<p class="back"><a href="./">← Anabasis</a></p>
"""


TEST = '<span class="tag">test build</span>'


def releases_page(led, base='/'):
    h = _head('Every Anabasis release and its fingerprint', base, LEDGER_CSS)
    h += """<h1>The release ledger</h1>
<p class="lede">Every version of Anabasis this project has published, with the fingerprint of its <code>anabasis.html</code>. A fingerprint is worked out from every byte of the file, so a copy that matches one here is exactly the file that was released: change a single character and the fingerprint is completely different.</p>
<p>To check a file, <a href="check/">Check your copy</a> does it in your browser. Or work out the fingerprint yourself and find it below.</p>
"""
    if not led:
        return h + f"""<div class="sheet"><p style="margin:0">This copy of the site was built without the list of releases. Each release’s fingerprint is on <a href="{REPO}/releases">its page on GitHub</a>, in <code>SHA256SUMS.txt</code>.</p></div>
</main></body></html>
"""
    rows = ''.join(
        f'<tr><td class="v"><b>{H.escape(r["version"])}</b>{TEST if r["test"] else ""}</td>'
        f'<td class="d"><time datetime="{r["date"]}">{H.escape(long_date(r["date"]))}</time></td>'
        f'<td class="h"><code>{r["sha256"]}</code></td>'
        f'<td class="l"><a href="{REPO}/releases/tag/v{H.escape(r["version"])}" aria-label="Notes for {H.escape(r["version"])}">Notes</a></td></tr>'
        for r in led['releases'])
    n = len(led['releases'])
    return h + f"""<table>
<caption>{n} release{'s' if n != 1 else ''}, newest first. Taken from GitHub on {H.escape(long_date(led['built']))}; also as <a href="releases/ledger.json">data</a>.</caption>
<thead><tr><th scope="col">Version</th><th scope="col">Published</th><th scope="col">Fingerprint (SHA-256)</th><th scope="col"><span class="vh">Release notes</span></th></tr></thead>
<tbody>{rows}</tbody></table>

<h2>Work out a fingerprint yourself</h2>
<p>In a terminal, in the folder that holds the file:</p>
<p class="small muted" style="margin-bottom:0">macOS</p><pre><code>shasum -a 256 anabasis.html</code></pre>
<p class="small muted" style="margin-bottom:0">Windows (PowerShell)</p><pre><code>Get-FileHash anabasis.html</code></pre>
<p class="small muted" style="margin-bottom:0">Linux</p><pre><code>sha256sum anabasis.html</code></pre>

<h2>Where it was built</h2>
<p>A matching fingerprint says the file is the one that was published. To check where it was built as well, every release from 2.10.2 on carries a signed attestation: which commit, which workflow, on GitHub’s servers. With the <a href="https://cli.github.com/">GitHub command-line tool</a>:</p>
<pre><code>gh attestation verify anabasis.html -R gmichaelrapp/anabasis</code></pre>
<p>It succeeds only for a file this project’s release workflow built. More in <a href="{REPO}/blob/main/SECURITY.md#checking-a-download">SECURITY.md</a>.</p>
<p class="small muted">The web app and the installed app aren’t in this list. They come from this site over a secure connection, and Help → About this copy says where the copy you’re using comes from. <a href="versions/">Earlier versions</a> are kept here too.</p>
</main></body></html>
"""


def check_page(led, base='/'):
    meta = f'\n<meta http-equiv="Content-Security-Policy" content="{H.escape(CHECK_CSP)}">'
    h = _head('Check your copy of Anabasis', base, CHECK_CSS, meta)
    h += """<h1>Check your copy</h1>
<p class="lede">Got <code>anabasis.html</code> from a friend, a class page or a USB stick? See whether it’s exactly the file this project published.</p>
"""
    if not led:
        return h + f"""<div class="sheet"><p style="margin:0">This copy of the site was built without the list of releases, so it can’t check a file. In Anabasis, Help → About this copy → <b>Check a file</b> does the same check, or compare the file’s fingerprint with <code>SHA256SUMS.txt</code> on <a href="{REPO}/releases">its release page on GitHub</a>.</p></div>
</main></body></html>
"""
    icons = {k: re.findall(r'd="([^"]+)"', v) for k, v in ICON.items()}
    return h + f"""<label class="drop" id="drop"><b>Choose anabasis.html</b><span class="muted">or drop it here</span><br><span class="pick" aria-hidden="true">Choose a file…</span><input type="file" id="file" accept=".html,.htm,text/html"></label>
<div id="result" tabindex="-1" aria-live="polite"></div>
<p>Your file never leaves your computer. This page works out its fingerprint (SHA-256) in your browser and looks for it in the <a href="releases/">release ledger</a>, which is written into the page itself, so checking makes no connection to anything. The page’s security policy forbids it.</p>
<p class="small muted">The list was taken from GitHub on {H.escape(long_date(led['built']))} and holds {len(led['releases'])} releases, the newest {H.escape(led['releases'][0]['version'])}.</p>
<script type="application/json" id="ledger">{_json(led)}</script>
<script type="application/json" id="icons">{_json(icons)}</script>
<script>{CHECK_JS}</script>
</main></body></html>
"""


def write(out, led, base='/'):
    (out / 'releases').mkdir(exist_ok=True)
    (out / 'releases' / 'index.html').write_text(releases_page(led, base), encoding='utf-8')
    if led: (out / 'releases' / 'ledger.json').write_text(json.dumps(led, indent=1) + '\n', encoding='utf-8')
    (out / 'check').mkdir(exist_ok=True)
    (out / 'check' / 'index.html').write_text(check_page(led, base), encoding='utf-8')
