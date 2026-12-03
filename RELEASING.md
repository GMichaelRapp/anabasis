# Releasing Anabasis

## One-time setup on GitHub

1. Create a **public** repository named `anabasis` and push this folder to its `main` branch (see below).
2. **Settings → Pages**: set *Source* to **GitHub Actions**. The hosted copy appears at `https://<you>.github.io/anabasis/` after the first release.
3. **Settings → Code security**: turn on **Private vulnerability reporting** (SECURITY.md points people there) and **Dependabot alerts**.
4. **Settings → General**: add a description (“A writing desk for nonfiction: documents, notes, sources and citations in one offline HTML file”), the website link to the Pages URL, and topics such as `writing`, `citations`, `zotero-alternative`, `nonfiction`, `offline-first`, `osint`.
5. **Settings → Branches**: optionally protect `main` and require the **CI** check to pass.

If your GitHub username isn’t `gmichaelrapp`, replace it everywhere: `grep -rl gmichaelrapp . | xargs sed -i 's/gmichaelrapp/<you>/g'`. The OSINT_Cites links point at the published style guide, so check those separately.

### First push

```sh
cd anabasis
git init -b main
git add .
git commit -m "Anabasis 1.0.0"
git remote add origin https://github.com/<you>/anabasis.git
git push -u origin main
```

The **CI** workflow runs on every push: it builds, runs every test suite in Chromium (also with newer browser APIs switched off), and smoke-tests Firefox and WebKit.

## Cutting a release

1. Make sure CI is green on `main`.
2. Set the version in `src/app.js` (`APP_VERSION`), following semver.
3. In `CHANGELOG.md`, rename **Unreleased** to the version and date, for example `## [1.0.0] — 2026-12-01`, and start a fresh **Unreleased** section above it. At the bottom, add a link line for the version (`[1.0.0]: …/releases/tag/v1.0.0`) and point `[Unreleased]` at the new tag.
4. Commit, tag and push:

   ```sh
   git commit -am "Release 1.0.0"
   git tag v1.0.0
   git push && git push --tags
   ```

No command line handy? Commit steps 2 and 3, then open **Actions → Release → Run workflow** and enter the version (for example `1.0.0`). That does the same as pushing the tag, and works from a phone.

The **Release** workflow checks that the tag matches `APP_VERSION`, builds, runs the tests, and publishes a GitHub release. The release attaches `anabasis.html` and `SHA256SUMS.txt`, with the changelog section as its notes, and records a signed build-provenance attestation for `anabasis.html` (check it with `gh attestation verify anabasis.html -R gmichaelrapp/anabasis`). Its last step starts **Publish to GitHub Pages**, which updates the hosted copy.

If something goes wrong, delete the tag (`git push --delete origin v1.0.0` and `git tag -d v1.0.0`), fix the problem, and tag again.

## Test builds (pre-releases)

A version with a hyphen, such as `3.0.0-alpha.1`, is a test build. Pushing its tag runs the same workflow, but the
release is published as a pre-release and never marked latest; GitHub Pages is not updated (pages.yml skips
pre-releases), and zerohistory.net rebuilds so `build-alpha.sh` in the zerohistory repo serves it at
alpha.zerohistory.net. See ALPHA.md.

## Before a major release

- Try a real project for a week in Chrome, Firefox and Safari.
- Check that an old project file still opens and saves. Keep a few real files from earlier versions for this.
- Read through Help in the app for anything out of date.

## The product site

The product site is built by the zerohistory repo’s Netlify site (`build-anabasis.sh` there). It downloads this repo’s `main` and the latest release’s `anabasis.html`, then runs `tools/site/build_web.py`. The front page follows `main`; the app follows releases. A new release, or a change to `web/`, `tools/site/` or the screenshots, asks Netlify to rebuild through `.github/workflows/site.yml`, using the build hook stored in the repository secret `NETLIFY_BUILD_HOOK`. Without the secret, trigger a deploy from Netlify by hand.

Where it goes depends on the latest release:

- **2.x:** the site is at zerohistory.net/anabasis/ (`build_web.py --base /anabasis/`): the front page at `/anabasis/`, the app at `/anabasis/app/`, the download at `/anabasis/anabasis.html`. anabasis.zerohistory.net forwards there.
- **3.0 and later:** the site has its own address, anabasis.zerohistory.net (`build_web.py --host anabasis.zerohistory.net`): the front page at `/`, the app at `/app/`, the download at `/anabasis.html`. Netlify serves it from the `/_anabasis/` folder of the zerohistory site. zerohistory.net/anabasis/ and everything under it forward to the new address, except the old app at `/anabasis/app/`, which stays on 2.12.0 with a notice: save your project file, then open it at the new address. A browser keeps each address’s projects apart, so the old app has to stay put until people have moved their work.

### Updates people control (3.0)

The installed app's service worker names its caches for the folder it's served from and the version (`anabasis-_app_-3.2.1`), so copies in different folders of one site never clear each other's. **Settings → Stay on this version** writes the current cache's name into `…-hold`; the worker then serves that version first and keeps it, and Anabasis says when a newer one is out (**Update now**). Earlier versions can be kept whole at `/v/<version>/`: `build_web.py --earlier 3.0.1,3.0.0` lists them on `/versions/`, and each folder is built with that release's own `build_site.py`. An earlier version that finds work saved by a newer one warns before opening it.

