# -*- coding: utf-8 -*-
"""Allocate a stable GBK -> glyph-slot map for the full translation set.

Slots start at 128.  Slot 255 (0xFF) is reserved with a dummy glyph because the
retail blitter treats 0xFF specially.  Real characters continue at 256.
The resulting character list is fed to every font generator, so all fonts share
the same slot layout.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glossary

ROOT = r'D:\wwch\ref'
ZH = os.path.join(ROOT, 'zh_full.json')
EXTRA = [
    os.path.join(ROOT, 'dat_names_zh.json'),
    os.path.join(ROOT, 'dat_names_other_zh.json'),
    os.path.join(ROOT, 'dat_names_mons_zh.json'),
    os.path.join(ROOT, 'pak_strings_zh.json'),
    os.path.join(ROOT, 'sb_all_zh.json'),
    os.path.join(ROOT, 'textpak_zh.json'),
    os.path.join(ROOT, 'rsp_zh.json'),
]
CHARS_OUT = os.path.join(ROOT, 'slot_chars.txt')
MAP_OUT = os.path.join(ROOT, 'slot_map.txt')
REPORT = os.path.join(ROOT, 'slot_report.json')

DUMMY = '\uFFFD'          # placeholder record at slot 255, never referenced


def add_text(chars, text):
    for c in glossary.resolve(text) or '':
        if ord(c) > 0x7F:
            chars.add(c)


def main():
    data = json.load(open(ZH, encoding='utf-8'))
    chars = set()
    empty = 0
    for rid, rec in data.items():
        zh = rec.get('zh', '')
        if not zh:
            empty += 1
            continue
        add_text(chars, zh)

    extra_count = 0
    for path in EXTRA:
        if not os.path.exists(path):
            continue
        obj = json.load(open(path, encoding='utf-8'))
        for val in obj.values():
            if isinstance(val, str) and val:
                add_text(chars, val)
                extra_count += 1

    ordered = sorted(chars)
    bad_gbk = [c for c in ordered if len(c.encode('gbk', errors='replace')) != 2]
    ordered = [c for c in ordered if c not in bad_gbk]

    # reserve 255: positions 0..126 -> 128..254, position 127 -> 255 (dummy),
    # positions 128.. -> 256...
    seq = []
    slots = {}
    for i, c in enumerate(ordered):
        slot = 128 + i if i < 127 else 128 + i + 1
        slots[c] = slot
        seq.append(c)
        if i == 126:
            seq.append(DUMMY)

    open(CHARS_OUT, 'w', encoding='utf-8').write(''.join(seq))
    with open(MAP_OUT, 'w', encoding='utf-8') as f:
        for c in ordered:
            f.write('%04X %d\n' % (ord(c), slots[c]))

    report = {
        'translated_records': len(data) - empty,
        'empty_records': empty,
        'unique_cjk': len(ordered),
        'max_slot': max(slots.values()) if slots else 0,
        'dummy_slot': 255 if len(ordered) > 127 else None,
        'bad_gbk': ['%04X %s' % (ord(c), c) for c in bad_gbk],
    }
    json.dump(report, open(REPORT, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(json.dumps(report, ensure_ascii=False, indent=1))
    print('wrote', CHARS_OUT, MAP_OUT, REPORT)


if __name__ == '__main__':
    main()
