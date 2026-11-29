# -*- coding: utf-8 -*-
"""回填 TEXTPAK.000 旁白，保持记录长度不变。"""
import json
import os

SRC = r'D:\goggame\Wizards and Warriors\TEXTPAK.000'
OUT = r'D:\wwch\ref\TEXTPAK.zh.000'
ENT = r'D:\wwch\ref\textpak_source.json'
ZH = r'D:\wwch\ref\textpak_zh.json'


def main():
    b = bytearray(open(SRC, 'rb').read())
    entries = json.load(open(ENT, encoding='utf-8'))
    zh = json.load(open(ZH, encoding='utf-8')) if os.path.exists(ZH) else {}
    applied = 0
    for e in entries:
        v = zh.get(e['key'])
        if not v:
            continue
        raw = v.strip().encode('gbk')
        assert len(raw) + 1 <= e['length'], (e['key'], len(raw) + 1, e['length'])
        off = e['offset']
        b[off:off + e['length']] = raw + b'\x00' * (e['length'] - len(raw))
        applied += 1
    open(OUT, 'wb').write(bytes(b))
    print(f'applied {applied}/{len(entries)} -> {OUT}, size={len(b)}')


if __name__ == '__main__':
    main()
