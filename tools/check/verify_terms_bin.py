# -*- coding: utf-8 -*-
import sys
FILES = [r'D:\wwch\test_full\GMDATA.PAK', r'D:\wwch\test_full\NPCDATA.PAK', r'D:\wwch\test_full\TEXTPAK.000']
BAD = ['宇卡布', '申维基', '埃拉思梅多尔', '埃拉特梅多尔', '埃拉特施梅多尔', '瓦利亚', '许德拉']
GOOD = ['乌卡布', '辛维基', '埃拉特斯梅多尔', '瓦莱娅']
for p in FILES:
    b = open(p, 'rb').read()
    print(p.split('\\')[-1], len(b))
    for s in BAD:
        n = b.count(s.encode('gbk'))
        if n:
            print('   BAD  %-10s %d' % (s, n))
    for s in GOOD:
        print('   ok   %-10s %d' % (s, b.count(s.encode('gbk'))))
