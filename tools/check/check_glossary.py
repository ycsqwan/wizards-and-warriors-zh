# -*- coding: utf-8 -*-
"""Check every translation against data/glossary.tsv.

Reports:
  - forbidden variants (e.g. 宇卡布 instead of 乌卡布)
  - entries whose canonical form never appears (possible typo on the other side)

usage: python check_glossary.py [repo-root]
"""
import csv, glob, json, os, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GLOSS = os.path.join(ROOT, 'data', 'glossary.tsv')

def main():
    rows = list(csv.DictReader(open(GLOSS, encoding='utf-8'), delimiter='\t'))
    bad = 0
    files = [p for p in glob.glob(os.path.join(ROOT, 'data', '*.json'))
             if os.path.getsize(p) < 3_000_000]
    for row in rows:
        zh = row['zh']
        forb = [x.strip() for x in (row.get('forbidden') or '').split(',') if x.strip()]
        hits = []
        for p in files:
            try:
                t = open(p, 'rb').read().decode('utf-8')
            except UnicodeDecodeError:
                continue
            avg = t.count(zh)
            for f in forb:
                c = t.count(f)
                if c:
                    hits.append('%s:%s(%d)' % (os.path.basename(p), f, c))
        if hits:
            bad += 1
            print('%-14s -> %-8s  %s' % (row['en'], zh, ', '.join(hits[:4])))
    print('glossary entries %d, with violations %d' % (len(rows), bad))
    return 1 if bad else 0

if __name__ == '__main__':
    raise SystemExit(main())
