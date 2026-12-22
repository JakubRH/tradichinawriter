"""Merge the site vocabulary with the official level lists.

Usage: python3 build_data.py <data_dir> <merged.json>

Input:
  site_vocab.json                 word, band, zhuyin, pinyin, English, topic (TBCL order, 14,425 rows)
  <data_dir>/tocfl/*.csv          TBCL words and characters, TOCFL 2023 word list (levels, parts of speech)
"""
import collections, csv, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zhuyin import p2z, syllables, split_pinyin

data, out = sys.argv[1:3]
here = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(here, 'site_vocab.json'), encoding='utf-8'))
rd = lambda f: list(csv.DictReader(open(os.path.join(data, 'tocfl', f), encoding='utf-8-sig')))
T, F, CH, FC = rd('tbcl.csv'), rd('tocfl-202307.csv'), rd('tbcl-chars.csv'), rd('tocfl-cedict.csv')
assert [r[0] for r in D] == [r['Traditional'] for r in T], 'site_vocab.json and tbcl.csv must have the same order'

# typing errors in the source rows (zhuyin, pinyin); None keeps the value
FIX = {'小朋友': (None, 'xiǎopéngyǒu'), '橘子': ('ㄐㄩˊ ˙ㄗ', 'júzi'), '差一點/差點': ('ㄔㄚ ㄧˋ ㄉㄧㄢˇ/ㄔㄚ ㄉㄧㄢˇ', None),
       '不可一世': ('ㄅㄨˋ ㄎㄜˇ ㄧˊ ㄕˋ', None), '無所不在': ('ㄨˊ ㄙㄨㄛˇ ㄅㄨˊ ㄗㄞˋ', None),
       '動彈不得': ('ㄉㄨㄥˋ ㄊㄢˊ ㄅㄨˋ ㄉㄜˊ', None), '一成不變': ('ㄧˋ ㄔㄥˊ ㄅㄨˊ ㄅㄧㄢˋ', None),
       '冰山一角': (None, 'bīngshānyìjiǎo'), '橫行': ('ㄏㄥˊ ㄒㄧㄥˊ', None)}


# short glosses for words missing from CC-CEDICT
DEFS = {'更形': 'to become even more', '卯足': 'to go all out (卯足全力)', '神迷': 'entranced, spellbound', '還要': 'still want, still need to; even (more)',
        '好了': "all right, OK; that's enough", '說起來': 'speaking of it, come to think of it', '走走': 'to take a walk, to look around',
        '鈕扣': 'button', '意識到': 'to realize, to become aware of'}


def clean_zhuyin(z):
    z = re.sub(r'\([ㄧ一二]\)\s*', '', z)
    z = z.replace('一', 'ㄧ').replace('ㄉㄜ˙', '˙ㄉㄜ')
    return ' / '.join(re.sub(r'\s+', ' ', re.sub(r'(?<=[ㄅ-ㄩˊˇˋ])(?=ˊ)', '', re.sub(r'(˙?[ㄅ-ㄩ]+[ˊˇˋ]?)', r' \1', v))).strip()
                      .replace('( ', '(') for v in z.split('/'))


CL = re.compile(r',?\s*CL:((?:[^\s,\[]+\[[^\]]*\](?:,\s*)?)+)')


def clean_def(d):
    cls = []
    for m in CL.finditer(d):
        cls += [x.split('|')[0] for x in re.findall(r'([^\s,\[]+)\[[^\]]*\]', m.group(1))]
    d = CL.sub(', ', d)
    d = re.sub(r'\s*<br>\s*', ', ', d)
    d = re.sub(r'([㐀-鿿…]+)\|[㐀-鿿…]+', r'\1', d)           # keep the traditional form only
    d = re.sub(r'\[([a-zü:]+[1-5](?:\s?[a-zü:]+[1-5])*)\]', r'[\1]', d, flags=re.I)
    d = re.sub(r'\s*,(?:\s*,)+', ',', re.sub(r'\s+', ' ', d))
    d = re.sub(r',(?=[^\s\d])', ', ', d)
    return d.strip(' ,;'), list(dict.fromkeys(cls))


def variants(r):
    if r.get('Variants'):
        return [(v['Traditional'], v['Pinyin']) for v in json.loads(r['Variants'])]
    return [(r['Traditional'], r['Pinyin'])]


drawable = lambda w: all(os.path.exists(os.path.join(data, 'hwd', 'package', c + '.json')) for c in re.findall('[㐀-鿿]', w))
plain = lambda p: re.sub(r"[\s'’\-]", '', p.lower()).replace('ɑ', 'a')
E = []
for i, (d, t) in enumerate(zip(D, T)):
    fz, fp = FIX.get(d[0], (None, None))
    mean, cls = clean_def(d[4])
    # practise the first variant; if it has no stroke data, take one of the same length that has (溼/濕 -> 濕)
    vs = [re.sub(r'[()（）]', '', v) for v in d[0].split('/')]
    ss = [re.sub(r'[()（）]', '', v) for v in t['Simplified'].split('/')]
    k = 0 if drawable(vs[0]) or vs[0] == '阿嬤' else next((j for j, v in enumerate(vs) if len(v) == len(vs[0]) and drawable(v)), 0)
    base, simp = vs[k], ss[k] if len(ss) == len(vs) else ss[0]
    E.append({'id': i, 'orig': d[0], 'word': base, 'tb': int(t['Level'][0]), 'tbx': t['Level'].endswith('*'), 'tc': '', 'tco': 0,
              'zhuyin': clean_zhuyin(fz or d[2]), 'pinyin': (fp or d[3]).replace('ɑ', 'a').replace('/', ' / '),
              'simp': simp if simp != base else '', 'pos': t['POS'] or '', 'def': mean, 'cls': cls,
              'cat': d[5] if d[1].startswith('Basic') else '', '_v': [(a, plain(b)) for a, b in variants(t)]})

# ---- TOCFL 2023 list: attach to the matching entry, add the rest ----
TC = {'L0': 'N', 'L1': 'A1', 'L2': 'A2', 'L3': 'B1', 'L4': 'B2', 'L5': 'C'}
index = collections.defaultdict(list)
for e in E:
    for w, p in e['_v']:
        index[w].append((e, p))
ced = {r['ID']: r for r in FC}
toneless = lambda p: ''.join(c for c in __import__('unicodedata').normalize('NFD', p) if not ('̀' <= c <= '̏' and c != '̈'))
added = nodef = 0
for n, f in enumerate(F, 1):
    vs = [(w, plain(p)) for w, p in variants(f)]
    hit = None
    for test in (lambda a, b: a == b, lambda a, b: toneless(a) == toneless(b), ):
        for w, p in vs:
            hit = next((e for e, q in index.get(w, []) if not e['tc'] and test(p, q)), None)
            if hit:
                break
        if hit:
            break
    lv = TC[f['ID'][:2]]
    if hit:
        hit['tc'], hit['tco'] = lv, n
        hit['pos'] = f['POS'] or hit['pos']
        continue
    # word with the optional part written out: 電視(機) -> 電視機
    best = max(vs, key=lambda v: len(v[0])) if '(' in f['Traditional'] else vs[0]
    word, py = best
    c = ced.get(f['ID'], {})
    mean, cls = clean_def((c.get('Meaning') or c.get('Definition') or c.get('CEDICT') or '').replace('/', ', '))
    same = next((e for e, q in index.get(word, []) if q == py), None)
    if same and same['def']:
        mean, cls = same['def'], same['cls']
    mean = mean or DEFS.get(word, '')
    syl = split_pinyin(py, len(re.findall('[㐀-鿿]', word)))
    if not syl:
        print('  cannot split', word, py)
    if not mean:
        nodef += 1
    simp = f['Simplified']
    sv = json.loads(f['Variants']) if f.get('Variants') else []
    simp = next((v['Simplified'] for v in sv if v['Traditional'] == word), simp)
    E.append({'id': len(E), 'orig': word, 'word': word, 'tb': 0, 'tbx': False, 'tc': lv, 'tco': n,
              'zhuyin': ' '.join(p2z(s) for s in syl) if syl else '', 'pinyin': py, 'simp': simp if simp != word else '',
              'pos': f['POS'], 'def': mean, 'cls': cls, 'cat': '', '_v': vs})
    added += 1
for e in E:
    del e['_v']
    e['def'] = e['def'] or DEFS.get(e['word'], '')
    n = len(re.findall('[㐀-鿿]', e['word']))
    if ' / ' not in e['zhuyin'] and len(syllables(e['zhuyin'])) != n:   # rows typed without spaces
        syl = split_pinyin(e['pinyin'], n)
        if syl:
            e['zhuyin'] = ' '.join(p2z(x) for x in syl)
chars, have = [], set()
for r in CH:                                    # 台/臺 is one entry with two forms
    for k, c in enumerate(r['Traditional'].split('/')):
        if c not in have:
            have.add(c)
            chars.append({'char': c, 'level': int(r['Level'][0]), 'alt': k > 0})
print('characters', len(CH), '| with variant forms', len(chars))
json.dump({'entries': E, 'chars': chars}, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
print('entries', len(E), '| added from TOCFL', added, '| without definition', nodef)
print('TOCFL', dict(collections.Counter(e['tc'] for e in E if e['tc'])), '| TBCL', dict(collections.Counter(e['tb'] for e in E)))
print('variant switched:', [(e['orig'], e['word']) for e in E if e['tb'] and e['word'] != re.sub(r'[()（）]', '', e['orig'].split('/')[0])])
print('no definition:', [e['word'] for e in E if not e['def']][:60])
bad = [(e['word'], e['zhuyin']) for e in E if len(syllables(e['zhuyin'].split(' / ')[0])) != len(re.findall('[㐀-鿿]', e['word']))]
print('syllable count mismatch', len(bad), bad[:20])
