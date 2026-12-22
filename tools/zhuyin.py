"""Pinyin <-> zhuyin helpers (one syllable at a time)."""
import re
from pypinyin import Style, pinyin_dict
from pypinyin.style import convert


def p2z(p):
    """'hǎo' -> 'ㄏㄠˇ', 'de' -> '˙ㄉㄜ' (neutral tone dot first, as printed in Taiwan)."""
    p = p.lower()
    if p in ('r', 'er'):
        return '˙ㄦ' if p == 'er' else 'ㄦ'
    z = convert(p, Style.BOPOMOFO, True, default=p)
    return '˙' + z[:-1] if z.endswith('˙') else z


Z2P = {}
for _v in pinyin_dict.pinyin_dict.values():
    for _s in _v.split(','):
        Z2P.setdefault(p2z(_s), _s)
        _t = ''.join({'ā': 'a', 'á': 'a', 'ǎ': 'a', 'à': 'a', 'ē': 'e', 'é': 'e', 'ě': 'e', 'è': 'e', 'ī': 'i', 'í': 'i',
                      'ǐ': 'i', 'ì': 'i', 'ō': 'o', 'ó': 'o', 'ǒ': 'o', 'ò': 'o', 'ū': 'u', 'ú': 'u', 'ǔ': 'u', 'ù': 'u',
                      'ǖ': 'ü', 'ǘ': 'ü', 'ǚ': 'ü', 'ǜ': 'ü'}.get(ch, ch) for ch in _s)
        Z2P.setdefault(p2z(_t), _t)
Z2P['ㄦ'] = 'r'
SYL = re.compile(r'˙?[ㄅ-ㄩ]+[ˊˇˋ]?')


def syllables(z):
    return SYL.findall(z)


def split_pinyin(p, n):
    """Split unspaced pinyin into n syllables, or None."""
    known = set(Z2P.values())
    p = re.sub(r"[\s'’\-]", '', p.lower())

    def go(s, k):
        if k == 0:
            return [] if not s else None
        for m in range(min(6, len(s)), 0, -1):
            if s[:m] in known:
                rest = go(s[m:], k - 1)
                if rest is not None:
                    return [s[:m]] + rest
        return None
    return go(p, n)
