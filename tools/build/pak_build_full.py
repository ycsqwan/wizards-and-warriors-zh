# -*- coding: utf-8 -*-
"""用 sb_existing + sb*_zh 生成 GMDATA/NPCDATA StringBuff，并调用 parser.exe -pack。"""
import glob
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glossary

WORK = r'D:\wwch\pakwork'
PARSER = os.path.join(WORK, 'parser.exe')
EXIST = r'D:\wwch\ref\sb_existing.json'
OUT_ALL = r'D:\wwch\ref\sb_all_zh.json'
SPECS = [
    ('GMDATA4_StringBuff.orig.TXT', 'GMDATA4_StringBuff.TXT'),
    ('NPCDATA4_StringBuff.orig.TXT', 'NPCDATA4_StringBuff.TXT'),
]


def main():
    tr = json.load(open(EXIST, encoding='utf-8'))
    for p in sorted(glob.glob(r'D:\wwch\ref\*sb*_zh.json')):
        try:
            tr.update(json.load(open(p, encoding='utf-8')))
        except Exception:
            pass
    json.dump(tr, open(OUT_ALL, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('translations', len(tr))
    for src, dst in SPECS:
        lines = open(os.path.join(WORK, src), encoding='utf-8',
                     errors='replace').read().splitlines()
        out = []
        n = 0
        for line in lines:
            m = re.match(r'^(gm|npc)=(\d+) (\d+) @= (.*)$', line)
            if m:
                file = 'GMDATA.PAK' if m.group(1) == 'gm' else 'NPCDATA.PAK'
                key = f'sb:{file}:{m.group(2)}:{m.group(3)}'
                v = tr.get(key)
                if v:
                    line = f'{m.group(1)}={m.group(2)} {m.group(3)} @= {glossary.resolve(v)}'
                    n += 1
            out.append(line)
        open(os.path.join(WORK, dst), 'w', encoding='gbk',
             errors='replace').write('\n'.join(out) + '\n')
        print(dst, 'translated lines', n, '/', len(lines))
    r = subprocess.run([PARSER, '-pack'], cwd=WORK, capture_output=True,
                       text=True, encoding='utf-8', errors='replace')
    print(r.stdout)
    if r.returncode:
        print(r.stderr)


if __name__ == '__main__':
    main()
