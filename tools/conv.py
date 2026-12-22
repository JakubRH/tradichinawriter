import re,json,opencc
from myths_data import MYTHS,NAMES
cc=opencc.OpenCC('s2tw')
for m in MYTHS:
    print('##',m['slug'],cc.convert(m['zh']))
    for z,_ in m['paras']:
        t=cc.convert(z); assert len(t)==len(z),(z,t); print(t)
    print('G',' '.join(cc.convert(w) for w,_ in m['gloss'])); print('N',m['note'])
