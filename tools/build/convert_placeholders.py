# -*- coding: utf-8 -*-
"""Replace canonical Chinese terms with {{English}} placeholders.

Only the files whose builders we control are touched. Longest term first so a
term that contains another is replaced whole.
"""
import glob, os, sys

sys.path.insert(0, r'D:\wwch\tools')
import glossary

REF = r'D:\wwch\ref'
FILES = ['zh_full.json', 'textpak_zh.json', 'textpak_fill.json',
         'draw_map.json', 'draw_map.with_items.json', 'reply_map.json']
FILES += [os.path.basename(p) for p in glob.glob(os.path.join(REF, '*sb*_zh.json'))]
FILES += ['sb_existing.json']

def main():
    terms = sorted(glossary.load(), key=lambda x: -len(x[1]))
    total = 0
    for fn in sorted(set(FILES)):
        p = os.path.join(REF, fn)
        if not os.path.exists(p):
            continue
        raw = open(p, 'rb').read()
        try:
            t = raw.decode('utf-8')
        except UnicodeDecodeError:
            continue
        n = 0
        for en, zh in terms:
            ph = '{{%s}}' % en
            c = t.count(zh)
            if c:
                t = t.replace(zh, ph)
                n += c
        if n:
            open(p, 'wb').write(t.encode('utf-8'))
            print('%-32s %d' % (fn, n))
            total += n
    print('total placeholders', total)

if __name__ == '__main__':
    main()
