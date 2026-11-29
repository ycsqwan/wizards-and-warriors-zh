# -*- coding: utf-8 -*-
"""Unify proper-noun renderings across every translation JSON."""
import glob, os, sys

REF = r'D:\wwch\ref'
FIX = [
    ('宇卡布', '乌卡布'),
    ('申维基', '辛维基'),
    ('埃拉思梅多尔', '埃拉特斯梅多尔'),
    ('埃拉特梅多尔', '埃拉特斯梅多尔'),
    ('埃拉特施梅多尔', '埃拉特斯梅多尔'),
    ('瓦利亚之门', '瓦莱娅之门'),
    ('瓦利亚村', '瓦莱娅村'),
    ('瓦利亚', '瓦莱娅'),
    ('许德拉', '九头蛇'),
]

def main():
    files = sorted(glob.glob(os.path.join(REF, '*.json')))
    total = 0
    for p in files:
        if os.path.getsize(p) > 3_000_000:
            continue
        raw = open(p, 'rb').read()
        try:
            t = raw.decode('utf-8')
        except UnicodeDecodeError:
            continue
        n = 0
        for a, b in FIX:
            c = t.count(a)
            if c:
                t = t.replace(a, b)
                n += c
        if n:
            open(p, 'wb').write(t.encode('utf-8'))
            print('%-32s %d' % (os.path.basename(p), n))
            total += n
    print('total replacements', total)

if __name__ == '__main__':
    main()
