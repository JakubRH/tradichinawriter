"""Traditional Chinese (Taiwan) edition of the myth stories.

The source texts in myths_data.py are Simplified. They are converted character by character (OpenCC s2tw plus the
hand-checked corrections below), so every character keeps the reading assigned by myth_tools.annotate.
"""
import re
import opencc
from myths_data import MYTHS, NAMES
from myth_tools import annotate, GLOSS_PY
from zhuyin import p2z

_cc = opencc.OpenCC('s2tw')
PRE = [('一点儿', '一点'), ('泥点儿', '泥点'), ('玩儿', '玩'), ('那儿', '那里'), ('姑娘', '姑娘')]          # no erhua in Taiwan
POST = [('海里', '海裡'), ('喂草', '餵草'), ('萬只喜鵲', '萬隻喜鵲'), ('聰明瞭', '聰明了'), ('遊得不好', '游得不好'),
        ('牛隻好', '牛只好'), ('噼裡啪啦', '噼里啪啦'), ('揹', '背'), ('嚐', '嘗'),
        ('“', '「'), ('”', '」'), ('‘', '『'), ('’', '』')]
ANIMAL = {'jade-rabbit', 'nian-monster', 'zodiac-race', 'jingwei-fills-the-sea'}       # 它 -> 牠 everywhere
ANIMAL_PART = {'nuwa-mends-the-sky': [('用它的四條腿', '用牠的四條腿')], 'monkey-king-is-born': [('它們很佩服', '牠們很佩服')]}
# readings used in Taiwan where the Mainland reading differs
TW_READ = {'名字': 'míng zi', '東西': 'dōng xi', '頭髮': 'tóu fǎ', '星星': 'xīng xing', '血': 'xiě', '媽媽': 'mā ma', '爸爸': 'bà ba',
           '奶奶': 'nǎi nai', '休息': 'xiū xí', '妻子': 'qī zi', '狐狸': 'hú li', '著急': 'zhāo jí', '結滿': 'jié mǎn', '突然': 'tú rán',
           '除夕': 'chú xì', '七夕': 'qī xì', '誰': 'shéi', '耳朵': 'ěr duo', '肚子': 'dù zi', '知識': 'zhī shì', '看看': 'kàn kan',
           '一場': 'yì chǎng'}


def pre(s):
    for a, b in PRE:
        s = s.replace(a, b)
    return s


def conv(s, slug=''):
    t = _cc.convert(s)
    for a, b in POST:
        t = t.replace(a, b)
    if slug in ANIMAL:
        t = t.replace('它', '牠')
    for a, b in ANIMAL_PART.get(slug, []):
        assert a in t or a not in _cc.convert(s), a
        t = t.replace(a, b)
    return t


def note(s):
    """English note with Chinese phrases inside; keeps the English apostrophes and quotes."""
    return re.sub(r'[㐀-鿿]+', lambda m: _cc.convert(m.group(0)), s)


def read(simp, slug=''):
    """[(traditional char, pinyin or None)]"""
    src = pre(simp)
    trad = conv(src, slug)
    assert len(src) == len(trad), (src, trad)
    ann = annotate(src)
    assert len(ann) == len(trad)
    out = [[t, p] for t, (_, p) in zip(trad, ann)]
    for w, py in TW_READ.items():
        for m in re.finditer(w, trad):
            for k, p in enumerate(py.split()):
                out[m.start() + k][1] = p
    for k, (c, p) in enumerate(out):                  # potential complements: full tone on 不, as in the TBCL list
        if c == '不' and p == 'bu':
            nxt = out[k + 1][1] if k + 1 < len(out) else ''
            out[k][1] = 'bú' if nxt and any(x in nxt for x in 'àèìòùǜ') else 'bù'
    return [tuple(x) for x in out]


def word_reading(w):
    if w in GLOSS_PY:
        return GLOSS_PY[w]
    return ' '.join(p for _, p in read(w) if p)


def zh(py):
    return p2z(py) if py else ''


STORIES = []
for m in MYTHS:
    g = []
    for w, en in m['gloss']:
        t = '里' if w == '里' else conv(pre(w), m['slug'])
        g.append((t, word_reading(w), en))
    STORIES.append({**m, 'zh': conv(m['zh'], m['slug']), 'note': note(m['note']),
                    'paras': [(conv(pre(z), m['slug']), read(z, m['slug']), en) for z, en in m['paras']], 'gloss': g})


class Segmenter:
    """Fewest-words segmentation with a fixed word list."""
    def __init__(self, vocab):
        self.v = set(vocab)
        self.n = max(map(len, self.v))

    def cut(self, text):
        out = []
        for run in re.findall('[㐀-鿿]+', text):
            best = [(0, 0, [])]
            for i in range(1, len(run) + 1):
                c = []
                for j in range(max(0, i - self.n), i):
                    w = run[j:i]
                    if len(w) == 1 or w in self.v:
                        b = best[j]
                        c.append((b[0] + 1, b[1] + (w not in self.v), b[2] + [w]))
                best.append(min(c, key=lambda x: (x[0], x[1])))
            out += best[-1][2]
        return out
