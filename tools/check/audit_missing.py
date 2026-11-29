# -*- coding: utf-8 -*-
import json, os, re, sys

WORK = r'D:\wwch\pakwork'
REF = r'D:\wwch\ref'

def load(p):
    return json.load(open(p, encoding='utf-8'))

# 1) D6STRING
zf = load(os.path.join(REF, 'zh_full.json'))
d6_missing = [(k, v['en']) for k, v in zf.items() if not (v.get('zh') or '').strip()]

# 2) TEXTPAK
src = load(os.path.join(REF, 'textpak_source.json'))
tz = load(os.path.join(REF, 'textpak_zh.json'))
t_missing = [(e['key'], e['en']) for e in src if not (tz.get(e['key']) or '').strip()]

# 3) GMDATA / NPCDATA StringBuff
sbz = load(os.path.join(REF, 'sb_all_zh.json'))
sb_missing = []
for fn in ('GMDATA4_StringBuff.orig.TXT', 'NPCDATA4_StringBuff.orig.TXT'):
    for line in open(os.path.join(WORK, fn), encoding='utf-8', errors='replace').read().splitlines():
        m = re.match(r'^(gm|npc)=(\d+) (\d+) @= (.*)$', line)
        if not m:
            continue
        f = 'GMDATA.PAK' if m.group(1) == 'gm' else 'NPCDATA.PAK'
        key = 'sb:%s:%s:%s' % (f, m.group(2), m.group(3))
        if not (sbz.get(key) or '').strip():
            sb_missing.append((key, m.group(4)))

print('D6STRING missing', len(d6_missing))
print('TEXTPAK  missing', len(t_missing))
print('SB       missing', len(sb_missing),
      ' GMDATA', sum(1 for k, _ in sb_missing if 'GMDATA' in k),
      ' NPCDATA', sum(1 for k, _ in sb_missing if 'NPCDATA' in k))
for k, en in d6_missing[:6]:
    print('  D6', k, repr(en[:70]))
for k, en in t_missing[:4]:
    print('  TX', k, repr(en[:70]))
for k, en in sb_missing[:4]:
    print('  SB', k, repr(en[:70]))

json.dump({'d6': d6_missing, 'textpak': t_missing, 'sb': sb_missing},
          open(os.path.join(REF, 'todo_missing.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('wrote todo_missing.json')

# 4) what is already sitting in the *_remaining files?
for fn in ('textpak_remaining.json', 'sb_missing.json', 'npc_rem.json', 'pak_remaining.json'):
    p = os.path.join(REF, fn)
    if not os.path.exists(p):
        continue
    try:
        z = json.load(open(p, encoding='utf-8'))
    except Exception as e:
        print(fn, 'ERR', e); continue
    print(fn, type(z).__name__, len(z), repr(list(z)[:2])[:80])
