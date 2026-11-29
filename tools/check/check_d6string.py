# -*- coding: utf-8 -*-
"""Validate D6STRING.DAT layout: offsets in range, NUL-terminated, no overlap."""
import struct, sys, hashlib, os

def check(path, label):
    d = open(path, 'rb').read()
    n = struct.unpack_from('<I', d, 0)[0]
    ents = [struct.unpack_from('<II', d, 4 + 8 * i) for i in range(n)]
    pool = 4 + 8 * n
    print('== %s  size=%d  n=%d pool@%d' % (label, len(d), n, pool))
    print('   sha256', hashlib.sha256(d).hexdigest()[:16])
    ids = [e[0] for e in ents]
    print('   ids sorted:', ids == sorted(ids), ' dup ids:', len(ids) - len(set(ids)))
    offs = [e[1] for e in ents]
    print('   offs sorted:', offs == sorted(offs))
    bad = 0
    for sid, off in ents:
        if not (pool <= off < len(d)):
            print('   BAD-OFF id=%d off=%d' % (sid, off)); bad += 1; continue
        z = d.find(b'\0', off)
        if z < 0:
            print('   NO-NUL id=%d off=%d' % (sid, off)); bad += 1
    # coverage: strings should tile the pool exactly in offset order
    order = sorted((off, sid) for sid, off in ents)
    pos = pool
    gaps = []
    for off, sid in order:
        if off != pos:
            gaps.append((sid, pos, off))
        z = d.find(b'\0', off)
        pos = z + 1
    if pos != len(d):
        gaps.append(('tail', pos, len(d)))
    print('   layout gaps:', len(gaps), gaps[:6])
    print('   problems:', bad)
    return d

a = check(sys.argv[1], 'arg1')
if len(sys.argv) > 2:
    b = check(sys.argv[2], 'arg2')
