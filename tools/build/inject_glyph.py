# -*- coding: utf-8 -*-
"""把汉字字形注入 D6FNT*.FNT 的指定槽位（验证字体格式 / 制作扩展字库）

用法:
  python inject_glyph.py <fnt> <slot> <char> <out.fnt> [--font-face 宋体]
"""
import os, sys, struct, argparse, subprocess, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

RENDER_PS = r'''
param([string]$Char, [string]$Face, [int]$W, [int]$H, [string]$Out)
Add-Type -AssemblyName System.Drawing
$p = New-Object System.Drawing.Bitmap($W, $H)
$g = [System.Drawing.Graphics]::FromImage($p)
$g.Clear([System.Drawing.Color]::Black)
$f = New-Object System.Drawing.Font($Face, $H, [System.Drawing.FontStyle]::Regular, [System.Drawing.GraphicsUnit]::Pixel)
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::SingleBitPerPixelGridFit
$br = [System.Drawing.Brushes]::White
$g.DrawString($Char, $f, $br, (New-Object System.Drawing.PointF(0,0)))
$g.Save()
$sb = New-Object System.Text.StringBuilder
for ($y = 0; $y -lt $H; $y++) {
  for ($x = 0; $x -lt $W; $x++) {
    $c = $p.GetPixel($x, $y)
    [void]$sb.Append($(if ($c.R -gt 96) { '1' } else { '0' }))
  }
  [void]$sb.AppendLine()
}
[System.IO.File]::WriteAllText($Out, $sb.ToString(), [System.Text.Encoding]::ASCII)
'''

def render_mask(char, w, h, face='宋体'):
    tmp = tempfile.mkdtemp(prefix='glyph_')
    ps_path = os.path.join(tmp, 'r.ps1')
    out_path = os.path.join(tmp, 'mask.txt')
    with open(ps_path, 'w', encoding='utf-8') as f:
        f.write(RENDER_PS)
    r = subprocess.run(
        ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', ps_path,
         '-Char', char, '-Face', face, '-W', str(w), '-H', str(h), '-Out', out_path],
        capture_output=True, text=True, errors='replace')
    if not os.path.exists(out_path):
        raise RuntimeError('render failed: ' + (r.stderr or r.stdout)[:600])
    txt = open(out_path, encoding='ascii').read().splitlines()
    rows = [[1 if c == '1' else 0 for c in line] for line in txt if line]
    assert len(rows) == h, (len(rows), h)
    assert all(len(x) == w for x in rows), [len(x) for x in rows]
    return rows

def parse_fnt(path):
    b = open(path, 'rb').read()
    cw, h, mode, cnt, u4, u5, stride, defw = struct.unpack_from('<8H', b, 0)
    return dict(raw=b, cw=cw, h=h, mode=mode, cnt=cnt, stride=stride, defw=defw)

def inject(path, slot, char, outpath, face='宋体'):
    f = parse_fnt(path)
    cw, h, mode, stride = f['cw'], f['h'], f['mode'], f['stride']
    gw_max = min(cw, (stride - 2) // h)
    print(f'{os.path.basename(path)}: cell={cw}x{h} mode={mode} stride={stride} max_gw={gw_max}')
    mask = render_mask(char, gw_max, h, face)
    fg = 0x0F if mode else 0x01
    block = bytearray(struct.pack('<H', gw_max))
    for y in range(h):
        row = mask[y]
        block += bytes(fg if row[x] else 0x00 for x in range(gw_max))
    assert len(block) <= stride, (len(block), stride)
    raw = bytearray(f['raw'])
    off = 14 + slot * stride
    rec = bytearray(raw[off:off + stride])
    rec[0:len(block)] = block
    if len(block) < stride:
        rec[len(block):] = b'\x00' * (stride - len(block))
    raw[off:off + stride] = rec
    open(outpath, 'wb').write(bytes(raw))
    same = len(raw) == len(f['raw'])
    print(f'injected "{char}" -> slot {slot}, size {len(raw)} (unchanged={same})')

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('fnt'); ap.add_argument('slot', type=int)
    ap.add_argument('char'); ap.add_argument('out')
    ap.add_argument('--font-face', default='宋体')
    a = ap.parse_args()
    inject(a.fnt, a.slot, a.char, a.out, a.font_face)
