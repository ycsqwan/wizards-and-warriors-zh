# -*- coding: utf-8 -*-
"""Find translated ~keyword~ markers (must stay English) and term variants."""
import json, os, re, collections

REF = r'D:\wwch\ref'
WORK = r'D:\wwch\pakwork'

def load_pairs():
    pairs = []
    for k, v in json.load(open(os.path.join(REF, 'zh_full.json'), encoding='utf-8')).items():
        pairs.append(('d6:' + k, v.get('en', ''), v.get('zh', '')))
    tp_src = {e['key']: e['en'] for e in json.load(open(os.path.join(REF, 'textpak_source.json'), encoding='utf-8'))}
    for k, zh in json.load(open(os.path.join(REF, 'textpak_zh.json'), encoding='utf-8')).items():
        pairs.append((k, tp_src.get(k, ''), zh))
    dat_src = {}
    for fn in ('item_names_source.json', 'dat_names_other_source.json', 'dat_names_mons_source.json'):
        p = os.path.join(REF, fn)
        if os.path.exists(p):
            for e in json.load(open(p, encoding='utf-8')):
                dat_src[e['key']] = e['en']
    for k, zh in json.load(open(os.path.join(REF, 'dat_names_zh.json'), encoding='utf-8')).items():
        pairs.append((k, dat_src.get(k, ''), zh))
    sbzh = json.load(open(os.path.join(REF, 'sb_all_zh.json'), encoding='utf-8'))
    for fn in ('GMDATA4_StringBuff.orig.TXT', 'NPCDATA4_StringBuff.orig.TXT'):
        for line in open(os.path.join(WORK, fn), encoding='utf-8', errors='replace'):
            m = re.match(r'^(gm|npc)=(\d+) (\d+) @= (.*)$', line.rstrip('\n'))
            if m:
                f = 'GMDATA.PAK' if m.group(1) == 'gm' else 'NPCDATA.PAK'
                key = 'sb:%s:%s:%s' % (f, m.group(2), m.group(3))
                pairs.append((key, m.group(4), sbzh.get(key, '')))
    return pairs

pairs = load_pairs()
print('pairs', len(pairs))

KW = re.compile(r'~([^~]{1,40})~')
bad_kw = []
kw_total = 0
for key, en, zh in pairs:
    for m in KW.finditer(zh):
        kw_total += 1
        if re.search(r'[\u4e00-\u9fff]', m.group(1)):
            bad_kw.append((key, m.group(1), zh[:80]))
print('~keyword~ total in zh:', kw_total, ' translated (BAD):', len(bad_kw))
for row in bad_kw[:25]:
    print('   %-24s ~%s~  | %s' % row)
print()

# English keywords that were dropped entirely (en had ~x~ but zh has none)
dropped = []
for key, en, zh in pairs:
    if '~' in en and '~' not in zh:
        dropped.append((key, en[:80], zh[:60]))
print('lines that lost all ~keyword~ markers:', len(dropped))
for row in dropped[:10]:
    print('   %-24s %s | %s' % row)
