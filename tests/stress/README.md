# Stress tests

Part 6 of the 3.0 design: what Anabasis must survive before a release. Each is a script:

    python tests/stress/<name>.py [--browser chromium|firefox|webkit] [--quick]

`--quick` runs a smaller version for trying a change; the numbers that count come from a full run. Results go to the
console and to `tests/out/stress-<browser>.json`. The **Stress tests** workflow runs every test in Chromium, Firefox
and WebKit, one job each, when these files change, every Monday, before a release to `main`, and by hand; each
job's result and figures are in its annotations.

| Script | Passes when |
|---|---|
| `two_devices.py` | 50 rounds of merging two browsers' edits lose and garble nothing, and the copies end the same |
| `old_files.py` | a file from every release ever published opens, saves as `.anabasis` and opens again with nothing lost |
| `crash_save.py` | killed 100 times mid-save, it always reopens whole, and the project file is never half-written |
| `offline.py` | with the network down, hanging, flaky or slow, no lookup hangs, messages are plain, earlier results are kept |
| `storage.py` | a warning at four-fifths full; a calm message when full; nothing lost; a cleared store is written again |
| `giant_book.py` | 1,000,000 words, 5,000 sources, 10,000 notes, 500 pictures: opens under 3 s, saves under 5 s, no typing pause over 50 ms |
| `pictures.py` | 300 photos (500 MB) open and save; `--photos 90` (150 MB) stays under 1.5 GB of memory |
| `marathon.py` | eight hours of work, sped up: no slowdown, memory level, every word kept |

`pkg.py` writes `.anabasis` packages from Python for fixtures too big to build in a page; `report.py` turns a result
into the workflow's annotation and summary.
