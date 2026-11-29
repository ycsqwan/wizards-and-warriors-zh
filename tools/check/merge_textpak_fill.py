# -*- coding: utf-8 -*-
"""Merge the 89 new TEXTPAK strings into textpak_zh.json and list coverage."""
import json, os, sys
REF = r'D:\wwch\ref'
zh = json.load(open(os.path.join(REF, 'textpak_zh.json'), encoding='utf-8'))
fill = json.load(open(os.path.join(REF, 'textpak_fill.json'), encoding='utf-8'))
before = len(zh)
zh.update(fill)
json.dump(zh, open(os.path.join(REF, 'textpak_zh.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
src = json.load(open(os.path.join(REF, 'textpak_source.json'), encoding='utf-8'))
missing = [e['key'] for e in src if not (zh.get(e['key']) or '').strip()]
print('textpak_zh %d -> %d, source %d, missing %d' % (before, len(zh), len(src), len(missing)))
if missing:
    print(' ', missing[:10])
