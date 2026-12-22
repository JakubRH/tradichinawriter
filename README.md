# Traditional Chinese Character Writer

Static site for practising Traditional Chinese handwriting with stroke-order animation and a writing quiz ([Hanzi Writer](https://hanziwriter.org)).

## Content

- **TOCFL word list (2023):** 7,517 entries from Novice to Level 5, one practice set per level plus a combined set up to Band A.
- **TBCL word list:** 14,425 words of the Taiwan Benchmarks for the Chinese Language in seven levels; the basic band (levels 1–3) is also grouped by topic.
- **Characters:** the 3,100 entries of the TBCL character list by level, as practice sets of single characters.
- Every entry shows zhuyin, pinyin, meaning, measure words, part of speech where available and the Simplified form when it differs.
- **State in the URL:** `#set=tocflA&i=4` or `#set=basic&cat=5` reopens the same set and position; `#w=<word>` opens a word.
- **Pronunciation:** a 🔊 button appears when the browser has a Mandarin voice; a Taiwan voice (zh-TW) is preferred.

Keyboard: ← / → previous / next, R random, Q quiz, S speak.

## Static pages

- `/tocfl/…`, `/tbcl/level-1/` … `/tbcl/level-7/`, `/topics/…`: word lists.
- `/characters/…` and `/char/<character>/`: stroke-order animation, quiz, step-by-step diagram, readings, radical, components, origin and words.
- `/radicals/` and `/radical/<radical>/`.
- `/worksheets/`: printable A4 practice sheets, plus `/worksheets/custom/#你好` for any characters.
- `/myths/`: 17 myths and legends in easy Traditional Chinese with switchable zhuyin or pinyin, English, key words and audio.
- `/strokes/`, `/glyph/`: SVG diagrams used by the pages.
- `sitemap.xml`, `robots.txt`, `404.html`, `.nojekyll`.

## App (PWA)

The site can be installed from the browser and works offline. `sw.js` keeps the writer and visited pages; the button on the home page saves the stroke data (`/offline/strokes-basic.json`, then `strokes-rest.json`), the myths and the TOCFL Band A lists. With a connection, pages always load from the network first. Hanzi Writer 3.7.3 (MIT) is served from `/assets/`.

## Rebuilding

Run from the repository root. The site has no build step at runtime.

```bash
bash tools/fetch_sources.sh                                  # creates ./data (not committed)
python3 tools/build_data.py data merged.json                 # merge vocabulary and levels
python3 tools/build_site.py merged.json data .               # index.html and all static pages
python3 tools/build_pwa.py merged.json data .                # manifest, icons, service worker, offline packs
```

- `tools/site_vocab.json`: words, zhuyin, pinyin, English and topics. `build_data.py` holds the corrections applied to it.
- `tools/stories_tw.py`: Traditional edition of the stories in `myths_data.py` (conversion fixes and readings used in Taiwan).

## Known limits

- 31 characters have no stroke data in Hanzi Writer (for example 痠, 嚐, 鍍); their pages show the character without animation.
- Stroke data follows Make Me a Hanzi. For a few characters the stroke order or form can differ from the Taiwan Ministry of Education standard.

## Sources and licences

- Levels: TBCL (National Academy for Educational Research, Taiwan) and the TOCFL 2023 word list, via [ivankra/tocfl](https://github.com/ivankra/tocfl).
- English definitions: based on [CC-CEDICT](https://www.mdbg.net/chinese/dictionary?page=cedict) (CC BY-SA 4.0); they stay under that licence.
- Radicals, components and origins: [Make Me a Hanzi](https://github.com/skishore/makemeahanzi) (LGPL).
- Stroke data, diagrams and glyphs: [hanzi-writer-data](https://github.com/chanind/hanzi-writer-data) (Arphic Public License).
- Script conversion and readings at build time: [OpenCC](https://github.com/yichen0831/opencc-python) (Apache 2.0) and [pypinyin](https://github.com/mozillazg/python-pinyin) (MIT).
