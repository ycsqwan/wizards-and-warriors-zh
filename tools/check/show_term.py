# -*- coding: utf-8 -*-
import json, os, re, collections, sys

REF = r'D:\wwch\ref'
WORK = r'D:\wwch\pakwork'
pairs = []
def add(en, zh, src):
    if en and zh and en.strip() and zh.strip():
        pairs.append((en, zh, src))

for k, v in json.load(open(os.path.join(REF, 'zh_full.json'), encoding='utf-8')).items():
    add(v.get('en', ''), v.get('zh', ''), 'd6')
tp_src = {e['key']: e['en'] for e in json.load(open(os.path.join(REF, 'textpak_source.json'), encoding='utf-8'))}
for k, zh in json.load(open(os.path.join(REF, 'textpak_zh.json'), encoding='utf-8')).items():
    add(tp_src.get(k, ''), zh, 'textpak')
dat_src = {}
for fn in ('item_names_source.json', 'dat_names_other_source.json', 'dat_names_mons_source.json'):
    p = os.path.join(REF, fn)
    if os.path.exists(p):
        for e in json.load(open(p, encoding='utf-8')):
            dat_src[e['key']] = e['en']
for k, zh in json.load(open(os.path.join(REF, 'dat_names_zh.json'), encoding='utf-8')).items():
    add(dat_src.get(k, ''), zh, 'dat')
sbzh = json.load(open(os.path.join(REF, 'sb_all_zh.json'), encoding='utf-8'))
for fn in ('GMDATA4_StringBuff.orig.TXT', 'NPCDATA4_StringBuff.orig.TXT'):
    for line in open(os.path.join(WORK, fn), encoding='utf-8', errors='replace'):
        m = re.match(r'^(gm|npc)=(\d+) (\d+) @= (.*)$', line.rstrip('\n'))
        if m:
            f = 'GMDATA.PAK' if m.group(1) == 'gm' else 'NPCDATA.PAK'
            add(m.group(4), sbzh.get('sb:%s:%s:%s' % (f, m.group(2), m.group(3)), ''), 'sb')

for term in sys.argv[1:]:
    hits = [(en, zh, s) for en, zh, s in pairs if re.search(r'\b' + re.escape(term) + r'\b', en)]
    print('==== %s  (%d)' % (term, len(hits)))
    for en, zh, s in hits[:6]:
        print('   [%s] %s' % (s, zh[:90]))
    print('   en:', hits[0][0][:120] if hits else '')
