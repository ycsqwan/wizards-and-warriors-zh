# -*- coding: utf-8 -*-
"""Compare printf specifier order for TEXTPAK (and any TextPak-like file)."""
import sys, os, re
sys.path.insert(0, r'D:\wwch\ref\OpenDeep6SDK\formats')
import d6data

SPEC = re.compile(r'%(?:%|[-+ #0]*\d*(?:\.\d+)?(?:[hlL]{0,2})?[diouxXeEfgGaAcspn])')

def load(p):
    t = d6data.TextPak.parse(open(p, 'rb').read())
    return {tid: t.text(tid) for tid in t.texts}

a = load(sys.argv[1])
b = load(sys.argv[2])
bad = 0
withspec = 0
for tid in sorted(a):
    ta, tb = a[tid], b.get(tid)
    if ta is None or tb is None:
        continue
    sa, sb = SPEC.findall(ta), SPEC.findall(tb)
    if sa:
        withspec += 1
    if sa != sb:
        bad += 1
        print('id', tid, 'orig', sa, repr(ta[:80]))
        print('        zh ', sb, repr(tb[:80]))
print('ids', len(a), 'with specs', withspec, 'mismatches', bad)
