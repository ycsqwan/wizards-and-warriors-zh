# -*- coding: utf-8 -*-
"""Check that a play/test folder matches the frozen release snapshot.

usage: python verify_package.py <game-dir> [<release-dir>]
"""
import hashlib, os, sys

REL = r'D:\wwch\ref\release_20261128'
# game file <- release file
MAP = {
    'deep6.exe': 'deep6.gbk.exe',
    'D6STRING.DAT': 'D6STRING.DAT',
    'GMDATA.PAK': 'GMDATA.zh.pak',
    'NPCDATA.PAK': 'NPCDATA.zh.pak',
    'TEXTPAK.000': 'TEXTPAK.zh.000',
    'D6NPC.DAT': 'D6NPC.zh.dat',
    'D6PROP.DAT': 'D6PROP.zh.dat',
    'D6TRLIST.DAT': 'D6TRLIST.zh.dat',
    'D6MONS.DAT': 'D6MONS.zh.dat',
    'D6ITEM.DAT': 'D6ITEM.DAT',
}

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 16), b''):
            h.update(c)
    return h.hexdigest()

def main(game, rel=REL):
    bad = 0
    for g, r in sorted(MAP.items()):
        gp, rp = os.path.join(game, g), os.path.join(rel, r)
        if not os.path.exists(gp):
            print('MISSING  %-14s' % g); bad += 1; continue
        if not os.path.exists(rp):
            print('NO-REF   %-14s (%s)' % (g, r)); continue
        if sha(gp) != sha(rp):
            print('DIFF     %-14s != %s  (%d vs %d bytes)' % (g, r, os.path.getsize(gp), os.path.getsize(rp)))
            bad += 1
    fs = os.path.join(rel, 'fontset')
    if os.path.isdir(fs):
        n = 0
        for name in os.listdir(fs):
            if not (name.upper().endswith('.FNT') or name.upper().endswith('.P16')):
                continue
            gp = os.path.join(game, name)
            if os.path.exists(gp) and sha(gp) != sha(os.path.join(fs, name)):
                print('DIFF     %-14s != fontset/%s' % (name, name)); bad += 1
            n += 1
        print('fonts checked: %d' % n)
    print('problems:', bad)
    return 1 if bad else 0

if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1], *(sys.argv[2:3])))
