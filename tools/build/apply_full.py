# -*- coding: utf-8 -*-
"""Install a full translation set into D6STRING.DAT without moving untouched strings.

Translations that fit their original record are written in place.  Longer ones
are appended at the end of the file and only that record's offset is updated.
All other offsets stay byte-identical.
"""
import argparse
import json
import os
import re
import shutil
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glossary

SRC = r'D:\goggame\Wizards and Warriors\D6STRING.DAT'

# Watcom's printf consumes arguments in the order the specifiers appear, so a
# translation must keep the same specifier sequence.  Swapping %s and %d turns
# a price into a pointer and crashes in the runtime strlen (0x5AE09C).
SPEC = re.compile(r'%(?:%|[-+ #0]*\d*(?:\.\d+)?(?:[hlL]{0,2})?[diouxXeEfgGaAcspn])')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', required=True)
    ap.add_argument('--zh', default=r'D:\wwch\ref\zh_full.json')
    a = ap.parse_args()

    dat = os.path.join(a.game, 'D6STRING.DAT')
    orig = dat + '.orig'
    src = orig if os.path.exists(orig) else SRC
    b = bytearray(open(src, 'rb').read())
    n = struct.unpack_from('<I', b, 0)[0]

    translations = json.load(open(a.zh, encoding='utf-8'))
    changed = 0
    tail = 0
    order_bad = []
    for i in range(n):
        rid, off = struct.unpack_from('<II', b, 4 + i * 8)
        end = b.find(b'\0', off)
        if end < 0:
            raise SystemExit('unterminated string id %d' % rid)
        oldlen = end - off
        rec = translations.get(str(rid))
        if not rec:
            continue
        zh = rec.get('zh', '')
        if not zh:
            continue
        zh = glossary.resolve(zh)
        raw = zh.encode('gbk')
        # the English original is still in the file at this point
        en = b[off:end].decode('latin-1')
        if SPEC.findall(en) != SPEC.findall(zh):
            order_bad.append((rid, SPEC.findall(en), SPEC.findall(zh)))
            continue
        if len(raw) <= oldlen:
            b[off:off + oldlen] = raw + b'\0' * (oldlen - len(raw))
        else:
            new_off = len(b)
            b += raw + b'\0'
            struct.pack_into('<I', b, 4 + i * 8 + 4, new_off)
            tail += 1
        changed += 1

    if not os.path.exists(orig):
        shutil.copy2(dat, orig)
    open(dat, 'wb').write(bytes(b))
    if order_bad:
        print('SKIPPED %d records whose %% specifier order differs from English:' % len(order_bad))
        for rid, en, zh in order_bad[:20]:
            print('  #%d  en=%s  zh=%s' % (rid, ''.join(en), ''.join(zh)))
    print('patched %d records (%d appended at tail); file %d -> %d bytes'
          % (changed, tail, os.path.getsize(src), len(b)))
    return 1 if order_bad else 0


if __name__ == '__main__':
    raise SystemExit(main())
