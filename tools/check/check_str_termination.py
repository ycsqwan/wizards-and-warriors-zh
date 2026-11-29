# -*- coding: utf-8 -*-
"""Report string fields with no NUL inside their fixed-size slot."""
import sys, os, re
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'ref', 'OpenDeep6SDK', 'formats'))
import d6data

TABLES = [
    ('D6ITEM.DAT', d6data.ItemTable),
    ('D6PROP.DAT', d6data.PropTable),
    ('D6NPC.DAT', d6data.NpcTable),
    ('D6MONS.DAT', d6data.MonsTable),
    ('D6TREAS.DAT', d6data.TreasTable),
    ('D6TRLIST.DAT', d6data.TrListTable),
    ('D6MONSND.DAT', d6data.MonSndTable),
    ('D6SMIT00.DAT', d6data.SmitInv if hasattr(d6data, 'SmitInv') else None),
]

def cstr_ok(buf):
    return buf.find(b'\0') >= 0

def scan(root):
    print('root:', root)
    total = 0
    for fname, cls in TABLES:
        if cls is None:
            continue
        try:
            p = d6data.find_file(root, fname)
        except Exception:
            print('  %-14s MISSING' % fname); continue
        data = open(p, 'rb').read()
        try:
            t = cls.parse(data)
        except Exception as e:
            print('  %-14s PARSE FAIL %s' % (fname, e)); continue
        rec_cls = cls.REC
        bad = []
        for i, r in enumerate(t.records, 1):
            for f in rec_cls.FIELDS:
                m = re.match(r'str(\d+)$', f.fmt)
                if not m:
                    continue
                n = int(m.group(1))
                buf = r.raw[f.off:f.off + n]
                if buf and len(buf) == n and not cstr_ok(buf):
                    bad.append((i, f.name, n, bytes(buf)))
        total += len(bad)
        print('  %-14s recs=%-4d badstr=%d' % (fname, len(t.records), len(bad)))
        for i, nm, n, buf in bad[:8]:
            print('      #%-4d %-10s [%d] %r' % (i, nm, n, buf))
    print('  TOTAL bad string slots:', total)

if __name__ == '__main__':
    for root in sys.argv[1:]:
        scan(root)
