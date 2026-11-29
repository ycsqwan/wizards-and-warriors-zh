# -*- coding: utf-8 -*-
"""Rewrite placeholder order in D6STRING translations so it matches the English."""
import json, re, sys

SPEC = re.compile(r'%(?:%|[-+ #0]*\d*(?:\.\d+)?(?:[hlL]{0,2})?[diouxXeEfgGaAcspn])')
P = r'D:\wwch\ref\zh_full.json'

FIX = {
    '7004': '%s 获得 %d 金币（来自 %s）',
    '8542': '修理 %s，费用 %d 金币 - 损伤 %d%c',
    '8543': '鉴定 %s，费用 %d 金币',
    '8629': '购买 %s，价格 %d 金币',
    '8630': '购买 %d %s，价格 %d 金币',
    '8634': '出售 %s，价格 %d 金币',
    '8635': '出售 %d %s，价格 %d 金币',
    '8661': '解除 %s 的诅咒，费用 %d 金币',
}

z = json.load(open(P, encoding='utf-8'))
for k, v in FIX.items():
    en = z[k]['en']
    assert SPEC.findall(en) == SPEC.findall(v), (k, SPEC.findall(en), SPEC.findall(v))
    z[k]['zh'] = v
json.dump(z, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('fixed', len(FIX))
# report any remaining mismatches
bad = 0
for k, rec in sorted(z.items(), key=lambda kv: int(kv[0])):
    a = SPEC.findall(rec['en']); b = SPEC.findall(rec.get('zh') or '')
    if a != b:
        bad += 1
        print('MISMATCH', k, a, b, repr(rec['en']), repr(rec.get('zh')))
print('remaining mismatches', bad)
