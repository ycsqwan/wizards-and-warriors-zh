# -*- coding: utf-8 -*-
"""Build an (English, Chinese) corpus and mine proper-noun renderings."""
import json, os, re, collections

REF = r'D:\wwch\ref'
WORK = r'D:\wwch\pakwork'

pairs = []   # (en, zh, source)

def add(en, zh, src):
    if en and zh and en.strip() and zh.strip():
        pairs.append((en, zh, src))

# D6STRING
for k, v in json.load(open(os.path.join(REF, 'zh_full.json'), encoding='utf-8')).items():
    add(v.get('en', ''), v.get('zh', ''), 'd6')

# TEXTPAK
tp_src = {e['key']: e['en'] for e in json.load(open(os.path.join(REF, 'textpak_source.json'), encoding='utf-8'))}
tp_zh = json.load(open(os.path.join(REF, 'textpak_zh.json'), encoding='utf-8'))
for k, zh in tp_zh.items():
    add(tp_src.get(k, ''), zh, 'textpak')

# DAT names
dat_src = {}
for fn in ('item_names_source.json', 'dat_names_other_source.json', 'dat_names_mons_source.json'):
    p = os.path.join(REF, fn)
    if os.path.exists(p):
        for e in json.load(open(p, encoding='utf-8')):
            dat_src[e['key']] = e['en']
dat_zh = json.load(open(os.path.join(REF, 'dat_names_zh.json'), encoding='utf-8'))
for k, zh in dat_zh.items():
    add(dat_src.get(k, ''), zh, 'dat')

# StringBuff: en from orig TXT, zh from sb_all_zh
sbzh = json.load(open(os.path.join(REF, 'sb_all_zh.json'), encoding='utf-8'))
for fn in ('GMDATA4_StringBuff.orig.TXT', 'NPCDATA4_StringBuff.orig.TXT'):
    for line in open(os.path.join(WORK, fn), encoding='utf-8', errors='replace'):
        m = re.match(r'^(gm|npc)=(\d+) (\d+) @= (.*)$', line.rstrip('\n'))
        if not m:
            continue
        f = 'GMDATA.PAK' if m.group(1) == 'gm' else 'NPCDATA.PAK'
        key = 'sb:%s:%s:%s' % (f, m.group(2), m.group(3))
        add(m.group(4), sbzh.get(key, ''), 'sb')

# rsp (en is latin-1-mangled GBK; fix)
for e in json.load(open(os.path.join(REF, 'rsp_source.json'), encoding='utf-8')):
    en = e.get('en', '')
    try:
        en = en.encode('latin-1').decode('gbk')
    except Exception:
        pass
    add(en, json.load(open(os.path.join(REF, 'rsp_zh.json'), encoding='utf-8')).get(e['key'], ''), 'rsp')

print('pairs', len(pairs))

TOKEN = re.compile(r"[A-Z][a-zA-Z'’\-]+(?:\s+[A-Z][a-zA-Z'’\-]+){0,3}")
STOP = set('''The A An And But For Nor Or So Yet You Your Yours He She It They We I His Her Their Our My
This That These Those There Then Than When While With Without Within Into Onto Upon From Over Under
As At By In On To Of Is Are Was Were Be Been Being Do Does Did Have Has Had Not No Yes If All Any
Some More Most Much Many Such Very Just Only Also Even Still Soon Now Here What Who Whom Which Why How
Lord King Queen Sir Lady Master Father Mother Brother Sister Son Daughter'''.split())

cnt = collections.Counter()
for en, zh, src in pairs:
    for m in TOKEN.finditer(en):
        t = m.group().strip()
        cnt[t] += 1

# keep multiword, or single words that look like names (appear mid-sentence too)
cands = []
for t, c in cnt.items():
    words = t.split()
    if len(words) > 1:
        cands.append((c, t))
    elif len(t) >= 3 and t not in STOP and c >= 3:
        cands.append((c, t))
cands.sort(reverse=True)

CJK = re.compile(r'[\u4e00-\u9fff]{2,8}')

def variants(term):
    texts = [zh for en, zh, _ in pairs if re.search(r'\b' + re.escape(term) + r'\b', en)]
    grams = collections.Counter()
    for zh in texts:
        for m in CJK.finditer(zh):
            s = m.group()
            for n in range(2, min(6, len(s)) + 1):
                for i in range(len(s) - n + 1):
                    grams[s[i:i + n]] += 1
    # keep longest-ish frequent grams, drop substrings of a better gram with same count
    items = [(g, c) for g, c in grams.items() if c >= 2]
    items.sort(key=lambda x: (-x[1], -len(x[0])))
    out = []
    for g, c in items:
        if any(g != h and g in h and c <= c2 for h, c2 in items):
            continue
        out.append((g, c))
        if len(out) >= 4:
            break
    return texts, out

with open(r'D:\wwch\temp\terms.tsv', 'w', encoding='utf-8') as f:
    f.write('count\tterm\tzh_variants\tn\n')
    for c, t in cands[:400]:
        texts, v = variants(t)
        f.write('%d\t%s\t%s\t%d\n' % (c, t, ' | '.join('%s(%d)' % x for x in v), len(texts)))
print('wrote terms.tsv; candidates', len(cands))
for c, t in cands[:25]:
    texts, v = variants(t)
    print('%-4d %-28s %s' % (c, t, ' | '.join('%s(%d)' % x for x in v)))
