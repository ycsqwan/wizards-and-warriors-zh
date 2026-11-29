# -*- coding: utf-8 -*-
"""把 dat_names_zh.json 回填到 D6ITEM.DAT。

只改记录 i 的 +0..+44 两个名称字段；记录 0 的 +0 是文件头，不动。
"""
import json
import os

N, STRIDE, CAP = 858, 284, 22
SRC = r'D:\wwch\backup\D6ITEM.DAT.orig'
ZH = r'D:\wwch\ref\dat_names_zh.json'
OUT = r'D:\wwch\ref\D6ITEM.zh.dat'


def main():
    b = bytearray(open(SRC, 'rb').read())
    assert len(b) == N * STRIDE, (len(b), N * STRIDE)
    orig = bytes(b)
    zh = json.load(open(ZH, encoding='utf-8'))
    for fn in ('item_qc_overlay.json', 'item_manual_zh.json'):
        p = os.path.join(os.path.dirname(ZH), fn)
        if os.path.exists(p):
            zh.update(json.load(open(p, encoding='utf-8')))

    # 去重表按 (字段, 原文) 建索引；同一原文在多个记录中复用。
    entries = json.load(open(r'D:\wwch\ref\item_names_source.json', encoding='utf-8'))
    tr = {}
    for e in entries:
        tr[(e['field'], e['en'])] = zh[e['key']]
    src = {}
    for i in range(N):
        base = i * STRIDE
        for field, off in (('u', 0), ('n', CAP)):
            if i == 0 and field == 'u':
                continue
            en = bytes(orig[base + off:base + off + CAP]).split(b'\x00')[0].decode('latin-1')
            src[(field, en)] = None
    missing = [k for k in src if k[1] and k not in tr]
    if missing:
        raise SystemExit(f'missing translations: {missing[:5]}')

    changed = 0
    for i in range(N):
        base = i * STRIDE
        for field, off in (('u', 0), ('n', CAP)):
            if i == 0 and field == 'u':
                continue
            en = bytes(orig[base + off:base + off + CAP]).split(b'\x00')[0].decode('latin-1')
            if not en:
                continue
            text = tr[(field, en)]
            raw = text.encode('gbk')
            assert len(raw) < CAP, (i, field, text, len(raw))
            b[base + off:base + off + CAP] = raw + b'\x00' * (CAP - len(raw))
            changed += 1

    # 只允许名称字段变化
    for i in range(N):
        base = i * STRIDE
        start = 4 if i == 0 else 0
        assert bytes(b[base + 44:base + STRIDE]) == orig[base + 44:base + STRIDE]
        if i == 0:
            assert bytes(b[:4]) == orig[:4]

    open(OUT, 'wb').write(bytes(b))
    print(f'wrote {OUT}: {len(b)} bytes, fields={changed}, '
          f'changed bytes~{sum(1 for x, y in zip(b, orig) if x != y)}')


if __name__ == '__main__':
    main()
