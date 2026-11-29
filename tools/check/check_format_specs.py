# -*- coding: utf-8 -*-
"""Compare printf-style format specifiers between two D6STRING.DAT files."""
import struct, sys, re

SPEC = re.compile(r'%(?:%|[-+ #0]*\d*(?:\.\d+)?(?:[hlL]{0,2})?[diouxXeEfgGaAcspn])')

def load(path):
    d = open(path, 'rb').read()
    n = struct.unpack_from('<I', d, 0)[0]
    out = {}
    for i in range(n):
        sid, off = struct.unpack_from('<II', d, 4 + 8 * i)
        z = d.find(b'\0', off)
        out[sid] = d[off:z] if z >= 0 else d[off:]
    return out

def specs(b):
    return SPEC.findall(b.decode('latin-1'))

a = load(sys.argv[1])
b = load(sys.argv[2])
diffs = 0
for sid in sorted(a):
    sa, sb = specs(a[sid]), specs(b[sid])
    if sa != sb:
        diffs += 1
        if diffs <= 60:
            print('#%d' % sid)
            print('   orig %-22s %r' % (''.join(sa), a[sid][:90]))
            print('   zh   %-22s %r' % (''.join(sb), b[sid][:90]))
print('entries', len(a), 'spec mismatches', diffs)
