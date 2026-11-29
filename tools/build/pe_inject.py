# -*- coding: utf-8 -*-
"""PE 新月节注入器 —— 为 deep6.exe 增加 .wwzh 节，用于存放 hook 代码/码表

用法:
  python pe_inject.py <exe> [--out patched.exe] [--payload payload.bin]
"""
import struct, sys, os, argparse

SECTION_ALIGN = None
FILE_ALIGN = None


def align(x, a):
    return (x + a - 1) // a * a


def read_pe(path):
    b = bytearray(open(path, 'rb').read())
    pe = struct.unpack_from('<I', b, 0x3C)[0]
    assert b[pe:pe+4] == b'PE\0\0', 'not PE'
    num_sec = struct.unpack_from('<H', b, pe + 6)[0]
    size_opt = struct.unpack_from('<H', b, pe + 20)[0]
    opt = pe + 24
    sec_align = struct.unpack_from('<I', b, opt + 32)[0]
    file_align = struct.unpack_from('<I', b, opt + 36)[0]
    size_image = struct.unpack_from('<I', b, opt + 56)[0]
    imagebase = struct.unpack_from('<I', b, opt + 28)[0]
    secs = []
    off = opt + size_opt
    for i in range(num_sec):
        o = off + i * 40
        name = bytes(b[o:o+8]).rstrip(b'\0').decode('latin-1')
        vsz, va, rsz, ptr = struct.unpack_from('<IIII', b, o + 8)
        chars = struct.unpack_from('<I', b, o + 36)[0]
        # 统一使用绝对 VA（RVA + imagebase）
        secs.append(dict(name=name, vsz=vsz, va=imagebase + va, rsz=rsz,
                         ptr=ptr, chars=chars, hdr_off=o, rva=va))
    return dict(buf=b, pe=pe, num_sec=num_sec, size_opt=size_opt, opt=opt,
                sec_align=sec_align, file_align=file_align, imagebase=imagebase,
                size_image=imagebase + size_image, secs=secs)


def add_section(pe, name, payload, chars=0x60000020):
    """在 PE 末尾追加一个新节，返回 (new_va, new_raw_off)"""
    buf = pe['buf']
    sa, fa = pe['sec_align'], pe['file_align']
    last = pe['secs'][-1]
    # 新节虚拟地址：上一节 VA + max(VS,RS) 后对齐
    base = last['va'] + max(last['vsz'], last['rsz'])
    new_va = align(base, sa)
    # 原始数据放在文件末尾（overlay 之后），按 FileAlignment 对齐
    raw_off = align(len(buf), fa)
    raw_size = align(len(payload), fa)

    # 追加数据并补零
    if len(buf) < raw_off:
        buf += b'\0' * (raw_off - len(buf))
    buf += payload + b'\0' * (raw_size - len(payload))

    # section header
    hdr = bytearray(40)
    nb = name.encode('ascii')[:8]
    hdr[0:len(nb)] = nb
    # section header 里存的是 RVA
    struct.pack_into('<IIII', hdr, 8, len(payload),
                     new_va - pe['imagebase'], raw_size, raw_off)
    struct.pack_into('<H', hdr, 32, 0)      # SizeOfLinearCode 占位
    struct.pack_into('<I', hdr, 36, chars)

    sec_table_end = pe['opt'] + pe['size_opt'] + pe['num_sec'] * 40
    first_raw = min(s['ptr'] for s in pe['secs'] if s['rsz'] > 0 and s['ptr'] > 0)
    assert sec_table_end + 40 <= first_raw, 'no room for section header'

    buf[sec_table_end:sec_table_end + 40] = hdr
    struct.pack_into('<H', buf, pe['pe'] + 6, pe['num_sec'] + 1)
    new_image = align(new_va + len(payload), sa)
    struct.pack_into('<I', buf, pe['opt'] + 56,
                     new_image - pe['imagebase'])   # SizeOfImage 是 RVA 概念
    return new_va, raw_off


def patch_jmp(pe, va, target_va):
    """把 va 处改成 jmp rel32 -> target_va"""
    buf = pe['buf']
    off = va_to_off(pe, va)
    rel = target_va - (va + 5)
    buf[off] = 0xE9
    struct.pack_into('<i', buf, off + 1, rel)


def va_to_off(pe, va):
    va = va if va >= pe['imagebase'] else va + pe['imagebase']
    for s in pe['secs']:
        base = s['va']
        span = max(s['vsz'], s['rsz'])
        if base <= va < base + span:
            delta = va - base
            if delta >= s['rsz']:
                raise ValueError(f'{va:#x} lands in uninitialised tail of {s["name"]}')
            return s['ptr'] + delta
    raise ValueError(f'{va:#x} not in any section')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('exe')
    ap.add_argument('--out', default=None)
    ap.add_argument('--payload', default=None)
    ap.add_argument('--list', action='store_true')
    a = ap.parse_args()
    pe = read_pe(a.exe)
    print(f'sections={pe["num_sec"]} secAlign={pe["sec_align"]:#x} '
          f'fileAlign={pe["file_align"]:#x} sizeImage={pe["size_image"]:#x}')
    for s in pe['secs']:
        print(f'  {s["name"]:<9} VA={s["va"]:#x} VS={s["vsz"]:#x} '
              f'RAW={s["ptr"]:#x} RS={s["rsz"]:#x}')
    if a.payload:
        payload = open(a.payload, 'rb').read()
        va, raw = add_section(pe, '.wwzh', payload)
        print(f'added .wwzh VA={va:#x} raw={raw:#x} payload={len(payload)}B')
        out = a.out or a.exe + '.patched'
        open(out, 'wb').write(bytes(pe['buf']))
        print('wrote', out, len(pe['buf']))
