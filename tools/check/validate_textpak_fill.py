# -*- coding: utf-8 -*-
"""Validate the 89 new TEXTPAK strings: separators, length, charset, GBK."""
import json, os, re

REF = r'D:\wwch\ref'
src = {e['key']: e for e in json.load(open(os.path.join(REF, 'textpak_source.json'), encoding='utf-8'))}
fill = json.load(open(os.path.join(REF, 'textpak_fill.json'), encoding='utf-8'))

chars = set()
for line in open(os.path.join(REF, 'slot_map.txt'), encoding='utf-8'):
    line = line.strip()
    if line:
        cp, _ = line.split()
        chars.add(chr(int(cp, 16)))

bad = 0
for k, zh in fill.items():
    e = src[k]
    en = e['en']
    issues = []
    # separators: count of @ and ]
    for sep in ('@', ']'):
        if en.count(sep) != zh.count(sep):
            issues.append('sep %s %d->%d' % (sep, en.count(sep), zh.count(sep)))
    raw = zh.encode('gbk', errors='replace')
    if b'?' in raw and '?' not in zh:
        issues.append('gbk-unencodable')
    if len(raw) + 1 > e['length']:
        issues.append('too long %d+1 > %d' % (len(raw), e['length']))
    missing = sorted(set(zh) - chars - set('@] '))
    if missing:
        issues.append('chars not in font: %s' % ''.join(missing))
    if issues:
        bad += 1
        print('%-11s %s' % (k, '; '.join(issues)))
print('checked', len(fill), 'bad', bad)
