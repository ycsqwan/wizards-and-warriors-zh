# -*- coding: utf-8 -*-
"""Extend every .FNT with the same CJK slot layout.

Usage:
  python build_fontset.py --chars ref\\slot_chars.txt --map ref\\slot_map.txt \
      --out ref\\fontset_full --all

`--all` processes every D6FNT*.FNT; without it, only the files behind the
runtime font ids 0..16 are processed.
"""
import argparse
import glob
import os
import struct
import subprocess
import sys

SRC = r'D:\goggame\Wizards and Warriors'
FULL_FONT = r'D:\toolchain\Wenquanyi-Bitmap-Song-TTF.Batch\WenQuanYi Bitmap Song 15px.ttf'
SUB_FONT = r'D:\toolchain\wqy_subset_%dpx.ttf'
FUSION = {
    8:  r'D:\toolchain\fusion-pixel-font\downloads\fusion-pixel-font-8px-proportional-ttf-v2026.11.10\fusion-pixel-8px-proportional-zh_hans.ttf',
    10: r'D:\toolchain\fusion-pixel-font\downloads\fusion-pixel-font-10px-proportional-ttf-v2026.11.10\fusion-pixel-10px-proportional-zh_hans.ttf',
    12: r'D:\toolchain\fusion-pixel-font\downloads\fusion-pixel-font-12px-proportional-ttf-v2026.11.10\fusion-pixel-12px-proportional-zh_hans.ttf',
}
WQY = {
    12: r'D:\toolchain\WenQuanYi-Bitmap-Song-TTF\WenQuanYi Bitmap Song 12px.ttf',
    13: r'D:\toolchain\WenQuanYi-Bitmap-Song-TTF\WenQuanYi Bitmap Song 13px.ttf',
    14: r'D:\toolchain\WenQuanYi-Bitmap-Song-TTF\WenQuanYi Bitmap Song 14px.ttf',
    15: r'D:\toolchain\WenQuanYi-Bitmap-Song-TTF\WenQuanYi Bitmap Song 15px.ttf',
    16: r'D:\toolchain\WenQuanYi-Bitmap-Song-TTF\WenQuanYi Bitmap Song 16px.ttf',
}

# (cell width, cell height) -> (source px, glyph box, threshold)
PROFILES = {
    (6, 5):  (8, 5, 0.50),
    (6, 7):  (8, 6, 0.50),
    (6, 8):  (8, 6, 0.50),
    (8, 8):  (8, 7, 0.50),
    (8, 9):  (8, 8, 0.50),
    (8, 10): (8, 8, 0.50),
    (8, 11): (8, 8, 0.50),
    (9, 10): (8, 8, 0.50),
    (9, 11): (8, 8, 0.50),
    (10, 12): (10, 10, 0.50),
    (10, 13): (10, 10, 0.50),
    (11, 10): (10, 9, 0.50),
    (11, 12): (10, 10, 0.50),
    (11, 13): (10, 10, 0.50),
    (13, 11): (10, 10, 0.50),
    (13, 13): (12, 12, 0.50),
    (13, 16): (12, 12, 0.50),
    (14, 13): (12, 12, 0.50),
    (15, 15): (12, 12, 0.50),
    (16, 15): (12, 12, 0.50),
    (17, 11): (10, 10, 0.50),
    (17, 13): (10, 10, 0.50),
    (18, 16): (12, 14, 0.50),
    (19, 16): (12, 14, 0.50),
    (20, 16): (12, 14, 0.50),
    (20, 21): (12, 14, 0.50),
    (21, 18): (12, 15, 0.50),
    (22, 19): (12, 16, 0.50),
    (23, 17): (12, 15, 0.50),
    (25, 25): (12, 20, 0.50),
}


def profile(cw, h):
    if (cw, h) in PROFILES:
        return PROFILES[(cw, h)]
    m = min(cw, h)
    src = 16 if m >= 16 else (13 if m >= 13 else 12)
    box = max(5, m - 2)
    th = 0.60 if m >= 14 else 0.55
    return src, box, th


def font_for(src):
    if src in FUSION and os.path.exists(FUSION[src]):
        return FUSION[src]
    if src in WQY and os.path.exists(WQY[src]):
        return WQY[src]
    p = SUB_FONT % src
    return p if os.path.exists(p) else FULL_FONT


LOADED = [
    'D6FNT01.FNT', 'D6FNT08.FNT', 'D6FNT43.FNT',
    'D6FNT03.FNT', 'D6FNT04.FNT',
    'D6FNT54.FNT', 'D6FNT23.FNT', 'D6FNT28.FNT', 'D6FNT32.FNT', 'D6FNT33.FNT',
    'D6FNT11.FNT', 'D6FNT40.FNT',
    'D6FNT49.FNT', 'D6FNT42.FNT', 'D6FNT58.FNT', 'D6FNT50.FNT',
    'D6FNT47.FNT', 'D6FNT48.FNT', 'D6FNT53.FNT', 'D6FNT56.FNT',
    'D6FNT52.FNT', 'D6FNT25.FNT', 'D6FNT26.FNT', 'D6FNT27.FNT',
    'D6FNT14.FNT', 'D6FNT15.FNT', 'D6FNT20.FNT', 'D6FNT21.FNT',
    'D6FNT57.FNT',
]


def read_map(path):
    m = {}
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if line:
            cp, slot = line.split()
            m[int(cp, 16)] = int(slot)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chars', default=r'D:\wwch\ref\slot_chars.txt')
    ap.add_argument('--map', default=r'D:\wwch\ref\slot_map.txt')
    ap.add_argument('--out', default=r'D:\wwch\ref\fontset_full')
    ap.add_argument('--all', action='store_true')
    a = ap.parse_args()

    os.makedirs(a.out, exist_ok=True)
    canonical = read_map(a.map)
    files = ([os.path.basename(p) for p in glob.glob(os.path.join(SRC, 'D6FNT*.FNT'))]
             if a.all else LOADED)
    ok = 0
    for name in sorted(files):
        src = os.path.join(SRC, name)
        if not os.path.exists(src):
            print('MISSING', name)
            continue
        b = open(src, 'rb').read(14)
        cw, h, mode, cnt, _r1, _r2, stride = struct.unpack('<7H', b)
        src_px, box, th = profile(cw, h)
        out = os.path.join(a.out, name)
        mp = os.path.join(a.out, name + '.map')
        env = dict(os.environ)
        env.update(WW_SRC_FNT=src, WW_OUT_FNT=out, WW_MAP=mp,
                   WW_CELL_W=str(cw), WW_CELL_H=str(h), WW_STRIDE=str(stride),
                   WW_BOX=str(box), WW_SRC_PX=str(src_px), WW_THRESH=str(th),
                   WW_FONT=font_for(src_px), WW_FONT_FALLBACK=FULL_FONT,
                   WW_FALLBACK_PX='15',
                   WW_ADAPTIVE='0',
                   WW_QUIET='1',
                   PYTHONIOENCODING='utf-8', PYTHONUTF8='1')
        r = subprocess.run([sys.executable, r'D:\wwch\tools\make_ext_fnt.py', a.chars],
                           env=env, capture_output=True, text=True,
                           encoding='utf-8', errors='replace')
        if r.returncode:
            print('FAIL', name, r.stderr[-200:])
            continue
        got = read_map(mp)
        bad = [cp for cp, slot in canonical.items() if got.get(cp) != slot]
        if bad:
            print('MAP MISMATCH', name, len(bad))
            continue
        print('ok %-12s %2dx%-2d stride=%3d box=%2d size=%d'
              % (name, cw, h, stride, box, os.path.getsize(out)))
        ok += 1
    print('generated', ok, '/', len(files), '->', a.out)


if __name__ == '__main__':
    main()
