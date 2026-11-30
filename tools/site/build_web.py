"""Build the product site for Netlify: the front page, with the app behind it.

    python tools/site/build_web.py           # needs dist/anabasis.html (python build.py, or a release download)
    python tools/site/build_web.py --out DIR --base /anabasis/
                                             # for a site that serves Anabasis under a path
    python tools/site/build_web.py --out DIR/_anabasis --host anabasis.zerohistory.net --dir /_anabasis/
                                             # for an address of its own on a shared Netlify site

site/
  index.html                 the front page (web/index.html, with version and size filled in)
  story/index.html           how Anabasis was built, in the author's words (web/story/index.html)
  versions/index.html        earlier versions kept at /v/<version>/
  releases/, check/          the release ledger and Check your copy (ledger_pages.py), from --ledger
  anabasis.html              the app as a download (served with Content-Disposition: attachment)
  app/                       the hosted, installable app (tools/site/build_site.py)
  fonts/, img/               the page's own fonts and images: it loads nothing from elsewhere
  _headers, _redirects       Netlify settings

zerohistory.net builds this into its own site (see build-anabasis.sh in the zerohistory repo): it
downloads this repo and the latest release, then runs this script.

--base serves Anabasis under a path: it adds a <base> to the page and prefixes the Netlify headers and
redirects. --host gives it an address of its own instead (anabasis.zerohistory.net): the files go in a
folder (--dir) that Netlify serves at that address, so the page's links stay at /, the headers cover
both the address people see and the folder behind it, and the redirects name the host. The last line
of _redirects then sends everything else at that host to the folder; it must stay last.
"""
import argparse, os, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_site  # noqa: E402
import ledger_pages  # noqa: E402

SITE = ROOT / 'site'
FONTS = ['alegreya-latin-500-normal', 'alegreya-latin-700-normal', 'alegreya-latin-500-italic',
         'atkinson-hyperlegible-next-latin-400-normal', 'atkinson-hyperlegible-next-latin-400-italic',
         'atkinson-hyperlegible-next-latin-700-normal']
SHOTS = ['editor-light', 'editor-dark', 'phone']  # the detail crops live in web/img

CSP = "default-src 'none'; style-src 'unsafe-inline'; img-src 'self'; font-src 'self'; base-uri 'self'; form-action 'none'; frame-ancestors 'none'"

HEADERS = """{P}/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin

{P}/
  Content-Security-Policy: {CSP}
  X-Frame-Options: DENY

{P}/index.html
  Content-Security-Policy: {CSP}
  X-Frame-Options: DENY

{P}/story/
  Content-Security-Policy: {CSP}
  X-Frame-Options: DENY

{P}/story/index.html
  Content-Security-Policy: {CSP}
  X-Frame-Options: DENY

{P}/anabasis.html
  Content-Disposition: attachment; filename="anabasis.html"
  Cache-Control: public, max-age=0, must-revalidate

{P}/app/*
  Content-Security-Policy: frame-ancestors 'none'; object-src 'none'; base-uri 'none'

{P}/versions/
  Content-Security-Policy: {CSP}
  X-Frame-Options: DENY

{P}/versions/index.html
  Content-Security-Policy: {CSP}
  X-Frame-Options: DENY

{P}/releases/
  Content-Security-Policy: {CSP}
  X-Frame-Options: DENY

{P}/releases/index.html
  Content-Security-Policy: {CSP}
  X-Frame-Options: DENY

{P}/check/
  Content-Security-Policy: {CHECK_CSP}; frame-ancestors 'none'
  X-Frame-Options: DENY

{P}/check/index.html
  Content-Security-Policy: {CHECK_CSP}; frame-ancestors 'none'
  X-Frame-Options: DENY

{P}/v/*
  Content-Security-Policy: frame-ancestors 'none'; object-src 'none'; base-uri 'none'
  X-Robots-Tag: noindex

{P}/app/sw.js
  Cache-Control: no-cache

{P}/fonts/*
  Cache-Control: public, max-age=31536000, immutable
"""

REDIRECTS = """{P}/download        {P}/anabasis.html                                        302
{P}/source          https://github.com/gmichaelrapp/anabasis              302
{P}/changelog       https://github.com/gmichaelrapp/anabasis/blob/main/CHANGELOG.md   302
{P}/quick-start     https://github.com/gmichaelrapp/anabasis/blob/main/docs/quick-start.md   302
{P}/privacy         https://github.com/gmichaelrapp/anabasis/blob/main/docs/privacy.md   302
{P}/file-format     https://github.com/gmichaelrapp/anabasis/blob/main/docs/file-format.md   302
"""


def main(out=SITE, base='/', host=None, folder=None, earlier=(), ledger=None):
    app = ROOT / 'dist' / 'anabasis.html'
    if not app.exists(): sys.exit('Build first (python build.py), or download a release into dist/anabasis.html')
    html = app.read_text(encoding='utf-8')
    m = re.search(r"const APP_VERSION = '([^']+)'", html)
    version = m.group(1) if m else 'dev'
    size = f'{app.stat().st_size / 1e6:.1f} MB'
    if out.exists(): shutil.rmtree(out)
    build_site.main(out / 'app', app=app, version=version)
    shutil.copy(app, out / 'anabasis.html')
    page = (ROOT / 'web' / 'index.html').read_text(encoding='utf-8')
    page = page.replace('{{VERSION}}', version).replace('{{SIZE}}', size)
    assert '{{' not in page, 'unfilled placeholder in web/index.html'
    if base != '/':  # relative links resolve under the path, with or without a trailing slash in the address
        page = page.replace('<meta charset="utf-8">', f'<meta charset="utf-8">\n<base href="{base}">', 1)
    (out / 'index.html').write_text(page, encoding='utf-8')
    # The story sits one level down, so it always gets a <base>: its links are written relative to the front page.
    story = (ROOT / 'web' / 'story' / 'index.html').read_text(encoding='utf-8').replace('{{VERSION}}', version)
    assert '{{' not in story, 'unfilled placeholder in web/story/index.html'
    story = story.replace('<meta charset="utf-8">', f'<meta charset="utf-8">\n<base href="{base}">', 1)
    (out / 'versions').mkdir()
    (out / 'versions' / 'index.html').write_text(versions_page(version, earlier, base), encoding='utf-8')
    import datetime
    try: led = ledger_pages.ledger(ledger, datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d'))
    except Exception as e:  # the site still builds; the two pages say the list is missing
        print(f'::warning:: the release list couldn’t be read ({e}); the release ledger and Check your copy are built without it')
        led = None
    ledger_pages.write(out, led, base)
    (out / 'story').mkdir()
    (out / 'story' / 'index.html').write_text(story, encoding='utf-8')
    (out / 'fonts').mkdir()
    for f in FONTS: shutil.copy(ROOT / 'assets' / 'fonts' / f'{f}.woff2', out / 'fonts')
    (out / 'img').mkdir()
    for s in SHOTS: shutil.copy(ROOT / 'docs' / 'screenshots' / f'{s}.png', out / 'img')
    for f in (ROOT / 'web' / 'img').glob('*.png'): shutil.copy(f, out / 'img')
    for f in ('contour-light.svg', 'contour-dark.svg', 'icon.svg'): shutil.copy(ROOT / 'assets' / f, out / 'img')
    pre = base.rstrip('/')
    headers = HEADERS.replace('{CHECK_CSP}', ledger_pages.CHECK_CSP).replace('{CSP}', CSP).replace('{P}', pre)
    redirects = REDIRECTS.replace('{P}', pre)
    if host:
        folder = '/' + folder.strip('/')
        # Netlify may match headers on the address asked for or on the file served, so cover both. The
        # bare / and /index.html are the host site's own home page, so those two stay with the folder.
        bare = '\n\n'.join(b for b in HEADERS.replace('{CHECK_CSP}', ledger_pages.CHECK_CSP).replace('{CSP}', CSP).replace('{P}', '').split('\n\n')
                            if b.split('\n', 1)[0].strip() not in ('/', '/index.html'))
        headers = HEADERS.replace('{CHECK_CSP}', ledger_pages.CHECK_CSP).replace('{CSP}', CSP).replace('{P}', folder) + '\n' + bare
        redirects = ''.join(f'https://{host}{f}  {t}  {c}\n'
                            for f, t, c in (l.split() for l in REDIRECTS.replace('{P}', '').strip().split('\n')))
        redirects += f'https://{host}/*  {folder}/:splat  200!\n'
    (out / '_headers').write_text(headers, encoding='utf-8')
    (out / '_redirects').write_text(redirects, encoding='utf-8')
    print(f'site/ for Anabasis {version} ({size}): front page, app/, download, {len(FONTS)} fonts, {len(SHOTS)} screenshots, '
          + (f"the release ledger ({len(led['releases'])} releases)" if led else 'no release ledger'))



VERSION_RE = re.compile(r'^\d+\.\d+\.\d+$')


def versions_page(version, earlier, base='/'):
    """The page of earlier versions (3.0): each kept whole at /v/<version>/ beside the current one, for someone who
    needs to go back. They share this site's browser storage with the current version, so the page says how to go
    back safely: save a project file first, and don't save over newer work in an older version."""
    import html as H
    vs = [v for v in earlier if VERSION_RE.match(v)]
    rows = ''.join(f'<li><a href="v/{H.escape(v)}/"><b>Anabasis {H.escape(v)}</b></a> <span>· <a href="https://github.com/gmichaelrapp/anabasis/releases/tag/v{H.escape(v)}">what was in it</a></span></li>' for v in vs) \
        or '<li>None yet. Earlier versions are kept here from 3.0 on.</li>'
    b = f'<base href="{H.escape(base)}">'  # one level down, like the story: its links are written from the front page
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">{b}
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Earlier versions of Anabasis</title>
<meta name="robots" content="noindex">
<link rel="icon" href="img/icon.svg">
<style>
@font-face{{font-family:Atkinson;src:url(fonts/atkinson-hyperlegible-next-latin-400-normal.woff2) format("woff2");font-weight:400}}
@font-face{{font-family:Atkinson;src:url(fonts/atkinson-hyperlegible-next-latin-700-normal.woff2) format("woff2");font-weight:700}}
@font-face{{font-family:Alegreya;src:url(fonts/alegreya-latin-700-normal.woff2) format("woff2");font-weight:700}}
body{{margin:0;background:#E7EBE4;color:#16202C;font:17px/1.6 Atkinson,system-ui,sans-serif}}
main{{max-width:40rem;margin:0 auto;padding:3rem 1.25rem 4rem}}
h1{{font:700 2.1rem/1.15 Alegreya,Georgia,serif;margin:0 0 1rem}}
a{{color:#24456E}}ul{{padding-left:1.2rem}}li{{margin:.4rem 0}}li span{{color:#4A5763;font-size:.9em}}
.note{{border-left:4px solid #b26a00;background:#F4F6F1;padding:.8rem 1rem;margin:1.5rem 0}}
@media (prefers-color-scheme:dark){{body{{background:#101720;color:#E3E8EE}}a{{color:#9cc0ea}}.note{{background:#17202B}}li span{{color:#AAB5C1}}}}
</style></head>
<body><main>
<p><a href="./">← Anabasis</a></p>
<h1>Earlier versions</h1>
<p>The current version is <a href="app/">Anabasis {H.escape(version)}</a>. If an update gets in your way, the versions before it are kept here, whole, so you can go back while it’s fixed. Each opens and installs like the current one.</p>
<div class="note"><p style="margin-top:0"><b>Before you go back:</b> choose <b>Save</b> in the version you’re using now, to keep your project as a file.</p>
<p style="margin-bottom:0">Every version here shares this website’s storage in your browser. An earlier version may not understand what a newer one added, so if it says a newer version saved your work, open the newest version, or open your saved project file instead.</p></div>
<ul>{rows}</ul>
<p>To keep the version you have instead of going back, use <b>Settings → Stay on this version</b> in the installed app.</p>
<p>Every release, with the fingerprint that proves a copy is genuine, is in <a href="releases/">the release ledger</a>. To check a file you have, use <a href="check/">Check your copy</a>.</p>
</main></body></html>
"""


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=SITE)
    ap.add_argument('--base', default='/')
    ap.add_argument('--host', help='serve at an address of its own, such as anabasis.zerohistory.net')
    ap.add_argument('--dir', default='/_anabasis/', help='with --host: the folder Netlify serves at that address')
    ap.add_argument('--earlier', default='', help='comma-separated earlier versions kept at /v/<version>/ (listed on /versions/)')
    ap.add_argument('--ledger', default=os.environ.get('ANABASIS_LEDGER', ''),
                    help='GitHub releases JSON for the release ledger and Check your copy: a file, or "github" to fetch it (or set ANABASIS_LEDGER)')
    a = ap.parse_args()
    if a.host and a.base != '/': ap.error('--host serves from /; leave out --base')
    main(a.out.resolve(), a.base if a.base.endswith('/') else a.base + '/', a.host, a.dir, [v.strip() for v in a.earlier.split(',') if v.strip()], a.ledger)
