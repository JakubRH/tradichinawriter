"""Installable / offline version of the site: manifest, icons, service worker, stroke packs.

Usage: python3 build_pwa.py <merged.json> <data_dir> <out_dir>        (run after build_site.py)
"""
import hashlib, io, json, os, re, shutil, sys
import cairosvg
from PIL import Image

merged_path, data, out = sys.argv[1:4]
here = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(merged_path, encoding='utf-8'))
P = lambda *a: os.path.join(out, *a)
os.makedirs(P('assets', 'icons'), exist_ok=True)
os.makedirs(P('offline'), exist_ok=True)
shutil.copy(os.path.join(here, 'hanzi-writer.min.js'), P('assets', 'hanzi-writer.min.js'))

# ---------- icons (寫 from the stroke outlines) ----------
sd = lambda c: json.load(open(os.path.join(data, 'hwd', 'package', c + '.json'), encoding='utf-8'))
paths = ''.join(f'<path d="{d}"/>' for d in sd('寫')['strokes'])


def icon(name, size, share, radius):
    s = share / 1024 * 512
    off = (512 - share * 512) / 2
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><rect width="512" height="512" rx="{radius}" fill="#111111"/>'
           f'<g fill="#ffd700" transform="translate({off},{off}) scale({s}) translate(0,900) scale(1,-1)">{paths}</g></svg>')
    cairosvg.svg2png(bytestring=svg.encode(), write_to=P('assets', 'icons', name), output_width=size, output_height=size)


icon('icon-192.png', 192, .8, 90)
icon('icon-512.png', 512, .8, 90)
icon('maskable-512.png', 512, .58, 0)      # safe zone for round Android icons

json.dump({
    'name': 'Tradi China Writer', 'short_name': 'Tradi Writer', 'id': '/', 'start_url': '/', 'scope': '/', 'display': 'standalone',
    'description': 'Practise writing Traditional Chinese characters: stroke order, zhuyin, pinyin and TOCFL word lists.',
    'lang': 'en', 'categories': ['education'], 'background_color': '#111111', 'theme_color': '#111111',
    'icons': [{'src': '/assets/icons/icon-192.png', 'sizes': '192x192', 'type': 'image/png'},
              {'src': '/assets/icons/icon-512.png', 'sizes': '512x512', 'type': 'image/png'},
              {'src': '/assets/icons/maskable-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'maskable'}],
    'shortcuts': [{'name': 'TOCFL word lists', 'url': '/tocfl/'}, {'name': 'Chinese myths', 'url': '/myths/'}, {'name': 'Make a worksheet', 'url': '/worksheets/custom/'}],
}, open(P('manifest.webmanifest'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- stroke packs ----------
cjk = lambda w: re.findall('[㐀-鿿]', w)
E = M['entries']
basic = {c for e in E if e['tc'] in ('N', 'A1', 'A2') or 1 <= e['tb'] <= 3 for c in cjk(e['word'])} | {c['char'] for c in M['chars'] if c['level'] <= 3}
every = {c for e in E for c in cjk(e['word'])} | {c['char'] for c in M['chars']}
for name, chars in (('basic', basic), ('rest', every - basic)):
    d = {c: sd(c) for c in sorted(chars) if os.path.exists(os.path.join(data, 'hwd', 'package', c + '.json'))}
    json.dump(d, open(P('offline', f'strokes-{name}.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('pack', name, len(d), 'characters', round(os.path.getsize(P('offline', f'strokes-{name}.json')) / 1e6, 1), 'MB')
stories = sorted(f for f in os.listdir(P('myths')) if os.path.exists(P('myths', f, 'index.html')))
json.dump(['/myths/'] + [f'/myths/{s}/' for s in stories] + [f'/myths/img/{s}.svg' for s in stories] + ['/tocfl/', '/tocfl/novice/', '/tocfl/band-a/', '/worksheets/custom/', '/assets/worksheet.css'],
          open(P('offline', 'pages.json'), 'w'))

# ---------- offline page, scripts ----------
open(P('offline.html'), 'w', encoding='utf-8').write('''<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">
<title>Offline | Tradi China Writer</title><link rel="stylesheet" href="/assets/pages.css"></head>
<body><main><h1>This page is not saved</h1><p>You are offline and this page has not been opened before. The <a href="/">writer</a> and the pages you saved still work.</p></main></body></html>
''')
shutil.copy(os.path.join(here, 'pwa.js'), P('assets', 'pwa.js'))
h = hashlib.sha1()
for f in ('index.html', 'offline.html', 'assets/pages.css', 'assets/pwa.js', 'assets/hanzi-writer.min.js', 'manifest.webmanifest'):
    h.update(open(P(f), 'rb').read())
sw = open(os.path.join(here, 'sw.js'), encoding='utf-8').read().replace('__VERSION__', h.hexdigest()[:10])
open(P('sw.js'), 'w', encoding='utf-8').write(sw)
print('service worker', h.hexdigest()[:10])
