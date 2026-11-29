# -*- coding: utf-8 -*-
"""List every byte range that differs between the retail and patched exe."""
import struct, sys

A = r'D:\wwch\backup\deep6.exe.orig'
B = r'D:\wwch\ref\deep6.gbk.full.exe'
a = open(A, 'rb').read()
b = open(B, 'rb').read()
print('orig', len(a), 'patched', len(b))

def secs(d):
    pe = struct.unpack_from('<I', d, 0x3c)[0]
    n = struct.unpack_from('<H', d, pe + 6)[0]
    o = struct.unpack_from('<H', d, pe + 20)[0]
    base = pe + 24 + o
    out = []
    for i in range(n):
        p = base + i * 40
        name = d[p:p + 8].rstrip(b'\0').decode('latin1')
        vsz, va, rsz, raw = struct.unpack_from('<IIII', d, p + 8)
        out.append((name, va, rsz, raw))
    return out

S = secs(a)
def va(off):
    for name, sva, rsz, raw in S:
        if raw <= off < raw + rsz:
            return sva + (off - raw)
    return None

n = min(len(a), len(b))
runs = []
i = 0
while i < n:
    if a[i] == b[i]:
        i += 1; continue
    j = i
    while j < n and a[j] != b[j]:
        j += 1
    runs.append((i, j))
    i = j
print('diff runs in common prefix:', len(runs))
for s, e in runs:
    v = va(s)
    print('  file %08x..%08x  va %s  len %d  %s -> %s' % (
        s, e, ('%08x' % v) if v else '-', e - s,
        a[s:e].hex(), b[s:e].hex()))
print('tail appended:', len(b) - len(a), 'bytes')
