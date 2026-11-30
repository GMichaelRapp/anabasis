# Third-party notices

Anabasis bundles the following open-source software, data and fonts in `dist/anabasis.html`. Exact versions and SHA-256 checksums are in [vendor/manifest.json](vendor/manifest.json). Full license texts are in [licenses/](licenses/).

| Component | Version | Copyright | License | Used for |
|---|---|---|---|---|
| [citeproc-js](https://github.com/Juris-M/citeproc-js) | 2.4.63 | © 2009–2019 Frank Bennett | CPAL-1.0 or AGPL-3.0-or-later (used here under the AGPL) | formatting citations and bibliographies |
| [CSL styles](https://github.com/citation-style-language/styles): 54 styles, from Chicago, APA and MLA to IEEE, AMA, Vancouver, OSCOLA and Bluebook; each file is listed in vendor/manifest.json | 2026 snapshots (latest: 23 November 2026, commit 7fa488b) | their respective authors | CC BY-SA 3.0 | citation styles |
| [Tesseract.js](https://github.com/naptha/tesseract.js) 7.0.0 and [tesseract.js-core](https://github.com/naptha/tesseract.js-core) 6.1.2 | 2026 | Jerome Wu, the Tesseract OCR authors | Apache-2.0 | offline OCR (read only when used) |
| [Tesseract English model](https://github.com/tesseract-ocr/tessdata) (eng, best_int, via @tesseract.js-data/eng 1.0.0) | 4.0.0 | Google, the Tesseract OCR authors | Apache-2.0 | offline OCR |
| [CSL locales](https://github.com/citation-style-language/locales): en-US, en-GB, ar, cs-CZ, de-DE, el-GR, es-ES, fa-IR, fr-FR, he-IL, it-IT, ja-JP, ko-KR, la, nl-NL, pl-PL, pt-BR, pt-PT, ru-RU, sv-SE, tr-TR, uk-UA, vi-VN, zh-CN, zh-TW | 2026 snapshot | their respective authors | CC BY-SA 3.0 | citation terms in each language |
| [OSINT Citation Generator](https://gmichaelrapp.github.io/OSINT_Cites/) core and OSINT Style Guide | 3.2.1 / 1.5 | © 2026 G. Michael Rapp | MIT (code), CC BY 4.0 (guide content) | OSINT citations |
| [DOMPurify](https://github.com/cure53/DOMPurify) | 3.5.0 | © Cure53 and contributors | Apache-2.0 or MPL-2.0 (used here under Apache-2.0) | cleaning opened files |
| [marked](https://github.com/markedjs/marked) | 15.0.12 | © MarkedJS; © 2011–2018 Christopher Jeffrey | MIT | Markdown to HTML |
| [turndown](https://github.com/mixmark-io/turndown) | 7.2.5 | © 2017+ Dom Christie | MIT | HTML to Markdown |
| [docx](https://github.com/dolanmiu/docx) | 9.16.0 | © 2016 Dolan Miu | MIT | Word export |
| [mammoth.js](https://github.com/mwilliamson/mammoth.js) | 1.13.0 | © 2013 Michael Williamson | BSD-2-Clause | Word import |
| [jsdiff](https://github.com/kpdecker/jsdiff) | 9.0.0 | © 2009–2015 Kevin Decker | BSD-3-Clause | comparing drafts |
| [Paged.js](https://pagedjs.org) | 0.4.3 | © 2018 Adam Hyde, Fred Chasen, Julien Taquet and contributors | MIT | paginated PDF with footnotes |
| [PDF.js](https://github.com/mozilla/pdf.js) | 6.5.438 | © Mozilla Foundation and contributors | Apache-2.0 | PDF reader |
| [MathJax](https://www.mathjax.org) | 3.2.2 | © 2009–2023 The MathJax Consortium | Apache-2.0 | equations |
| [Chart.js](https://www.chartjs.org) | 4.6.1 | © 2014–2024 Chart.js contributors | MIT | charts |
| [d3-array](https://github.com/d3/d3-array), [d3-geo](https://github.com/d3/d3-geo) | 3.2.5, 3.1.2 | © Mike Bostock | ISC | map projections |
| [Excalidraw](https://github.com/excalidraw/excalidraw) | 0.17.6 | © 2020 Excalidraw | MIT | sketches (runs only in the sandboxed sketch frame, read only when used) |
| [React](https://react.dev) and ReactDOM | 18.3.1 | © Meta Platforms, Inc. and affiliates | MIT | the sketch frame |
| Virgil, [Cascadia Code](https://github.com/microsoft/cascadia-code) and [Assistant](https://fonts.google.com/specimen/Assistant), as shipped with Excalidraw 0.17.6 | 0.17.6 | © Excalidraw (Virgil); © Microsoft Corporation (Cascadia Code); © The Assistant Project Authors | SIL Open Font License 1.1 | lettering in sketches |
| [SQLite](https://sqlite.org), WebAssembly build ([@sqlite.org/sqlite-wasm](https://www.npmjs.com/package/@sqlite.org/sqlite-wasm)) | 3.54.1 | SQLite: none (public domain); Emscripten glue: © Emscripten authors | SQLite: public domain; Emscripten: MIT / NCSA; npm package: Apache-2.0 | the project database inside .anabasis packages (3.0 alpha; read only when used) |
| [Yjs](https://github.com/yjs/yjs), with [lib0](https://github.com/dmonad/lib0) | 13.6.33 (lib0 0.2.120) | © 2014 Kevin Jahns | MIT | merging copies of a project edited apart (3.0 alpha; read only when used) |
| [fflate](https://github.com/101arrowz/fflate) | 0.8.3 | © 2023 Arjun Barrett | MIT | packing and unpacking .anabasis packages (3.0 alpha; read only when used) |
| [hash-wasm](https://github.com/Daninet/hash-wasm) (Argon2 only) | 4.12.0 | © Dani Biró | MIT | Argon2id for the project lock (3.0; read only when used) |
| [topojson-client](https://github.com/topojson/topojson-client) | 3.1.0 | © Mike Bostock | ISC | map data decoding |
| [world-atlas](https://github.com/topojson/world-atlas) | 2.0.2 | © Mike Bostock | ISC | country outlines (Crimea assigned to Ukraine; see tools/data) |
| [Natural Earth](https://www.naturalearthdata.com) | 2026 snapshot | — | Public domain | countries, provinces, rivers, lakes, populated places |
| [Alegreya](https://www.huertatipografica.com/en/fonts/alegreya-ht-pro) | 5.3.0 (Fontsource) | © 2011 The Alegreya Project Authors (Juan Pablo del Peral, Huerta Tipográfica) | SIL Open Font License 1.1 | titles and headings |
| [Atkinson Hyperlegible Next](https://www.brailleinstitute.org/freefont/) | 5.3.0 (Fontsource) | © Braille Institute of America | SIL Open Font License 1.1 | interface typeface |
| [Charis SIL](https://software.sil.org/charis/) | 5.3.0 (Fontsource) | © 1997–2022 SIL International | SIL Open Font License 1.1 | reading serif, used when the computer has none of the document fonts (Linux, Android, ChromeOS) |

The CSL styles and locales are distributed unmodified under CC BY-SA 3.0. That license covers those files only; it doesn’t extend to the rest of Anabasis.

The test suite (not part of the app) includes [axe-core](https://github.com/dequelabs/axe-core) 4.14.1, © Deque Systems, under MPL-2.0.
