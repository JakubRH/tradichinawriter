"""Generate the home page (index.html) of the Traditional Chinese writer.

Usage: python3 build_site.py <merged.json> <data_dir> <out_dir> [goatcounter_code]
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_argv, sys.argv = sys.argv, [sys.argv[0], sys.argv[1], sys.argv[2], sys.argv[3]]
out_dir = _argv[3]
GC_CODE = _argv[4] if len(_argv) > 4 else 'tradichinawriter'
import build_pages as bp          # writes the static pages and provides the character data

vocab = [[e['orig'], e['tb'], e['tc'], e['tco'], e['zhuyin'], e['pinyin'], e['simp'], e['pos'], e['def'], ' '.join(e['cls']),
          bp.cats.index(e['cat']) if e['cat'] else -1]
         + ([e['word']] if e['word'] != e['orig'].split('/')[0].translate(str.maketrans('', '', '()（）')) else []) for e in bp.E]
ch = []
for c in bp.char_order:
    ci = bp.char_info[c]
    if ci['level']:
        ch.append([c, ci['level'], bp.zy(ci), bp.py(ci), ci['simp'], ci['meaning'],
                   ' '.join([e['word'] for e in ci['words'] if e['word'] != c][:6])])
js = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))

HTML = r'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Traditional Chinese Character Writer | 繁體字練習 | Stroke Order, Zhuyin & TOCFL</title>
  <meta name="description" content="Free online tool to practice writing Traditional Chinese characters with stroke order animations, zhuyin (bopomofo), pinyin and English definitions. 繁體字筆順練習，含注音、拼音與釋義。TOCFL word lists by level and all __NWORDS__ TBCL words.">
  <link rel="canonical" href="__SITE__/">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="__BRAND__">
  <meta property="og:title" content="Traditional Chinese Character Writer – stroke order, zhuyin and TOCFL words">
  <meta property="og:description" content="Free stroke order animations and writing quiz for Traditional Chinese characters, with zhuyin, pinyin, TOCFL word lists by level and printable worksheets.">
  <meta property="og:url" content="__SITE__/">
  <link rel="icon" type="image/x-icon" href="/favicon.ico">
  <link rel="icon" type="image/svg+xml" href="/favicon.svg">
  <link rel="apple-touch-icon" href="/apple-touch-icon.png">
  <link rel="manifest" href="/manifest.webmanifest">
  <meta name="theme-color" content="#111111">
  <script src="/assets/pwa.js" defer></script>
  <meta name="google-site-verification" content="asZ3RP8n2S6QPjXiuknz8Z9bkDE-5i89V3S4Z8881L4" />
  <script data-goatcounter="https://__GC_CODE__.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>
  <script src="/assets/hanzi-writer.min.js"></script>
  <style>
    * { box-sizing: border-box; }
    body { font-family: system-ui; background: #111; color: #ddd; text-align: center; padding: 20px; margin: 0; }
    h1 { color: #ffd700; margin-bottom: 4px; }
    .subtitle { color: #888; font-size: 15px; margin-bottom: 20px; }
    .subtitle a { color: #aaa; }
    nav.top { display: flex; flex-wrap: wrap; gap: 6px 18px; align-items: center; justify-content: center; padding: 0 0 10px; margin: -6px 0 12px; border-bottom: 1px solid #333; font-size: 15px; }
    nav.top a { color: #bbb; text-decoration: none; }
    @media (max-width: 600px) { body { padding: 14px; } nav.top { gap: 4px 12px; } nav.top a { font-size: 13px; } nav.top a.brand { font-size: 16px; width: 100%; } h1 { font-size: 25px; } .char-display { font-size: 64px; } #info { margin: 8px auto; } button { padding: 11px 16px; margin: 4px; } select { margin: 6px; padding: 9px 12px; font-size: 16px; } }
    nav.top a:hover { color: #ffd700; }
    nav.top a.brand { color: #ffd700; font-weight: 700; font-size: 18px; }
    #browse { max-width: 760px; margin: 30px auto 0; font-size: 16px; line-height: 2; color: #888; }
    #browse a { color: #ffd700; text-decoration: none; margin: 0 4px; }
    #browse a:hover { text-decoration: underline; }

    #writers-container {
      display: flex;
      flex-wrap: wrap;
      justify-content: center;
      gap: 16px;
      margin: 20px auto;
      max-width: 960px;
    }
    .writer-wrap { display: flex; flex-direction: column; align-items: center; }
    .writer-box {
      border: 3px solid #444; background: #222;
      border-radius: 12px; box-shadow: 0 10px 30px rgba(0,0,0,0.5);
    }
    .writer-box.nodata { display: flex; align-items: center; justify-content: center; color: #777; font-size: 15px; }
    .writer-char-label { font-size: 22px; color: #888; margin-top: 6px; }

    button { padding: 14px 24px; margin: 6px; font-size: 18px; background: #222; color: #ffd700; border: 2px solid #ffd700; border-radius: 8px; cursor: pointer; transition: background .15s, color .15s; }
    button:hover { background: #ffd700; color: #111; }
    select { padding: 12px 20px; font-size: 18px; background: #222; color: #ffd700; border: 2px solid #ffd700; border-radius: 8px; margin: 10px; max-width: calc(100vw - 60px); }
    optgroup { color: #888; font-style: normal; }
    optgroup option { color: #ffd700; }

    #info { font-size: 22px; margin: 16px auto; line-height: 1.4; max-width: 700px; }
    .char-display { font-size: 80px; color: #ffd700; margin: 6px 0; }
    .trad    { font-size: 20px; color: #ff8800; margin-bottom: 4px; }
    .trad span { font-size: 15px; color: #a65a00; margin-right: 6px; }
    .pinyin  { font-size: 28px; color: #00ffcc; }
    .pos     { font-size: 16px; color: #66ccff; margin-top: 4px; }
    .zhuyin  { font-size: 22px; color: #66ccff; margin-top: 2px; letter-spacing: 4px; }
    .level   { font-size: 16px; color: #ffaa00; }
    #speak { padding: 4px 12px; font-size: 18px; margin: 0 0 0 10px; vertical-align: middle; border-width: 1px; }

    #quiz-controls { margin: 10px 0; display: none; }
    #quiz-controls button { background: #440044; border-color: #cc44cc; color: #ff88ff; }
    #quiz-controls button:hover { background: #cc44cc; color: #111; }

    #meaning-box { font-size: 19px; color: #ccc; text-align: left; max-width: 650px; margin: 18px auto; line-height: 1.6; }
    #meaning-box ol { margin: 0; padding-left: 1.4em; }
    #meaning-box .extra { color: #999; font-size: 17px; margin-top: 8px; }
    #meaning-box .extra a { color: #ffd700; font-size: 20px; margin-right: 6px; }
    #meaning-box .extra b { color: #ffd700; font-weight: normal; }
  </style>
</head>
<body>
  <nav class="top"><a class="brand" href="/">__BRAND__</a><a href="/tocfl/">TOCFL lists</a><a href="/tbcl/">TBCL levels</a><a href="/topics/">Topics</a><a href="/characters/">Characters</a><a href="/radicals/">Radicals</a><a href="/worksheets/">Worksheets</a><a href="/myths/">Myths</a></nav>
  <h1>Traditional Chinese Character Writer</h1>
  <p class="subtitle">Practice stroke order for __NWORDS__ Traditional Chinese words &amp; __NCH__ characters &nbsp;|&nbsp; 繁體字筆順練習<br>
  Learning Simplified characters for the HSK? Try <a href="https://hskwriter.com">hskwriter.com</a></p>

  <div style="margin:15px 0;">
    <label for="setFilter">Set: </label>
    <select id="setFilter" onchange="applyFilter(true)"></select>
    <span id="categoryFilterWrap" style="display:none;">
      <label for="categoryFilter" id="categoryLabel">Category: </label>
      <select id="categoryFilter" onchange="applyFilter(false)"></select>
    </span>
  </div>

  <div id="info"></div>

  <div class="buttons">
    <button onclick="previous()">← Prev</button>
    <button onclick="next()">Next →</button>
    <button onclick="randomEntry()">🎲 Random</button>
    <button onclick="startQuiz()">✏️ Quiz</button>
  </div>

  <div id="quiz-controls">
    <button onclick="stopQuiz()">⏹ Stop quiz</button>
  </div>

  <div id="writers-container"></div>
  <div id="meaning-box"></div>

  <div id="app-box" style="display:none; margin: 30px auto 0; max-width: 640px;">
    <button id="app-install" style="display:none; font-size:16px; padding:10px 18px;">📱 Install as an app</button>
    <button id="app-save" style="font-size:16px; padding:10px 18px;">⬇ Save for offline</button>
    <div id="app-msg" style="color:#999; font-size:15px; min-height:1.5em;" aria-live="polite"></div>
  </div>

  <div id="browse">
    TOCFL words: <a href="/tocfl/novice/">Novice</a><a href="/tocfl/band-a/">Band A</a><a href="/tocfl/b1/">B1</a><a href="/tocfl/b2/">B2</a><a href="/tocfl/c1/">C1</a><br>
    <a href="/tbcl/">TBCL levels 1–7</a> · <a href="/topics/">Basic words by topic</a> · <a href="/characters/">All characters</a><br>
    <a href="/radicals/">Radicals (部首)</a> · <a href="/worksheets/">Printable worksheets</a> · <a href="/myths/">Chinese myths with zhuyin 🐉</a>
  </div>

  <script>
  // VOCAB: [word, TBCL level (0 = only on the TOCFL list), TOCFL level, position on the TOCFL list, zhuyin, pinyin, simplified (if different), part of speech, meaning, measure words, topic index, form to practise (if not the first)]
  const VOCAB = __VOCAB__;
  // CHARS: [char, TBCL level, zhuyin, pinyin, simplified (if different), meaning, example words]
  const CHARS = __CH__;
  const CATEGORIES = __CATS__;

  const TC_NAME = { N: "TOCFL Novice", A1: "TOCFL A1", A2: "TOCFL A2", B1: "TOCFL B1", B2: "TOCFL B2", C: "TOCFL C1" };
  const POS_EN = __POS__;

  const SETS = [
    { id: "all", label: "All words", kind: "vocab", tb: [0, 1, 2, 3, 4, 5, 6, 7] },
    { group: "TOCFL word list (2023)" },
    { id: "tocflN", label: "Novice (準備級)", kind: "vocab", tc: ["N"] },
    { id: "tocflA1", label: "Level 1 · A1 (入門級)", kind: "vocab", tc: ["A1"] },
    { id: "tocflA2", label: "Level 2 · A2 (基礎級)", kind: "vocab", tc: ["A2"] },
    { id: "tocflA", label: "Everything up to Band A (Novice + A1 + A2)", kind: "vocab", tc: ["N", "A1", "A2"] },
    { id: "tocflB1", label: "Level 3 · B1 (進階級)", kind: "vocab", tc: ["B1"] },
    { id: "tocflB2", label: "Level 4 · B2 (高階級)", kind: "vocab", tc: ["B2"] },
    { id: "tocflC", label: "Level 5 · C1 (流利級)", kind: "vocab", tc: ["C"] },
    { group: "TBCL vocabulary by band" },
    { id: "basic", label: "Basic (基礎) · levels 1–3, with topics", kind: "vocab", tb: [1, 2, 3], topics: true },
    { id: "intermediate", label: "Intermediate (進階) · levels 4–5", kind: "vocab", tb: [4, 5] },
    { id: "advanced", label: "Advanced (精熟) · levels 6–7", kind: "vocab", tb: [6, 7] },
    { group: "TBCL vocabulary by level" },
    ...[1, 2, 3, 4, 5, 6, 7].map(l => ({ id: "tbcl" + l, label: "TBCL Level " + l, kind: "vocab", tb: [l], topics: l <= 3 })),
    { group: "✍️ Single characters (TBCL list)" },
    ...[1, 2, 3, 4, 5, 6, 7].map(l => ({ id: "ch" + l, label: "Characters Level " + l, kind: "ch", tb: [l] })),
  ];

  function isCJK(ch) {
    const cp = ch.codePointAt(0);
    return (cp >= 0x4E00 && cp <= 0x9FFF) || (cp >= 0x3400 && cp <= 0x4DBF) || (cp >= 0x20000 && cp <= 0x2A6DF)
        || (cp >= 0xF900 && cp <= 0xFAFF) || (cp >= 0x2F800 && cp <= 0x2FA1F);
  }

  const vocabEntries = VOCAB.map(r => ({
    kind: "vocab", word: r[0], tb: r[1], tc: r[2], tco: r[3], zhuyin: r[4], pinyin: r[5], simp: r[6], pos: r[7], def: r[8], cls: r[9], cat: r[10],
    base: r[11] || r[0].split("/")[0].replace(/[()（）]/g, "").trim(),
  }));
  vocabEntries.forEach(e => { e.chars = [...e.base].filter(isCJK); });
  const chEntries = CHARS.map(r => ({
    kind: "ch", word: r[0], base: r[0], tb: r[1], zhuyin: r[2], pinyin: r[3], simp: r[4], def: r[5], examples: r[6] ? r[6].split(" ") : [], chars: [r[0]],
  }));

  let writers = [];
  let filteredEntries = [];
  let currentIndex = 0;
  let quizActive = false;
  let quizCharIndex = 0;
  let catMode = null;   // "topic" | null

  function setById(id) { return SETS.find(s => s.id === id) || SETS[0]; }
  function entriesOf(set) {
    if (set.kind === "ch") return chEntries.filter(e => set.tb.includes(e.tb));
    if (set.tc) return vocabEntries.filter(e => set.tc.includes(e.tc)).sort((a, b) => a.tco - b.tco);
    return vocabEntries.filter(e => set.tb.includes(e.tb));
  }

  // Populate the set selector with counts
  (function buildSetSelect() {
    const sel = document.getElementById("setFilter");
    let parent = sel;
    SETS.forEach(s => {
      if (s.group) { parent = document.createElement("optgroup"); parent.label = s.group; sel.appendChild(parent); return; }
      const opt = document.createElement("option");
      opt.value = s.id;
      opt.textContent = `${s.label} (${entriesOf(s).length})`;
      parent.appendChild(opt);
    });
  })();

  function populateCategoryFilter(set, keep) {
    const wrap = document.getElementById("categoryFilterWrap");
    const sel = document.getElementById("categoryFilter");
    const base = entriesOf(set);
    if (!set.topics) { wrap.style.display = "none"; catMode = null; return base; }
    catMode = "topic";
    const names = CATEGORIES;
    const counts = new Array(names.length).fill(0);
    base.forEach(e => { if (e.cat >= 0) counts[e.cat]++; });
    const prev = keep ? sel.value : "All";
    sel.innerHTML = `<option value="All">All categories (${base.length})</option>`;
    names.forEach((n, i) => {
      if (!counts[i]) return;
      const opt = document.createElement("option");
      opt.value = String(i);
      opt.textContent = `${n} (${counts[i]})`;
      sel.appendChild(opt);
    });
    sel.value = [...sel.options].some(o => o.value === prev) ? prev : "All";
    wrap.style.display = "inline";
    return base;
  }

  function applyFilter(setChanged, startIndex) {
    const set = setById(document.getElementById("setFilter").value);
    let entries = populateCategoryFilter(set, !setChanged);
    const cv = document.getElementById("categoryFilter").value;
    if (catMode && cv && cv !== "All") {
      entries = entries.filter(e => e.cat === Number(cv));
    }
    filteredEntries = entries;
    currentIndex = Math.min(startIndex || 0, Math.max(0, entries.length - 1));
    if (filteredEntries.length) showCurrent();
  }

  function saveState() {
    const p = new URLSearchParams();
    p.set("set", document.getElementById("setFilter").value);
    const cv = document.getElementById("categoryFilter").value;
    if (catMode && cv && cv !== "All") p.set("cat", cv);
    p.set("i", currentIndex + 1);
    history.replaceState(null, "", "#" + p.toString());
  }

  function destroyWriters() {
    writers.forEach(w => { try { w.cancelQuiz(); } catch (e) {} });
    writers = [];
    document.getElementById("writers-container").innerHTML = "";
    quizActive = false;
  }

  function boxSize() {
    const avail = Math.min(window.innerWidth, 960) - 40;
    return Math.max(200, Math.min(300, avail));
  }

  function createWriters(chars) {
    destroyWriters();
    const container = document.getElementById("writers-container");
    const size = boxSize();
    chars.forEach((ch, idx) => {
      const wrap = document.createElement("div");
      wrap.className = "writer-wrap";
      const box = document.createElement("div");
      box.className = "writer-box";
      box.id = "writer-" + idx;
      box.style.width = box.style.height = size + "px";
      const label = document.createElement("div");
      label.className = "writer-char-label";
      label.textContent = ch;
      wrap.appendChild(box);
      wrap.appendChild(label);
      container.appendChild(wrap);
      const w = HanziWriter.create("writer-" + idx, ch, {
        width: size, height: size, padding: 15,
        showOutline: true,
        strokeColor: "#ffd700",
        radicalColor: "#ff6666",
        outlineColor: "#555",
        drawingColor: "#00ffcc",
        showHintAfterMisses: 2,
        highlightOnComplete: true,
        leniency: 0.9,
        onLoadCharDataError: () => { box.classList.add("nodata"); box.textContent = "no stroke data for " + ch; }
      });
      writers.push(w);
    });
  }

  function esc(s) { return String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }

  function posLabel(pos) {
    return [...new Set(pos.split("/").map(p => POS_EN[p.trim()] || p.trim()))].join(", ");
  }

  function showCurrent() {
    stopQuiz();
    const e = filteredEntries[currentIndex];
    let tag;
    if (e.kind === "ch") tag = "TBCL Level " + e.tb + " character";
    else tag = [e.tc ? TC_NAME[e.tc] : "", e.tb ? "TBCL " + e.tb : "", e.cat >= 0 ? CATEGORIES[e.cat] : ""].filter(Boolean).join(" · ");
    document.getElementById("info").innerHTML = `
      Position <strong>${currentIndex + 1}/${filteredEntries.length}</strong>
      <span class="level">(${esc(tag)})</span><br><br>
      <div class="char-display">${esc(e.word)}</div>
      ${e.word.includes("/") || e.word !== e.base ? `<div class="trad"><span>writing</span>${esc(e.base)}</div>` : ""}
      <div class="pinyin">${esc(e.pinyin)}${ttsVoice ? `<button id="speak" onclick="speak()" title="Listen (S)">🔊</button>` : ""}</div>
      ${e.zhuyin ? `<div class="zhuyin">${esc(e.zhuyin)}</div>` : ""}
      ${e.pos ? `<div class="pos">${esc(posLabel(e.pos))}</div>` : ""}
    `;
    let html = esc(e.def || "");
    if (e.cls) html += `<div class="extra">Measure word: <b>${esc(e.cls.split(" ").join(" · "))}</b></div>`;
    if (e.simp) html += `<div class="extra">Simplified: <b>${esc(e.simp)}</b></div>`;
    if (e.kind === "ch" && e.examples.length) html += `<div class="extra">In words: <b>${esc(e.examples.join(" · "))}</b></div>`;
    html += `<div class="extra">Character pages: ${[...new Set(e.chars)].map(c => `<a href="/char/${c}/">${c}</a>`).join(" ")}</div>`;
    document.getElementById("meaning-box").innerHTML = html;
    createWriters(e.chars);
    saveState();
  }

  function next()        { if (filteredEntries.length) { currentIndex = (currentIndex + 1) % filteredEntries.length; showCurrent(); } }
  function previous()    { if (filteredEntries.length) { currentIndex = (currentIndex - 1 + filteredEntries.length) % filteredEntries.length; showCurrent(); } }
  function randomEntry() { if (filteredEntries.length) { currentIndex = Math.floor(Math.random() * filteredEntries.length); showCurrent(); } }

  function startQuiz() {
    if (!writers.length) return;
    stopQuiz();
    quizActive = true;
    quizCharIndex = 0;
    document.getElementById("quiz-controls").style.display = "block";
    quizNextChar();
  }

  function quizNextChar() {
    if (!quizActive || quizCharIndex >= writers.length) {
      if (quizActive) setTimeout(() => { if (quizActive) stopQuiz(); }, 1000);
      return;
    }
    writers[quizCharIndex].quiz({
      onComplete: function() { quizCharIndex++; quizNextChar(); }
    });
  }

  function stopQuiz() {
    quizActive = false;
    writers.forEach(w => { try { w.cancelQuiz(); } catch (e) {} });
    document.getElementById("quiz-controls").style.display = "none";
  }

  // Pronunciation via the browser's own Mandarin voice (button only appears if one exists)
  let ttsVoice = null;
  function pickVoice() {
    if (!("speechSynthesis" in window)) return;
    const vs = speechSynthesis.getVoices();
    const v = vs.find(v => /^zh[-_]TW/i.test(v.lang)) || vs.find(v => /^(zh|cmn)/i.test(v.lang) && !/HK|yue/i.test(v.lang));
    const had = !!ttsVoice;
    ttsVoice = v || null;
    if (!had && ttsVoice && filteredEntries.length) showCurrent();
  }
  function speak() {
    if (!ttsVoice || !filteredEntries.length) return;
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(filteredEntries[currentIndex].base);
    u.voice = ttsVoice; u.lang = ttsVoice.lang; u.rate = 0.8;
    speechSynthesis.speak(u);
  }
  if ("speechSynthesis" in window) { speechSynthesis.onvoiceschanged = pickVoice; }

  document.addEventListener("keydown", e => {
    if (e.target.tagName === "SELECT") return;
    if (e.key === "ArrowRight") next();
    if (e.key === "ArrowLeft")  previous();
    if (e.key === "r" || e.key === "R") randomEntry();
    if (e.key === "q" || e.key === "Q") startQuiz();
    if (e.key === "s" || e.key === "S") speak();
  });

  // Restore set / category / position from the URL (#set=basic&cat=5&i=12)
  (function init() {
    const p = new URLSearchParams(location.hash.slice(1));
    const setSel = document.getElementById("setFilter");
    // #w=愛好 opens a given word (from the character pages); without a set it opens the word's own level
    const w = p.get("w");
    let setId = p.get("set");
    const isW = e => e.base === w || e.word.split("/").includes(w);
    if (w && !setId) {
      const v = vocabEntries.find(e => e.base === w) || vocabEntries.find(isW);
      const h = chEntries.find(e => e.word === w);
      setId = v ? (v.tb ? "tbcl" + v.tb : "tocfl" + v.tc) : (h ? "ch" + h.tb : null);
    }
    if (setId && SETS.some(s => s.id === setId)) setSel.value = setId;
    else setSel.value = "basic";
    populateCategoryFilter(setById(setSel.value), false);
    const catSel = document.getElementById("categoryFilter");
    if (p.get("cat") && [...catSel.options].some(o => o.value === p.get("cat"))) catSel.value = p.get("cat");
    applyFilter(false, Math.max(0, (parseInt(p.get("i"), 10) || 1) - 1));
    if (w) {
      let k = filteredEntries.findIndex(e => e.base === w);
      if (k < 0) k = filteredEntries.findIndex(isW);
      if (k >= 0 && k !== currentIndex) { currentIndex = k; showCurrent(); }
    }
    pickVoice();
  })();
  </script>

  <!-- SEO text block -->
  <div style="max-width:700px; margin:40px auto 20px; color:#555; font-size:14px; line-height:1.7; text-align:left;">
    <h2 style="color:#666; font-size:16px;">Traditional Chinese Character Writing Practice</h2>
    <p>
      This free tool helps you practice writing Traditional Chinese characters (繁體字) as used in Taiwan and Hong Kong and in the TOCFL exam.
      Each word is presented with animated stroke order, zhuyin (bopomofo), pinyin, an English definition and its Simplified form for comparison.
    </p>
    <p>
      The vocabulary covers the TOCFL word list (2023) from Novice to Level 5 and all __NTBCL__ words of the Taiwan Benchmarks for the Chinese Language (TBCL, 臺灣華語文能力基準)
      in seven levels: Basic (基礎), Intermediate (進階) and Advanced (精熟). The basic words are also grouped by topic.
    </p>
    <p>
      Use the interactive quiz mode to write each character in your browser and get instant stroke-by-stroke feedback, or print a worksheet and practise on paper.
    </p>
    <p style="color:#444;">
      Sources: word and character levels from the TBCL (National Academy for Educational Research, Taiwan) and the TOCFL 2023 word list; definitions based on CC-CEDICT (CC BY-SA 4.0);
      stroke data from Hanzi Writer / Make Me a Hanzi. This is an independent site, not affiliated with the TOCFL Steering Committee.
    </p>
    <p style="color:#444;">
      Keywords: traditional Chinese writing practice, stroke order, zhuyin, bopomofo, TOCFL vocabulary, TBCL, 繁體字, 筆順, 注音, learn to write Chinese characters, Chinese handwriting online
    </p>
  </div>
</body>
</html>
'''

html = (HTML.replace('__VOCAB__', js(vocab)).replace('__CH__', js(ch)).replace('__CATS__', js(bp.cats)).replace('__POS__', js(bp.POS_EN))
        .replace('__GC_CODE__', GC_CODE).replace('__SITE__', bp.SITE).replace('__BRAND__', bp.BRAND).replace('__NWORDS__', f'{bp.NW:,}')
        .replace('__NTBCL__', f'{bp.NW:,}').replace('__NCH__', f'{len(bp.char_order):,}'))
open(os.path.join(out_dir, 'index.html'), 'w', encoding='utf-8').write(html)
print('index.html', os.path.getsize(os.path.join(out_dir, 'index.html')), 'bytes;', len(vocab), 'entries;', len(ch), 'characters')
