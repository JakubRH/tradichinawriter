"""Generate static, indexable subpages next to the main app.

Usage: python3 build_pages.py <merged.json> <data_dir> <out_dir> [site_url] [goatcounter_code]

Writes:
  tocfl/ and tocfl/<level>/          TOCFL word lists (2023 version)
  tbcl/ and tbcl/level-<n>/          TBCL word lists, levels 1-7
  topics/ and topics/<topic>/        topics of the TBCL basic band (levels 1-3)
  characters/, characters/level-<n>/ and char/<c>/
  radicals/ and radical/<r>/, worksheets/, myths/
  strokes/, glyph/                   SVG diagrams
  assets/*.css, sitemap.xml, robots.txt, 404.html, .nojekyll
"""
import collections, datetime, html, json, os, re, sys, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import opencc
from strokes_svg import strokes_grid, strokes_row, glyph
from zhuyin import p2z, Z2P, syllables

merged_path, data_dir, out = sys.argv[1:4]
SITE = (sys.argv[4] if len(sys.argv) > 4 else 'https://tradichinawriter.com').rstrip('/')
GC_CODE = sys.argv[5] if len(sys.argv) > 5 else 'tradichinawriter'
TODAY = datetime.date.today().isoformat()
BRAND = 'Tradi China Writer'

merged = json.load(open(merged_path, encoding='utf-8'))
E = merged['entries']
t2s = opencc.OpenCC('t2s').convert
esc = html.escape
q = urllib.parse.quote
CJK = re.compile('[㐀-鿿]')

TC_ORDER = ['N', 'A1', 'A2', 'B1', 'B2', 'C']
TC_LABEL = {'N': 'TOCFL Novice', 'A1': 'TOCFL Level 1 (A1)', 'A2': 'TOCFL Level 2 (A2)', 'B1': 'TOCFL Level 3 (B1)',
            'B2': 'TOCFL Level 4 (B2)', 'C': 'TOCFL Level 5 (C1)'}
TC_SHORT = {'N': 'Novice', 'A1': 'A1', 'A2': 'A2', 'B1': 'B1', 'B2': 'B2', 'C': 'C1'}
TC_ZH = {'N': '準備級', 'A1': '入門級', 'A2': '基礎級', 'B1': '進階級', 'B2': '高階級', 'C': '流利級'}
TC_SLUG = {'N': 'novice', 'A1': 'a1', 'A2': 'a2', 'B1': 'b1', 'B2': 'b2', 'C': 'c1'}
TC_BAND = {'N': 'Novice', 'A1': 'Band A', 'A2': 'Band A', 'B1': 'Band B', 'B2': 'Band B', 'C': 'Band C'}
TB_BAND = {1: 'Basic 基礎', 2: 'Basic 基礎', 3: 'Basic 基礎', 4: 'Intermediate 進階', 5: 'Intermediate 進階', 6: 'Advanced 精熟', 7: 'Advanced 精熟'}
POS_EN = {'N': 'n.', 'V': 'v.', 'Vi': 'v. (no object)', 'V-sep': 'v. (separable)', 'Vs': 'adj. / state v.', 'Vst': 'state v.', 'Vs-attr': 'adj. (before noun)',
          'Vs-pred': 'adj. (predicate)', 'Vs-sep': 'state v. (separable)', 'Vaux': 'modal v.', 'Vp': 'change v.', 'Vpt': 'change v.', 'Vp-sep': 'change v. (separable)',
          'Adv': 'adv.', 'Conj': 'conj.', 'Prep': 'prep.', 'M': 'measure word', 'Ptc': 'particle', 'Det': 'determiner'}
cats = sorted({e['cat'] for e in E if e['cat']})
cat_en = lambda c: c.split(' (')[0]
cat_zh = lambda c: c.split(' (')[1].rstrip(')')


def slug(c):
    return re.sub(r'[^a-z0-9]+', '-', cat_en(c).lower()).strip('-')


def url(path):
    return SITE + q(path)


def pos_txt(p):
    return ', '.join(dict.fromkeys(POS_EN.get(x.strip(), x.strip()) for x in p.split('/') if x.strip()))


def short_def(d, n=70):
    if len(d) <= n:
        return d
    cut = d[:n].rsplit(',', 1)[0]
    if len(cut) < 15:
        cut = d[:n].rsplit(' ', 1)[0]
    if cut.count('(') > cut.count(')'):
        cut = cut[:cut.rindex('(')].rstrip(' ,') or d[:n]
    return cut + '…'


def gloss_short(d, n=30):
    g = re.sub(r'\([^)]*\)', '', d)
    g = next((x.strip(' .') for x in re.split(r'[;,]', g) if x.strip(' .')), '')
    return g if len(g) <= n else g[:n].rsplit(' ', 1)[0]


def lv_txt(e):
    return ' · '.join(x for x in ((TC_SHORT[e['tc']] if e['tc'] == 'N' else f'TOCFL {TC_SHORT[e["tc"]]}') if e['tc'] else '', f'TBCL {e["tb"]}' if e['tb'] else '') if x)


# ---------- character data ----------
char_level = {c['char']: c['level'] for c in merged['chars']}
mmah = {}
for line in open(os.path.join(data_dir, 'mmah.txt'), encoding='utf-8'):
    d = json.loads(line)
    mmah[d['character']] = d
RANK = {'N': 0, 'A1': 1, 'A2': 2, 'B1': 3, 'B2': 4.2, 'C': 5.5}
rank = lambda e: min(e['tb'] or 9, (RANK[e['tc']] + .5) if e['tc'] else 9)

words_by_char = collections.defaultdict(list)
readings = collections.defaultdict(collections.Counter)
seen = set()
for e in sorted(E, key=lambda e: (rank(e), e['tb'] or 9, e['id'])):
    key = (e['word'], e['pinyin'])
    zy = syllables(e['zhuyin'].split(' / ')[0])
    if len(zy) == len(CJK.findall(e['word'])):
        for c, z in zip(CJK.findall(e['word']), zy):
            if not z.startswith('˙') and not (c in '一不' and len(e['word']) > 1):
                readings[c][z] += 8 - min(7, int(rank(e)))
    if key in seen:
        continue
    seen.add(key)
    for c in dict.fromkeys(CJK.findall(e['word'])):
        words_by_char[c].append(e)
char_order = [c['char'] for c in merged['chars']]
extra = [c for c in sorted((c for c in words_by_char if c not in char_level), key=lambda c: rank(words_by_char[c][0]))]
char_order += extra


def load_strokes(c):
    f = os.path.join(data_dir, 'hwd', 'package', c + '.json')
    return json.load(open(f, encoding='utf-8')) if os.path.exists(f) else None


char_info = {}
for c in char_order:
    own = sorted([e for e in E if e['word'] == c], key=lambda e: (rank(e), e['id']))
    m = mmah.get(c, {})
    zs = [z for e in own for z in re.findall(r'˙?[ㄅ-ㄩ]+[ˊˇˋ]?', e['zhuyin'].split(' / ')[0])[:1]]
    zs = list(dict.fromkeys(zs + [z for z, n in readings[c].most_common(3) if n >= 3])) or [z for z, _ in readings[c].most_common(1)]
    if not zs:
        zs = [p2z(p) for p in m.get('pinyin', [])[:1]]
    zs = zs[:3]
    meaning = '; '.join(dict.fromkeys(short_def(e['def'], 90) for e in own if e['def'])) if own else (m.get('definition') or '')
    sd = load_strokes(c)
    simp = t2s(c)
    char_info[c] = {'level': char_level.get(c), 'zhuyin': zs, 'pinyin': [Z2P.get(z, '') for z in zs], 'meaning': meaning,
                    'simp': simp if simp != c else '', 'strokes': len(sd['strokes']) if sd else None, 'radical': m.get('radical'),
                    'decomp': m.get('decomposition'), 'etym': m.get('etymology'), 'words': words_by_char[c], 'sd': sd}
py = lambda ci: ' / '.join(ci['pinyin'])
zy = lambda ci: ' / '.join(ci['zhuyin'])


def rad_gloss(r):
    return (mmah.get(r, {}).get('definition') or '').split(';')[0].split(',')[0].strip()


def char_links(word):
    return ''.join(f'<a href="/char/{c}/">{esc(c)}</a>' if c in char_info else esc(c) for c in word)


# ---------- page template ----------
GC = f'<script data-goatcounter="https://{GC_CODE}.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>'
NAV = (f'<nav class="top"><a class="brand" href="/">{BRAND}</a>'
       '<a href="/">Practice</a><a href="/tocfl/">TOCFL lists</a><a href="/tbcl/">TBCL levels</a><a href="/topics/">Topics</a>'
       '<a href="/characters/">Characters</a><a href="/radicals/">Radicals</a>'
       '<a href="/worksheets/">Worksheets</a><a href="/myths/">Myths</a></nav>')
FOOT = ('<footer><p><a href="/">Practice writing</a> · <a href="/tocfl/">TOCFL word lists</a> · <a href="/tbcl/">TBCL levels</a> · '
        '<a href="/topics/">Topics</a> · <a href="/characters/">All characters</a> · <a href="/radicals/">Radicals</a> · '
        '<a href="/worksheets/">Printable worksheets</a> · <a href="/myths/">Chinese myths</a></p>'
        '<p>Learning Simplified characters? Try <a href="https://hskwriter.com">hskwriter.com</a></p>'
        '<p class="src">An independent study site, not affiliated with the TOCFL Steering Committee (SC-TOP) or NAER. '
        'Word and character levels: TBCL (National Academy for Educational Research) and the TOCFL 2023 word list. '
        'Definitions: based on CC-CEDICT (CC BY-SA 4.0). Character components and etymology: Make Me a Hanzi (LGPL). '
        'Stroke data: Hanzi Writer; the stroke order of a few characters can differ from the Taiwan Ministry of Education standard.</p></footer>')

def page(path, title, desc, body, crumbs, extra='', head=''):
    bc = [{'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': url(p)} for i, (n, p) in enumerate(crumbs)]
    ld = json.dumps({'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': bc}, ensure_ascii=False)
    crumb_html = ' › '.join(f'<a href="{p}">{esc(n)}</a>' for n, p in crumbs[:-1]) + (f' › <span>{esc(crumbs[-1][0])}</span>' if crumbs else '')
    doc = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url(path)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{BRAND}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url(path)}">
<link rel="icon" type="image/x-icon" href="/favicon.ico">
<link rel="icon" type="image/svg+xml" href="/favicon.svg">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/manifest.webmanifest">
<meta name="theme-color" content="#111111">
<script src="/assets/pwa.js" defer></script>
<link rel="stylesheet" href="/assets/pages.css">
<script type="application/ld+json">{ld}</script>
{head}
{GC}
</head>
<body>
{NAV}
<main>
<p class="crumbs">{crumb_html}</p>
{body}
</main>
{FOOT}
{extra}
</body>
</html>
'''
    f = os.path.join(out, path.strip('/'), 'index.html') if path != '/404' else os.path.join(out, '404.html')
    os.makedirs(os.path.dirname(f), exist_ok=True)
    open(f, 'w', encoding='utf-8').write(doc)
    if path != '/404':
        sitemap.append(path)


sitemap = []
HOME = ('Home', '/')



def word_table(entries, show_cat=False, level='both'):
    head = '<tr><th class="m0">#</th><th>Word</th><th>Zhuyin</th><th>Pinyin</th><th class="m0">Type</th><th>Meaning</th><th class="m0">Simplified</th><th>' + \
           {'tocfl': 'TBCL', 'tbcl': 'TOCFL', 'both': 'Level'}[level] + '</th>' + ('<th>Topic</th>' if show_cat else '') + '</tr>'
    rows = []
    for i, e in enumerate(entries, 1):
        lv = {'tocfl': str(e['tb'] or ''), 'tbcl': TC_SHORT.get(e['tc'], ''), 'both': lv_txt(e)}[level]
        c = f'<td><a href="/topics/{slug(e["cat"])}/">{esc(cat_en(e["cat"]))}</a></td>' if e['cat'] else '<td></td>'
        rows.append(f'<tr><td class="n">{i}</td><td class="w">{char_links(e["orig"])}</td><td class="zy">{esc(e["zhuyin"])}</td><td class="py">{esc(e["pinyin"])}</td>'
                    f'<td class="pos">{esc(pos_txt(e["pos"]))}</td><td>{esc(short_def(e["def"]))}</td><td class="tr">{esc(e["simp"])}</td>'
                    f'<td class="lv">{lv}</td>{c if show_cat else ""}</tr>')
    return f'<div class="tbl"><table class="words">{head}{"".join(rows)}</table></div>'


def switch(current, items):
    return '<p class="switch">' + ' '.join(f'<span>{l}</span>' if k == current else f'<a href="{h}">{l}</a>' for k, l, h in items) + '</p>'


# ---------- TOCFL lists ----------
tocfl = {l: sorted([e for e in E if e['tc'] == l], key=lambda e: e['tco']) for l in TC_ORDER}
NT = sum(map(len, tocfl.values()))
bandA = tocfl['A1'] + tocfl['A2']
items = [(l, TC_LABEL[l].replace('TOCFL ', ''), f'/tocfl/{TC_SLUG[l]}/') for l in TC_ORDER]
items.insert(1, ('band-a', 'Band A (all)', '/tocfl/band-a/'))
cards = ''.join(f'<li><a href="{h}">{l}</a> <span>{len(bandA) if k == "band-a" else len(tocfl[k]):,}</span></li>' for k, l, h in items)
body = ('<h1>TOCFL vocabulary lists <small>華語文能力測驗 · 2023 word list</small></h1>'
        f'<p>The TOCFL is Taiwan’s Mandarin proficiency test and uses Traditional characters. Its official vocabulary list (2023 version) has <b>{NT:,} entries</b>, '
        'sorted from Novice up to Level 5. Every word here has zhuyin, pinyin, an English meaning and stroke order practice.</p>'
        f'<ul class="cats">{cards}</ul>'
        '<h2>Which list do I need?</h2><div class="tbl"><table class="words"><tr><th>Test</th><th>Levels</th><th>CEFR</th><th>Words on the list</th></tr>'
        f'<tr><td>Novice 準備級</td><td>Novice 1 and 2</td><td>below A1</td><td>{len(tocfl["N"])}</td></tr>'
        f'<tr><td>Band A</td><td>Level 1 入門級, Level 2 基礎級</td><td>A1, A2</td><td>{len(bandA)} (plus the Novice words)</td></tr>'
        f'<tr><td>Band B</td><td>Level 3 進階級, Level 4 高階級</td><td>B1, B2</td><td>{len(tocfl["B1"]) + len(tocfl["B2"]):,} more</td></tr>'
        f'<tr><td>Band C</td><td>Level 5 流利級 and above</td><td>C1 and above</td><td>{len(tocfl["C"]):,} more</td></tr></table></div>'
        '<p class="note">Each list contains only the words that are new at that level. Taiwan also has a broader reference list, the <a href="/tbcl/">TBCL</a>, with seven levels.</p>')
page('/tocfl/', f'TOCFL vocabulary list – all {NT:,} words by level with zhuyin & pinyin | {BRAND}',
     f'Complete TOCFL word list (2023) by level: Novice, Band A (A1, A2), Band B (B1, B2) and Band C, {NT:,} words with zhuyin, pinyin, English and stroke order.',
     body, [HOME, ('TOCFL', '/tocfl/')])


def tocfl_page(k, ents, label, zh, h, app, intro):
    b = (f'<h1>{label} vocabulary list <small>{zh} · 2023 word list</small></h1>{switch(k, items)}{intro}'
         f'<p><a class="btn" href="/#set={app}">✏️ Practise these words</a></p>' + word_table(ents, level='tocfl'))
    page(h, f'{label} vocabulary list – {len(ents):,} words with zhuyin, pinyin & stroke order | {BRAND}',
         f'{label} ({zh}) word list: {len(ents):,} Traditional Chinese words such as {"、".join(e["word"] for e in ents[:8])}, with zhuyin, pinyin, meaning and stroke order practice.',
         b, [HOME, ('TOCFL', '/tocfl/'), (label.replace('TOCFL ', ''), h)])


tocfl_page('band-a', bandA, 'TOCFL Band A', '入門基礎級', '/tocfl/band-a/', 'tocflA',
           f'<p>TOCFL Band A covers Level 1 (A1) and Level 2 (A2). The official list adds <b>{len(bandA)} words</b> at these two levels. '
           f'They build on the <a href="/tocfl/novice/">{len(tocfl["N"])} Novice words</a>, so learn those first; the practice set below includes all three lists.</p>')
total = 0
for l in TC_ORDER:
    total += len(tocfl[l])
    tocfl_page(l, tocfl[l], TC_LABEL[l], TC_ZH[l], f'/tocfl/{TC_SLUG[l]}/', 'tocfl' + l,
               f'<p>The official TOCFL list has <b>{len(tocfl[l]):,} words</b> for {TC_LABEL[l].replace("TOCFL ", "")} ({TC_BAND[l]})'
               + (f', which brings the total to <b>{total:,}</b> including the levels below' if l != 'N' else '')
               + '. Click any character to see its stroke order animation and write it yourself.</p>')

# ---------- TBCL lists ----------
tbcl = {n: [e for e in E if e['tb'] == n] for n in range(1, 8)}
NW = sum(map(len, tbcl.values()))
NC = sum(not c['alt'] for c in merged['chars'])
clv = collections.Counter(c['level'] for c in merged['chars'] if not c['alt'])
titems = [(n, f'Level {n}', f'/tbcl/level-{n}/') for n in range(1, 8)]
rows = ''.join(f'<tr><td><a href="/tbcl/level-{n}/">Level {n}</a></td><td>{TB_BAND[n]}</td><td>{len(tbcl[n]):,}</td><td><a href="/characters/level-{n}/">{clv[n]}</a></td></tr>' for n in range(1, 8))
body = ('<h1>TBCL word lists <small>臺灣華語文能力基準 · 7 levels</small></h1>'
        f'<p>The Taiwan Benchmarks for the Chinese Language (TBCL) were developed by Taiwan’s National Academy for Educational Research. They sort <b>{NW:,} words</b> and '
        f'<b>{NC:,} characters</b> into seven levels in three bands: Basic, Intermediate and Advanced. TOCFL score reports also show the matching TBCL level.</p>'
        f'<div class="tbl"><table class="words"><tr><th>Level</th><th>Band</th><th>New words</th><th>New characters</th></tr>{rows}</table></div>'
        '<p class="note">Preparing for the exam itself? Start with the <a href="/tocfl/">TOCFL word lists</a>.</p>')
page('/tbcl/', f'TBCL vocabulary – {NW:,} Traditional Chinese words in 7 levels | {BRAND}',
     f'All {NW:,} words and {NC:,} characters of the Taiwan Benchmarks for the Chinese Language (TBCL) by level, with zhuyin, pinyin, English and stroke order.',
     body, [HOME, ('TBCL', '/tbcl/')])
for n in range(1, 8):
    ents = tbcl[n]
    body = (f'<h1>TBCL Level {n} vocabulary <small>{TB_BAND[n]} · {len(ents):,} words</small></h1>{switch(n, titems)}'
            f'<p><b>{len(ents):,} words</b> are new at Level {n} of the Taiwan Benchmarks for the Chinese Language, together with '
            f'<a href="/characters/level-{n}/">{clv[n]} new characters</a>. The TOCFL column shows where the same word appears on the TOCFL list.</p>'
            f'<p><a class="btn" href="/#set=tbcl{n}">✏️ Practise these words</a>'
            + (' <a class="btn alt" href="/topics/">Levels 1–3 by topic</a>' if n <= 3 else '') + '</p>' + word_table(ents, show_cat=n <= 3, level='tbcl'))
    page(f'/tbcl/level-{n}/', f'TBCL Level {n} word list – {len(ents):,} Traditional Chinese words with zhuyin & pinyin | {BRAND}',
         f'TBCL Level {n} ({TB_BAND[n]}): {len(ents):,} Traditional Chinese words such as {"、".join(e["word"] for e in ents[:8])}, with zhuyin, pinyin, meaning and stroke order.',
         body, [HOME, ('TBCL', '/tbcl/'), (f'Level {n}', f'/tbcl/level-{n}/')])

# ---------- topics ----------
by_cat = {c: [e for e in E if e['cat'] == c] for c in cats}
cards = ''.join(f'<li><a href="/topics/{slug(c)}/">{esc(c)}</a> <span>{len(by_cat[c])}</span></li>' for c in cats)
nb = sum(map(len, by_cat.values()))
body = (f'<h1>Traditional Chinese vocabulary by topic <small>基礎 · {nb:,} words</small></h1>'
        f'<p>The {nb:,} words of the TBCL basic band (levels 1 to 3) grouped by topic: food, family, transport, time, measure words and more. '
        f'Every word has zhuyin, pinyin and an English meaning, and each topic opens as a practice set.</p><ul class="cats">{cards}</ul>')
page('/topics/', f'Basic Traditional Chinese vocabulary by topic – {nb:,} words in {len(cats)} groups | {BRAND}',
     f'{nb:,} basic Traditional Chinese words grouped into {len(cats)} topics (food, family, transport, time, measure words) with zhuyin, pinyin and stroke order.',
     body, [HOME, ('Topics', '/topics/')])
for i, c in enumerate(cats):
    ents, en, z = by_cat[c], cat_en(c), cat_zh(c)
    p, n = cats[i - 1], cats[(i + 1) % len(cats)]
    body = (f'<h1>{esc(en)} <span class="zh">{esc(z)}</span> <small>basic vocabulary</small></h1>'
            f'<p>{len(ents)} basic Traditional Chinese words on the topic “{esc(en.lower())}” (TBCL levels 1–3).</p>'
            f'<p><a class="btn" href="/#set=basic&cat={i}">✏️ Practise these words</a></p>' + word_table(ents)
            + f'<p class="pn"><a href="/topics/{slug(p)}/">← {esc(cat_en(p))}</a><a href="/topics/">All topics</a><a href="/topics/{slug(n)}/">{esc(cat_en(n))} →</a></p>')
    page(f'/topics/{slug(c)}/', f'{en} in Traditional Chinese ({z}) – {len(ents)} basic words with zhuyin & pinyin | {BRAND}',
         f'{len(ents)} basic Traditional Chinese words about {en.lower()} ({z}): {"、".join(e["word"] for e in ents[:8])}, with zhuyin, pinyin, meaning and stroke order.',
         body, [HOME, ('Topics', '/topics/'), (en, f'/topics/{slug(c)}/')])

# ---------- character pages ----------
WRITER_JS = '''<script src="/assets/hanzi-writer.min.js"></script>
<script>
(function(){
  var box = document.getElementById('writer'), ch = box.dataset.char;
  var size = Math.min(280, window.innerWidth - 60);
  box.style.width = box.style.height = size + 'px';
  var w = HanziWriter.create('writer', ch, {width: size, height: size, padding: 12, showOutline: true,
    strokeColor: '#ffd700', radicalColor: '#ff6666', outlineColor: '#555', drawingColor: '#00ffcc',
    showHintAfterMisses: 2, highlightOnComplete: true, leniency: 0.9, delayBetweenStrokes: 250});
  document.getElementById('b-anim').onclick = function(){ w.cancelQuiz(); w.animateCharacter(); };
  document.getElementById('b-quiz').onclick = function(){ w.quiz(); };
  document.getElementById('b-reset').onclick = function(){ w.cancelQuiz(); w.showCharacter(); };
  setTimeout(function(){ w.animateCharacter(); }, 400);
})();
</script>'''

ETYM_TYPE = {'ideographic': 'Ideographic (meaning from its parts)', 'pictographic': 'Pictographic (a picture of the thing)',
             'pictophonetic': 'Pictophonetic (one part gives meaning, one gives sound)'}

stroke_dims = {}
for sub in ('strokes', os.path.join('strokes', 'row'), 'glyph'):
    os.makedirs(os.path.join(out, sub), exist_ok=True)
for c in char_order:
    d = char_info[c]['sd']
    if not d:
        continue
    svg, W, H = strokes_grid(c, d)
    for sub, content in (('strokes', svg), (os.path.join('strokes', 'row'), strokes_row(c, d)[0]), ('glyph', glyph(d))):
        open(os.path.join(out, sub, c + '.svg'), 'w', encoding='utf-8').write(content)
    stroke_dims[c] = (W, H)
print('stroke diagrams', len(stroke_dims), 'of', len(char_order), '| without stroke data:', ''.join(c for c in char_order if c not in stroke_dims))

order_by_level = {n: [c for c in char_order if char_level.get(c) == n] for n in range(1, 8)}
order_by_level[None] = extra
rad_used = {ci['radical'] for ci in char_info.values() if ci['radical']}
for c in char_order:
    ci = char_info[c]
    lv = ci['level']
    seq = order_by_level[lv]
    k = seq.index(c)
    prev_c, next_c = seq[k - 1], seq[(k + 1) % len(seq)]
    lvl = f'<a href="/characters/level-{lv}/">TBCL Level {lv}</a> ({TB_BAND[lv]})' if lv else 'not on the TBCL character list, but used in words on it'
    facts = [('Zhuyin', f'<span class="zy">{esc(zy(ci))}</span>'), ('Pinyin', f'<span class="py">{esc(py(ci))}</span>'), ('Meaning', esc(ci['meaning']))]
    if ci['simp']:
        facts.append(('Simplified', f'<span class="big">{esc(ci["simp"])}</span>'))
    facts.append(('Level', lvl))
    if ci['strokes']:
        facts.append(('Strokes', str(ci['strokes'])))
    r = ci['radical']
    if r:
        g = rad_gloss(r)
        facts.append(('Radical', f'<a class="big" href="/radical/{r}/">{esc(r)}</a>' + (f' <span class="note">({esc(g)})</span>' if g else '')))
    parts = [p for p in ci['decomp'] or '' if not ('⿰' <= p <= '⿿') and p not in '？?']
    if parts:
        facts.append(('Components', ' '.join(f'<a class="big" href="/char/{p}/">{esc(p)}</a>' if p in char_info and p != c else f'<span class="big">{esc(p)}</span>' for p in parts)))
    et = ci['etym']
    if et:
        t = ETYM_TYPE.get(et.get('type'), et.get('type', '').capitalize())
        hint = et.get('hint') or ''
        if et.get('type') == 'pictophonetic' and et.get('semantic') and et.get('phonetic'):
            hint = f'{et["semantic"]} gives the meaning{(" (" + et["hint"] + ")") if et.get("hint") else ""}, {et["phonetic"]} gives the sound'
        facts.append(('Origin', esc(t) + (f'. {esc(hint)}' if hint else '')))
    fact_rows = ''.join(f'<tr><th>{a}</th><td>{b}</td></tr>' for a, b in facts)
    words = ci['words']
    shown = words[:40]
    wrows = ''.join(f'<tr><td class="w"><a href="/#w={q(e["word"])}" title="Practise {esc(e["word"])}">{esc(e["word"])}</a></td><td class="zy">{esc(e["zhuyin"].split(" / ")[0])}</td>'
                    f'<td class="py">{esc(e["pinyin"].split(" / ")[0])}</td><td>{esc(short_def(e["def"], 60))}</td><td class="lv">{lv_txt(e)}</td></tr>' for e in shown)
    more = f'<p class="note">Showing {len(shown)} of {len(words)} words with {esc(c)}.</p>' if len(words) > len(shown) else ''
    words_html = (f'<h2>Words with {esc(c)}</h2><div class="tbl"><table class="words"><tr><th>Word</th><th>Zhuyin</th><th>Pinyin</th><th>Meaning</th><th>Level</th></tr>{wrows}</table></div>'
                  f'{more}<p class="note">Click a word to practise writing it.</p>') if words else ''
    p1 = ci['pinyin'][0] if ci['pinyin'] else ''
    z1 = ci['zhuyin'][0] if ci['zhuyin'] else ''
    ms = gloss_short(ci['meaning'])
    lead = (f'<p class="lead"><b>{esc(c)}</b> ({esc(p1)}, {esc(z1)}) is a Traditional Chinese character' + (f' meaning “{esc(gloss_short(ci["meaning"], 60))}”' if ms else '') + '.'
            + (f' It is written with <b>{ci["strokes"]} strokes</b>' + (f' and its radical is {esc(r)}' if r else '') + '.' if ci['strokes'] else '')
            + (f' The Simplified form is {esc(ci["simp"])}.' if ci['simp'] else '')
            + (' Watch the stroke order animation, then press Quiz and write it yourself.' if ci['strokes'] else '') + '</p>')
    if c in stroke_dims:
        left = (f'<div><div id="writer" class="writer" data-char="{esc(c)}"></div>'
                '<p class="wbtns"><button id="b-anim">▶ Animate</button><button id="b-quiz">✏️ Quiz</button><button id="b-reset">↺</button></p></div>')
        diagram = (f'<h2>{esc(c)} stroke order diagram</h2><p class="diagram"><img src="/strokes/{c}.svg" width="{stroke_dims[c][0]}" height="{stroke_dims[c][1]}" '
                   f'alt="{esc(c)} stroke order diagram: all {ci["strokes"]} strokes of {esc(c)} ({esc(p1)}) step by step" loading="lazy"></p>'
                   '<p class="note">Red shows the next stroke, the dot marks where it starts. Grey strokes are still to come.</p>')
    else:
        left = f'<div class="nostroke">{esc(c)}<small>No stroke data available for this character yet.</small></div>'
        diagram = ''
    back = (f'/characters/level-{lv}/', f'All Level {lv} characters') if lv else ('/characters/#other', 'Other characters')
    body = (f'<h1>How to write {esc(c)} <small>stroke order · {esc(p1)} · {esc(z1)}</small></h1>{lead}<div class="charwrap">{left}<table class="facts">{fact_rows}</table></div>{diagram}'
            f'<p><a class="btn" href="/worksheets/custom/#{c}">🖨 Printable practice sheet for {esc(c)}</a>'
            + (f' <a class="btn alt" href="/radical/{r}/">More characters with {esc(r)}</a>' if r else '') + f'</p>{words_html}'
            f'<p class="pn"><a href="/char/{prev_c}/">← {esc(prev_c)}</a><a href="{back[0]}">{back[1]}</a><a href="/char/{next_c}/">{esc(next_c)} →</a></p>')
    ex = '、'.join([e['word'] for e in words if e['word'] != c][:6])
    title = (f'{c} stroke order – how to write {c} ({p1}{", " + ms if ms else ""}) in Traditional Chinese | {BRAND}' if ci['strokes']
             else f'{c} ({p1}, {z1}{", " + ms if ms else ""}) – Traditional Chinese character | {BRAND}')
    desc = ((f'How to write {c} ({p1}, {z1}) stroke by stroke: animated stroke order, writing quiz, {ci["strokes"]} strokes' if ci['strokes'] else f'{c} ({p1}, {z1}): meaning and words')
            + (f', Simplified form {ci["simp"]}' if ci['simp'] else '') + '.' + (f' Used in {ex}.' if ex else ''))
    crumbs = [HOME, ('Characters', '/characters/')] + ([(f'Level {lv}', f'/characters/level-{lv}/')] if lv else []) + [(c, f'/char/{c}/')]
    page(f'/char/{c}/', title, desc, body, crumbs, WRITER_JS if ci['strokes'] else '')


def tile(c):
    ci = char_info[c]
    return f'<a class="hw" href="/char/{c}/"><b>{esc(c)}</b><span>{esc(ci["pinyin"][0] if ci["pinyin"] else "")}</span><i>{esc(ci["zhuyin"][0] if ci["zhuyin"] else "")}</i></a>'


sections = ''
for n in list(range(1, 8)) + [None]:
    cs = order_by_level[n]
    grid = ''.join(f'<a href="/char/{c}/" title="{esc(py(char_info[c]))}">{esc(c)}</a>' for c in cs)
    sections += (f'<h2 id="level-{n}"><a href="/characters/level-{n}/">Level {n}</a> <small>{TB_BAND[n]} · {len(cs)} new characters</small></h2>' if n else
                 f'<h2 id="other">Other characters <small>{len(cs)} more that appear in the word lists</small></h2>') + f'<div class="grid">{grid}</div>'
body = (f'<h1>Traditional Chinese characters <small>{len(char_order):,} characters with stroke order</small></h1>'
        f'<p>The {NC:,} characters of the Taiwan Benchmarks for the Chinese Language (TBCL) by level, with their variant forms, plus {len(extra)} more used in the TBCL and TOCFL word lists. '
        f'Open a character for its stroke order animation, zhuyin, pinyin, meaning, Simplified form, components and words.</p>{sections}')
page('/characters/', f'Traditional Chinese characters list – stroke order for {len(char_order):,} characters | {BRAND}',
     f'{len(char_order):,} Traditional Chinese characters by TBCL level, each with stroke order animation, zhuyin, pinyin, meaning and example words.',
     body, [HOME, ('Characters', '/characters/')])
citems = [(n, f'Level {n}', f'/characters/level-{n}/') for n in range(1, 8)]
for n in range(1, 8):
    cs = order_by_level[n]
    body = (f'<h1>TBCL Level {n} characters <small>{TB_BAND[n]} · {len(cs)} characters</small></h1>{switch(n, citems)}'
            f'<p>The Traditional characters that are new at TBCL Level {n}, ordered as on the official list'
            + (f' ({clv[n]} entries; variant forms such as 台 and 臺 are shown separately)' if clv[n] != len(cs) else '') + '.</p>'
            f'<p><a class="btn" href="/#set=ch{n}">✏️ Practise these characters</a> <a class="btn alt" href="/worksheets/level-{n}/">🖨 Printable worksheets</a></p>'
            f'<div class="grid hwgrid">{"".join(map(tile, cs))}</div>')
    page(f'/characters/level-{n}/', f'TBCL Level {n} characters – {len(cs)} Traditional Chinese characters with stroke order | {BRAND}',
         f'The {len(cs)} Traditional characters of TBCL Level {n}: {"、".join(cs[:12])}… with zhuyin, pinyin, stroke order animation and writing quiz.',
         body, [HOME, ('Characters', '/characters/'), (f'Level {n}', f'/characters/level-{n}/')])

# ---------- worksheets ----------
WS_HEAD = '<link rel="stylesheet" href="/assets/worksheet.css">'
WS_JS = '''<script>
function wsPrint(){ document.querySelectorAll('img[loading="lazy"]').forEach(function(i){ i.loading = 'eager'; });
  var imgs = [].slice.call(document.images), left = imgs.filter(function(i){ return !i.complete; }).length;
  if (!left) { window.print(); return; }
  var b = document.getElementById('wsbtn'); if (b) b.textContent = 'Loading ' + left + ' images…';
  imgs.forEach(function(i){ if (!i.complete) i.addEventListener('load', function(){ if (--left <= 0) { if (b) b.textContent = '🖨 Print'; window.print(); } }); });
}
window.addEventListener('beforeprint', function(){ document.querySelectorAll('img[loading="lazy"]').forEach(function(i){ i.loading = 'eager'; }); });
</script>'''


def ws_row(c, trace=3, total=10):
    ci = char_info[c]
    g = f'<img src="/glyph/{c}.svg" alt="" loading="lazy">' if c in stroke_dims else f'<span class="fontc">{esc(c)}</span>'
    boxes = f'<span class="box m">{g}</span>' + f'<span class="box t">{g}</span>' * trace + '<span class="box"></span>' * (total - 1 - trace)
    strip = f'<img class="wsstrip" src="/strokes/row/{c}.svg" alt="{esc(c)} stroke order" loading="lazy">' if c in stroke_dims else ''
    return (f'<section class="wsrow"><div class="wshead"><a class="wsc" href="/char/{c}/">{esc(c)}</a>'
            f'<span class="wspy">{esc(zy(ci))}</span><span class="wspy2">{esc(py(ci))}</span><span class="wsm">{esc(gloss_short(ci["meaning"], 40))}</span></div>'
            f'{strip}<div class="wsboxes">{boxes}</div></section>')


def ws_page(path, h1, title, desc, chars, intro, crumbs):
    rows = ''.join(ws_row(c) for c in chars)
    body = (f'<div class="noprint"><h1>{esc(h1)}</h1>{intro}'
            f'<p><button id="wsbtn" class="btn" onclick="wsPrint()">🖨 Print</button>'
            f' <a class="btn alt" href="/worksheets/custom/">Make your own sheet</a></p>'
            f'<p class="note">Each row: the stroke order, one model character, three to trace, six empty boxes. '
            f'Use your browser print dialog (A4 or Letter, “Save as PDF” also works).</p></div>'
            f'<div class="sheet"><p class="printonly sheettitle">{esc(h1)} · tradichinawriter.com</p>{rows}</div>')
    page(path, title, desc, body, crumbs, WS_JS, WS_HEAD)



WS_SETS = []
band_a_chars = list(dict.fromkeys(c for e in tocfl['N'] + bandA for c in CJK.findall(e['word']) if c in char_info))
WS_SETS.append(('tocfl-band-a', 'TOCFL Band A characters', band_a_chars, 'every character in the TOCFL Novice, A1 and A2 word lists'))
for n in range(1, 8):
    WS_SETS.append((f'level-{n}', f'TBCL Level {n} characters', order_by_level[n], f'the characters that are new at TBCL Level {n}'))
ws_cards = ''
for s, label, cs, what in WS_SETS:
    ws_page(f'/worksheets/{s}/', f'{label}: writing worksheets', f'{label} worksheets – {len(cs)} Traditional characters, printable practice sheets | {BRAND}',
            f'Free printable writing practice sheets for {what} ({len(cs)} Traditional characters): stroke order, tracing boxes and empty 田字格 squares.',
            cs, f'<p>Printable practice sheets with <b>{len(cs)} characters</b>: {what}.</p>',
            [HOME, ('Worksheets', '/worksheets/'), (label, f'/worksheets/{s}/')])
    ws_cards += f'<li><a href="/worksheets/{s}/">{label}</a> <span>{len(cs)}</span></li>'
body = ('<h1>Printable Traditional Chinese writing worksheets <small>田字格 · free</small></h1>'
        '<p>Each row shows the stroke order step by step, a model character, three grey characters to trace and six empty boxes, with zhuyin and pinyin. '
        'Print the sheets or save them as PDF.</p>'
        '<p><a class="btn" href="/worksheets/custom/">✏️ Make your own worksheet</a> from any characters you type in.</p>'
        f'<h2>Ready-made sheets</h2><ul class="cats">{ws_cards}</ul>'
        '<p class="note">Tip: every character page also has a button for a one-character practice sheet.</p>')
page('/worksheets/', f'Printable Traditional Chinese character worksheets – TOCFL & TBCL practice sheets | {BRAND}',
     'Free printable Traditional Chinese writing worksheets for TOCFL Band A and all TBCL levels, with stroke order, zhuyin, tracing and 田字格 boxes. Make your own sheet too.',
     body, [HOME, ('Worksheets', '/worksheets/')])

CH = {c: [py(char_info[c]), gloss_short(char_info[c]['meaning'], 40), 1 if c in stroke_dims else 0, zy(char_info[c])] for c in char_order}
custom_js = '''<script>
var CH = ''' + json.dumps(CH, ensure_ascii=False, separators=(',', ':')) + ''';
function esc(s){ return String(s).replace(/[&<>"]/g, function(c){ return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]; }); }
function build(){
  var txt = document.getElementById('chars').value, trace = +document.getElementById('trace').value;
  var seen = {}, out = [], skipped = [];
  Array.from(txt).forEach(function(c){
    if (!/[\\u3400-\\u9fff]/.test(c) || seen[c]) return; seen[c] = 1;
    var info = CH[c];
    var g = info && info[2] ? '<img src="/glyph/' + c + '.svg" alt="">' : '<span class="fontc">' + esc(c) + '</span>';
    if (!info || !info[2]) skipped.push(c);
    var boxes = '<span class="box m">' + g + '</span>';
    for (var i = 0; i < trace; i++) boxes += '<span class="box t">' + g + '</span>';
    for (var j = 0; j < 9 - trace; j++) boxes += '<span class="box"></span>';
    out.push('<section class="wsrow"><div class="wshead"><b class="wsc">' + esc(c) + '</b><span class="wspy">' + esc(info ? info[3] : '') + '</span><span class="wspy2">' + esc(info ? info[0] : '') +
      '</span><span class="wsm">' + esc(info ? info[1] : '') + '</span></div>' +
      (info && info[2] ? '<img class="wsstrip" src="/strokes/row/' + c + '.svg" alt="">' : '') + '<div class="wsboxes">' + boxes + '</div></section>');
  });
  document.getElementById('sheet').innerHTML = (out.length ? '<p class="printonly sheettitle">tradichinawriter.com</p>' : '') + out.join('');
  document.getElementById('skipped').textContent = skipped.length ? 'No stroke order available for: ' + skipped.join(' ') : '';
  history.replaceState(null, '', '#' + encodeURIComponent(Object.keys(seen).join('')));
}
window.addEventListener('DOMContentLoaded', function(){
  var h = decodeURIComponent(location.hash.slice(1));
  if (h) document.getElementById('chars').value = h;
  build();
});
</script>''' + WS_JS
body = ('<div class="noprint"><h1>Make your own Traditional Chinese writing worksheet</h1>'
        '<p>Type or paste any Traditional Chinese characters. Each character gets a row with its stroke order, '
        'a model, tracing boxes and empty 田字格 squares.</p>'
        '<p><textarea id="chars" rows="3" placeholder="你好謝謝再見">你好謝謝</textarea></p>'
        '<p>Tracing boxes: <select id="trace"><option>0</option><option>1</option><option>2</option><option selected>3</option>'
        '<option>4</option><option>5</option><option>6</option></select> '
        '<button class="btn" onclick="build()">Create</button> <button id="wsbtn" class="btn alt" onclick="wsPrint()">🖨 Print</button></p>'
        '<p id="skipped" class="note"></p></div>'
        '<div class="sheet" id="sheet"></div>')
page('/worksheets/custom/', f'Traditional Chinese worksheet maker – printable 田字格 practice sheets | {BRAND}',
     'Make a free printable Traditional Chinese writing worksheet from any characters: stroke order, tracing and 田字格 practice boxes. Print or save as PDF.',
     body, [HOME, ('Worksheets', '/worksheets/'), ('Make your own', '/worksheets/custom/')], custom_js, WS_HEAD)

os.makedirs(os.path.join(out, 'assets'), exist_ok=True)
open(os.path.join(out, 'assets', 'worksheet.css'), 'w', encoding='utf-8').write('''.sheet { background: #fff; color: #111; padding: 8mm; border-radius: 8px; margin-top: 10px; }
.wsrow { margin: 0 0 4mm; break-inside: avoid; page-break-inside: avoid; }
.wshead { display: flex; align-items: baseline; gap: 10px; margin-bottom: 1mm; }
.wshead .wsc { font-size: 22px; color: #111; text-decoration: none; }
.wshead .wspy { color: #0a7d6b; font-size: 14px; }
.wshead .wspy2 { color: #888; font-size: 13px; }
.wshead .wsm { color: #555; font-size: 13px; }
.wsstrip { height: 9mm; width: auto; max-width: 100%; display: block; margin: 0 0 1mm; }
.wsboxes { display: flex; gap: 1.2mm; flex-wrap: nowrap; }
.box { width: 16.5mm; height: 16.5mm; flex: 0 0 auto; border: 1px solid #d08a8a; position: relative; background-color: #fff;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Cpath d='M0 50H100M50 0V100M0 0L100 100M100 0L0 100' stroke='%23ecc5c5' stroke-width='1' stroke-dasharray='4 4' fill='none'/%3E%3C/svg%3E");
  background-size: 100% 100%; }
.box img { position: absolute; inset: 7%; width: 86%; height: 86%; }
.box.t img { opacity: .18; }
.box .fontc { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; font-size: 11mm; color: #111; }
.box.t .fontc { color: #ddd; }
textarea#chars { width: 100%; max-width: 640px; font-size: 22px; padding: 8px; background: #1a1a1a; color: #ffd700; border: 2px solid #444; border-radius: 8px; }
select#trace { font-size: 16px; padding: 4px 8px; background: #222; color: #ffd700; border: 1px solid #666; border-radius: 6px; }
button.btn { background: transparent; cursor: pointer; font-size: 16px; font-family: inherit; }
.printonly { display: none; }
.sheettitle { color: #888; font-size: 11px; margin: 0 0 3mm; }
@media screen and (max-width: 700px) { .box { width: 7.4vw; height: 7.4vw; } .wsboxes { gap: .8vw; } .sheet { padding: 2.5vw; } .box .fontc { font-size: 5.6vw; } }
@media print {
  @page { size: A4; margin: 12mm; }
  body { background: #fff !important; color: #111; }
  nav.top, footer, .crumbs, .noprint { display: none !important; }
  main { padding: 0; max-width: none; }
  .sheet { padding: 0; margin: 0; border-radius: 0; }
  .printonly { display: block; }
  .wshead .wsc { color: #111; }
}
''')

# ---------- radicals ----------
rad_chars = collections.defaultdict(list)
for c in char_order:
    if char_info[c]['radical']:
        rad_chars[char_info[c]['radical']].append(c)
rad_order = sorted(rad_chars, key=lambda r: (-len(rad_chars[r]), r))
tiles = ''.join(f'<a class="rad" href="/radical/{r}/"><b>{esc(r)}</b><span>{esc(rad_gloss(r))}</span><i>{len(rad_chars[r])}</i></a>' for r in rad_order)
ntop = '、'.join(f'{r} {rad_gloss(r)}' for r in rad_order[:3])
body = ('<h1>Radicals of Traditional characters <small>部首</small></h1>'
        f'<p>The {len(rad_order)} radicals used by the characters on this site, from the most common ({ntop}) to the rare ones. '
        'A radical is the part of a character used to look it up in a dictionary, and it often hints at the meaning.</p>'
        f'<div class="radgrid">{tiles}</div>')
page('/radicals/', f'Chinese radicals list – {len(rad_order)} radicals with the Traditional characters that use them | {BRAND}',
     'Chinese radicals (部首) with their meanings and all the Traditional characters that contain them, sorted by how common they are.',
     body, [HOME, ('Radicals', '/radicals/')])
for i, r in enumerate(rad_order):
    cs = rad_chars[r]
    g = rad_gloss(r)
    p = (mmah.get(r, {}).get('pinyin') or [''])[0]
    groups = ''
    for n in list(range(1, 8)) + [None]:
        sub = [c for c in cs if char_info[c]['level'] == n]
        if sub:
            groups += f'<h2>{f"TBCL Level {n}" if n else "Other characters"} <small>{len(sub)}</small></h2><div class="grid hwgrid">{"".join(map(tile, sub))}</div>'
    prev_r, next_r = rad_order[i - 1], rad_order[(i + 1) % len(rad_order)]
    sheet = [c for c in cs if c in stroke_dims][:40]
    one = len(cs) == 1
    body = (f'<h1>Characters with the {esc(r)} radical <small>{esc(p)}{" · " + esc(g) if g else ""}</small></h1>'
            f'<p><b>{len(cs)}</b> Traditional character{" uses" if one else "s use"} the radical <span class="big">{esc(r)}</span>' + (f' (“{esc(g)}”)' if g else '')
            + '. Click a character for its stroke order, meaning and words.</p>'
            + (f'<p><a class="btn" href="/worksheets/custom/#{"".join(sheet)}">🖨 Practice sheet for these characters</a></p>' if sheet else '') + groups
            + f'<p class="pn"><a href="/radical/{prev_r}/">← {esc(prev_r)}</a><a href="/radicals/">All radicals</a><a href="/radical/{next_r}/">{esc(next_r)} →</a></p>')
    page(f'/radical/{r}/', f'{r} radical{" (" + g + ")" if g else ""} – {len(cs)} Traditional character{"" if one else "s"} with {r} | {BRAND}',
         f'Traditional Chinese characters with the radical {r}{" (" + g + ")" if g else ""}: {"、".join(cs[:8])}, with zhuyin, pinyin, stroke order and practice sheets.',
         body, [HOME, ('Radicals', '/radicals/'), (r, f'/radical/{r}/')])
print('radical pages', len(rad_order) + 1)

# ---------- Chinese myths (graded reading) ----------
from stories_tw import STORIES, Segmenter, conv
from myths_data import NAMES
import myth_art
myth_art.set_stroke_dir(os.path.join(data_dir, 'hwd', 'package'))
os.makedirs(os.path.join(out, 'myths', 'img'), exist_ok=True)
vocab_first = {}
for e in sorted(E, key=rank):
    for w in re.sub(r'\([^)]*\)', '', e['orig']).split('/'):
        vocab_first.setdefault(w, e)
name_tw = sorted({conv(n) for n in NAMES}, key=len, reverse=True)
seg = Segmenter(list(vocab_first) + name_tw)

MYTH_JS = '''<script>
(function(){
  var b = document.body, KEY = 'tcw-myth';
  var st = {};
  try { st = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) {}
  function apply(){ var r = st.read || 'py'; b.classList.toggle('zhu', r === 'zy'); b.classList.toggle('nopy', r === 'no'); b.classList.toggle('noen', st.en === false);
    ['py', 'zy', 'no'].forEach(function(k){ document.getElementById('t-' + k).classList.toggle('on', r === k); });
    document.getElementById('t-en').textContent = st.en === false ? 'Show English' : 'Hide English'; }
  function save(){ try { localStorage.setItem(KEY, JSON.stringify(st)); } catch (e) {} }
  ['py', 'zy', 'no'].forEach(function(k){ document.getElementById('t-' + k).onclick = function(){ st.read = k; save(); apply(); }; });
  document.getElementById('t-en').onclick = function(){ st.en = st.en === false; save(); apply(); };
  apply();
  var voice = null;
  function pick(){ if (!('speechSynthesis' in window)) return; var vs = speechSynthesis.getVoices();
    voice = vs.find(function(v){ return /^zh[-_]TW/i.test(v.lang); }) || vs.find(function(v){ return /^(zh|cmn)/i.test(v.lang) && !/HK|yue/i.test(v.lang); }) || null;
    document.querySelectorAll('.say').forEach(function(x){ x.style.display = voice ? '' : 'none'; }); }
  if ('speechSynthesis' in window) { speechSynthesis.onvoiceschanged = pick; pick(); } else pick();
  function say(text){ if (!voice) return; speechSynthesis.cancel(); var u = new SpeechSynthesisUtterance(text); u.voice = voice; u.lang = voice.lang; u.rate = 0.8; speechSynthesis.speak(u); }
  document.querySelectorAll('.para .say').forEach(function(btn){ btn.onclick = function(){ say(btn.parentNode.dataset.text); }; });
  var all = document.getElementById('t-all');
  if (all) all.onclick = function(){ say([].map.call(document.querySelectorAll('.para'), function(p){ return p.dataset.text; }).join('')); };
})();
</script>'''


def ruby(ann):
    o = []
    for ch, p in ann:
        if p:
            inner = f'<a href="/char/{ch}/">{esc(ch)}</a>' if ch in char_info else esc(ch)
            o.append(f'<ruby>{inner}<rt><span class="p">{esc(p)}</span><span class="z">{p2z(p)}</span></rt></ruby>')
        else:
            o.append(esc(ch))
    return ''.join(o)


cards = ''
for idx, m in enumerate(STORIES):
    s = m['slug']
    art = myth_art.ART[s]()
    open(os.path.join(out, 'myths', 'img', s + '.svg'), 'w', encoding='utf-8').write(art)
    full = ''.join(t for t, _, _ in m['paras'])
    plain = full
    for n in name_tw:
        plain = plain.replace(n, '')
    cjk = CJK.findall(plain)
    nchars = len(CJK.findall(full))
    share = sum(1 for c in cjk if (char_level.get(c) or 9) <= 3) / max(1, len(cjk))
    est = 'TBCL 3' if share >= .85 else 'TBCL 3–4'
    used = collections.OrderedDict((w, vocab_first[w]) for w in seg.cut(full) if w in vocab_first and w not in name_tw)
    basic = [(w, e) for w, e in used.items() if 0 < e['tb'] <= 3 or e['tc'] in ('N', 'A1', 'A2')]
    harder = [(w, e) for w, e in used.items() if (w, e) not in basic]
    paras = ''.join(f'<div class="para" data-text="{esc(t)}"><button class="say" title="Listen">🔊</button><p class="zh" lang="zh-TW">{ruby(a)}</p><p class="en">{esc(en)}</p></div>' for t, a, en in m['paras'])
    gloss_rows = ''.join(f'<tr><td class="w">{char_links(w)}</td><td class="zy">{" ".join(p2z(x) for x in p.split())}</td><td class="py">{esc(p)}</td><td>{esc(en)}</td></tr>' for w, p, en in m['gloss'])
    chips = lambda l: ''.join(f'<a href="/#w={q(e["word"])}" title="{esc(e["pinyin"])} · {esc(short_def(e["def"], 40))} · {lv_txt(e)}">{esc(w)}</a>' for w, e in l)
    words_html = (f'<h3>Basic words (TOCFL up to A2 or TBCL 1–3) <small>{len(basic)}</small></h3><p class="chips">{chips(basic)}</p>'
                  f'<h3>Higher levels <small>{len(harder)}</small></h3><p class="chips">{chips(harder)}</p>')
    key_chars = ''.join(dict.fromkeys(c for c in m['zh'] + ''.join(w for w, _, _ in m['gloss']) if c in stroke_dims))[:30]
    pm, nm = STORIES[idx - 1], STORIES[(idx + 1) % len(STORIES)]
    body = (f'<article class="story"><h1><span class="zh">{esc(m["zh"])}</span> {esc(m["en"])}</h1>'
            f'<p class="meta">{esc(m["tag"])} · Level: about {est} · {nchars} characters · {round(share * 100)}% of the characters are from TBCL levels 1–3</p>'
            f'<p class="mythhero"><img src="/myths/img/{s}.svg" width="800" height="450" alt="{art.split("<title>")[1].split("</title>")[0]}"></p>'
            '<p class="controls"><button id="t-py" class="btn">Pinyin</button> <button id="t-zy" class="btn">注音 Zhuyin</button> <button id="t-no" class="btn">No reading aid</button> '
            '<button id="t-en" class="btn">Hide English</button> <button id="t-all" class="btn say">🔊 Listen to the story</button></p>'
            f'{paras}<div class="notebox"><b>Culture note.</b> {esc(m["note"])}</div>'
            f'<h2>Key words</h2><div class="tbl"><table class="words"><tr><th>Word</th><th>Zhuyin</th><th>Pinyin</th><th>Meaning</th></tr>{gloss_rows}</table></div>'
            f'<h2>Words from the lists in this story</h2><p class="note">Click a word to practise writing it.</p>{words_html}'
            f'<p><a class="btn" href="/worksheets/custom/#{key_chars}">🖨 Writing practice sheet for this story</a></p>'
            f'<p class="pn"><a href="/myths/{pm["slug"]}/">← {esc(pm["zh"])}</a><a href="/myths/">All stories</a><a href="/myths/{nm["slug"]}/">{esc(nm["zh"])} →</a></p></article>'
            '<p class="note">Retold for language learners. The myths themselves are old public traditions; the text, translation and illustration on this page were made for this site.</p>')
    page(f'/myths/{s}/', f'{m["zh"]} {m["en"]} – easy Traditional Chinese story with zhuyin & pinyin | {BRAND}',
         f'{m["en"]} ({m["zh"]}): {m["teaser"]} Easy reading in Traditional Chinese with zhuyin or pinyin, English translation, key words and audio.',
         body, [HOME, ('Chinese myths', '/myths/'), (m['zh'], f'/myths/{s}/')], MYTH_JS)
    cards += (f'<a class="mcard" href="/myths/{s}/"><img src="/myths/img/{s}.svg" width="800" height="450" alt="" loading="lazy"><div><span class="zh">{esc(m["zh"])}</span>'
              f'<span class="en">{esc(m["en"])}</span><p>{esc(m["teaser"])}</p><span class="tag">{esc(m["tag"])} · {est}</span></div></a>')
body = ('<h1>Chinese myths and legends <small>in easy Traditional Chinese · 神話故事</small></h1>'
        f'<p>{len(STORIES)} famous myths and legends retold in simple Traditional Chinese: Pangu and Nüwa, the archer Hou Yi and the moon goddess Chang’e, the Monkey King, '
        'the stories behind the New Year, the Mid-Autumn Festival and Qixi, and how characters were invented. Every story has zhuyin or pinyin above the text (or neither), '
        f'an English translation, key words, audio and a printable writing sheet.</p><div class="mythgrid">{cards}</div>')
page('/myths/', f'Chinese myths in easy Traditional Chinese – {len(STORIES)} stories with zhuyin & pinyin | {BRAND}',
     'Read famous Chinese myths in easy Traditional Chinese: Pangu, Nüwa, Hou Yi, Chang’e, the Monkey King and more, with zhuyin, pinyin, English and audio.',
     body, [HOME, ('Chinese myths', '/myths/')])
print('myth pages', len(STORIES) + 1)


# ---------- 404, css, sitemap, robots ----------
page('/404', f'Page not found | {BRAND}', 'Page not found.',
     '<h1>Page not found</h1><p>Try the <a href="/">writer</a>, the <a href="/tocfl/">TOCFL word lists</a> or the <a href="/characters/">character list</a>.</p>',
     [HOME, ('Not found', '/404')])
open(os.path.join(out, 'assets', 'pages.css'), 'w', encoding='utf-8').write('''* { box-sizing: border-box; }
body { font-family: system-ui, sans-serif; background: #111; color: #ddd; margin: 0; line-height: 1.55; }
a { color: #ffd700; text-decoration: none; }
a:hover { text-decoration: underline; }
nav.top { display: flex; flex-wrap: wrap; gap: 6px 18px; align-items: center; padding: 12px 20px; background: #1a1a1a; border-bottom: 1px solid #333; }
nav.top a { color: #bbb; font-size: 15px; }
nav.top a.brand { color: #ffd700; font-weight: 700; font-size: 18px; margin-right: 10px; }
@media (max-width: 600px) { nav.top { gap: 4px 12px; padding: 10px 14px; } nav.top a { font-size: 13px; } nav.top a.brand { font-size: 16px; width: 100%; } }
main { max-width: 980px; margin: 0 auto; padding: 10px 20px 30px; }
.crumbs { font-size: 13px; color: #777; margin: 6px 0 0; }
.crumbs a { color: #999; }
h1 { color: #ffd700; font-size: 30px; margin: 10px 0 12px; line-height: 1.25; }
h1 small, h2 small { color: #888; font-size: 15px; font-weight: normal; margin-left: 8px; }
h1 .zh { color: #ff8800; }
h2 { color: #ffaa00; font-size: 21px; margin-top: 28px; }
.lead { font-size: 17px; }
.btn { display: inline-block; padding: 10px 18px; margin: 4px 8px 4px 0; border: 2px solid #ffd700; border-radius: 8px; color: #ffd700; }
.btn:hover { background: #ffd700; color: #111; text-decoration: none; }
.btn.alt { border-color: #666; color: #bbb; }
.switch span, .switch a { display: inline-block; padding: 3px 10px; margin: 2px; border-radius: 6px; border: 1px solid #444; font-size: 14px; }
.switch span { background: #ffd700; color: #111; border-color: #ffd700; }
.tbl { overflow-x: auto; }
table.words { border-collapse: collapse; width: 100%; font-size: 15px; }
table.words th { text-align: left; color: #999; font-weight: normal; border-bottom: 1px solid #444; padding: 6px 8px; position: sticky; top: 0; background: #111; }
table.words td { padding: 5px 8px; border-bottom: 1px solid #222; vertical-align: top; }
table.words tr:hover td { background: #1b1b1b; }
td.n { color: #666; width: 3em; }
td.w { font-size: 22px; white-space: nowrap; }
td.w a { color: #ffd700; }
td.py { color: #00ffcc; white-space: nowrap; }
td.pos { color: #66ccff; white-space: nowrap; font-size: 13px; }
td.zy, span.zy { color: #66ccff; white-space: nowrap; }
span.py { color: #00ffcc; }
td.lv { color: #ffaa00; white-space: nowrap; font-size: 13px; }
.hwgrid a.hw i { display: block; font-size: 11px; color: #66ccff; font-style: normal; }
.nostroke { width: 280px; height: 280px; border: 3px solid #444; background: #222; border-radius: 12px; font-size: 150px; color: #ffd700; text-align: center; line-height: 1.35; }
.nostroke small { display: block; font-size: 13px; color: #888; line-height: 1.4; }
rt .z { display: none; color: #66ccff; }
body.zhu rt .z { display: inline; }
body.zhu rt .p { display: none; }
.controls .btn.on { background: #ffd700; color: #111; }
td.tr { color: #ff8800; font-size: 18px; white-space: nowrap; }
ul.cats { list-style: none; padding: 0; display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 8px; }
ul.cats li { background: #1a1a1a; border: 1px solid #333; border-radius: 8px; padding: 10px 14px; display: flex; justify-content: space-between; }
ul.cats li span { color: #777; }
.grid { display: flex; flex-wrap: wrap; gap: 4px; }
.grid a { display: inline-block; width: 44px; height: 44px; line-height: 44px; text-align: center; font-size: 24px; background: #1a1a1a; border: 1px solid #2c2c2c; border-radius: 6px; }
.grid a:hover { border-color: #ffd700; text-decoration: none; }
.hwgrid a.hw { width: 74px; height: 88px; line-height: 1.2; padding-top: 8px; }
.hwgrid a.hw b { display: block; font-size: 28px; font-weight: normal; }
.hwgrid a.hw span { display: block; font-size: 12px; color: #00ffcc; }
.charwrap { display: flex; flex-wrap: wrap; gap: 24px; align-items: flex-start; margin: 16px 0; }
.writer { border: 3px solid #444; background: #222; border-radius: 12px; }
.wbtns button { padding: 8px 14px; margin: 8px 6px 0 0; font-size: 16px; background: #222; color: #ffd700; border: 2px solid #ffd700; border-radius: 8px; cursor: pointer; }
.wbtns button:hover { background: #ffd700; color: #111; }
table.facts { border-collapse: collapse; flex: 1; min-width: 260px; font-size: 16px; }
table.facts th { text-align: left; color: #999; font-weight: normal; padding: 6px 14px 6px 0; vertical-align: top; white-space: nowrap; }
table.facts td { padding: 6px 0; border-bottom: 1px solid #222; }
.big { font-size: 22px; color: #ff8800; }
.note { color: #888; font-size: 14px; }
.pn { display: flex; justify-content: space-between; gap: 10px; margin-top: 26px; font-size: 18px; }
footer { border-top: 1px solid #333; color: #777; font-size: 13px; text-align: center; padding: 18px 20px 30px; }
footer a { color: #aaa; }
footer .src { color: #555; max-width: 760px; margin: 8px auto 0; }
.diagram img { max-width: 100%; height: auto; border-radius: 8px; }
.radgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(118px, 1fr)); gap: 6px; }
.rad { display: flex; flex-direction: column; align-items: center; background: #1a1a1a; border: 1px solid #2c2c2c; border-radius: 8px; padding: 8px 4px; }
.rad:hover { border-color: #ffd700; text-decoration: none; }
.rad b { font-size: 30px; font-weight: normal; }
.rad span { font-size: 12px; color: #aaa; text-align: center; line-height: 1.3; }
.rad i { font-style: normal; font-size: 12px; color: #777; }
.story h1 .zh { color: #ffd700; margin-right: 8px; }
.story .meta { color: #999; font-size: 14px; margin-top: -4px; }
.mythhero img { width: 100%; height: auto; border-radius: 12px; display: block; }
.controls .btn { font-size: 15px; padding: 7px 14px; background: transparent; cursor: pointer; font-family: inherit; }
.para { position: relative; margin: 14px 0 22px; padding-right: 36px; }
.para .say { position: absolute; right: 0; top: 6px; background: none; border: 1px solid #444; border-radius: 6px; cursor: pointer; font-size: 15px; padding: 2px 6px; }
.story .zh { font-size: 25px; line-height: 2.3; margin: 0; letter-spacing: 1px; }
.story .zh a { color: #eee; }
.story .zh a:hover { color: #ffd700; text-decoration: none; }
ruby { margin: 0 2px; }
rt { font-size: 12px; color: #00ffcc; letter-spacing: 0; }
body.nopy ruby { margin: 0; }
body.nopy rt { display: none; }
body.nopy .story .zh { line-height: 1.9; }
.story .en { color: #b8b8b8; font-size: 16px; border-left: 3px solid #333; padding-left: 12px; margin: 4px 0 0; }
body.noen .story .en { display: none; }
.notebox { background: #1a1a1a; border-left: 4px solid #ffaa00; padding: 10px 14px; border-radius: 6px; margin: 24px 0; }
h3 { color: #ccc; font-size: 17px; margin: 16px 0 6px; }
h3 small { color: #777; font-weight: normal; }
.chips a { display: inline-block; padding: 2px 10px; margin: 3px; border: 1px solid #333; border-radius: 14px; font-size: 19px; }
.chips a:hover { border-color: #ffd700; text-decoration: none; }
.mythgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 16px; margin-top: 18px; }
.mcard { background: #1a1a1a; border: 1px solid #2c2c2c; border-radius: 12px; overflow: hidden; color: #ddd; }
.mcard:hover { border-color: #ffd700; text-decoration: none; }
.mcard img { width: 100%; height: auto; display: block; }
.mcard div { padding: 10px 14px 14px; }
.mcard .zh { display: block; font-size: 24px; color: #ffd700; }
.mcard .en { display: block; color: #eee; font-size: 15px; }
.mcard p { color: #999; font-size: 14px; margin: 6px 0; }
.mcard .tag { font-size: 12px; color: #00ffcc; }
@media (max-width: 600px) { .m0, td.n, table.words td.pos, table.words td.tr { display: none; } table.words { font-size: 14px; } table.words td, table.words th { padding: 5px 5px; } table.words td { white-space: normal; } td.w { min-width: 58px; } td.zy { min-width: 62px; } h1 { font-size: 24px; } td.w { font-size: 19px; } .pn { font-size: 16px; } }
''')

all_paths = ['/'] + sitemap
xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
xml += [f'  <url><loc>{url(p)}</loc><lastmod>{TODAY}</lastmod></url>' for p in all_paths]
xml.append('</urlset>')
open(os.path.join(out, 'sitemap.xml'), 'w', encoding='utf-8').write('\n'.join(xml) + '\n')
open(os.path.join(out, 'robots.txt'), 'w', encoding='utf-8').write(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n')
open(os.path.join(out, '.nojekyll'), 'w').write('')

print(f'pages written: {len(sitemap)} (+ home)')
