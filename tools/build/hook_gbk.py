# -*- coding: utf-8 -*-
"""Build deep6.gbk.exe: minimal double-byte DrawString patch.

Copies the retail Font_DrawString body to .rsrc, replaces the character index
calculation with a GBK -> glyph-slot lookup, and appends a 64K-entry table.
The rest of the original loop (blitter calls, advance, width check) is kept
byte-for-byte, so the engine ABI is untouched.
"""
import json
import os
import struct
import sys

sys.path.insert(0, r'D:\wwch\tools')
from pe_inject import read_pe, patch_jmp, va_to_off
from x86enc import Asm, EAX, ECX, EDX, EBX, EBP, ESI, EDI
import glossary

ORIG = r'D:\wwch\backup\deep6.exe.orig'
OUT = os.environ.get('WW_OUT_EXE', r'D:\wwch\ref\deep6.gbk.exe')
MAP = os.environ.get('WW_MAP', r'D:\wwch\ref\var_12px_t65.map')

SRC_LO, SRC_HI = 0x424C94, 0x424DC9
BLIT_M0, BLIT_M1 = 0x43A48F, 0x43A615


def build_helpers(body_va, asm_base, back1_off, back2_off, table_va):
    a = Asm(asm_base)
    a.label('decode')
    # Entry: EBP = current string byte, EBX = record stride, EDX = 0.
    a.push_r(ECX)
    a.movzx_r32_mem8(EAX, EBP, 0)       # b0
    a.cmp_r_imm(EAX, 0x81)
    a.jcc_l('b', 'dec_single')
    a.shl_r_imm(EAX, 8)
    a.movzx_r32_mem8(ECX, EBP, 1)       # b1
    a.add_r_r(EAX, ECX)                 # EAX = GBK code
    # movzx eax, word ptr [eax*2 + table_va]
    a._add(b'\x0F\xB7\x04\x45' + struct.pack('<I', table_va & 0xFFFFFFFF))
    a.jmp_l('dec_mul')
    a.label('dec_single')               # EAX = ASCII byte
    a.label('dec_mul')
    a.mov_r_r(EDX, EAX)                 # EDX = glyph slot
    a.imul_r_r(EDX, EBX)                # EDX *= stride
    a.pop_r(ECX)
    a.pop_r(EAX)                        # drop the return address
    a.jmp_rel(body_va + back1_off)

    a.label('advance')
    a.push_r(EAX)
    a.movzx_r32_mem8(EAX, EBP, 0)
    a.cmp_r_imm(EAX, 0x81)
    a.jcc_l('b', 'adv_one')
    a.add_r_imm(EBP, 2)
    a.jmp_l('adv_chk')
    a.label('adv_one')
    a.inc_r(EBP)
    a.label('adv_chk')
    a.movzx_r32_mem8(EAX, EBP, 0)
    a.test_r_r(EAX, EAX)                # set ZF for the following jne
    a.pop_r(EAX)
    a.pop_r(ECX)                        # drop return address, keep ZF
    a.jmp_rel(body_va + back2_off)
    return a.resolve(), a.labels['decode'], a.labels['advance']


def build_metrics(base, table_va):
    """Full replacements for Font_StrWidth and Font_StrMax (EAX/EDX/EBX ABI)."""
    a = Asm(base)

    # ---- int StrWidth(fontId EAX, str EDX) ----
    a.label('strwidth')
    a.push_r(EBP)
    a.push_r(EBX)
    a.push_r(ECX)
    a.push_r(ESI)
    a.push_r(EDI)
    a.mov_r_r(EBX, EAX)
    a._add(b'\x8B\x0C\x9D\x18\x74\x6B\x00')      # mov ecx,[ebx*4+0x6b7418]
    a.mov_r_mem_bp(EDI, ECX, 0x0E)               # glyph base
    a.mov_r_mem_bp(ESI, ECX, 0x0A)               # stride<<16
    a.sar_r_imm(ESI, 0x10)
    a.mov_r_mem_bp(ECX, ECX, 6)                  # default<<16
    a.sar_r_imm(ECX, 0x10)
    a.xor_r_r(EAX, EAX)                          # total
    a.label('sw_loop')
    a.movzx_r32_mem8(EBP, EDX, 0)
    a.test_r_r(EBP, EBP)
    a.jcc_l('e', 'sw_done')
    a.cmp_r_imm(EBP, 0x81)
    a.jcc_l('b', 'sw_one')
    a.movzx_r32_mem8(EBX, EDX, 1)
    a.shl_r_imm(EBP, 8)
    a.add_r_r(EBP, EBX)
    # movzx ebp, word ptr [ebp*2 + table]
    a._add(b'\x0F\xB7\x2C\x6D' + struct.pack('<I', table_va & 0xFFFFFFFF))
    a.add_r_imm(EDX, 2)
    a.jmp_l('sw_have')
    a.label('sw_one')
    a.mov_r_r(EBX, EBP)
    a.inc_r(EDX)
    a.label('sw_have')
    a.mov_r_r(EBX, EBP)
    a.imul_r_r(EBX, ESI)
    a._add(b'\x0F\xBF\x1C\x1F')                  # movsx ebx, word [edi+ebx]
    a.add_r_r(EAX, EBX)
    a.add_r_r(EAX, ECX)
    a.jmp_l('sw_loop')
    a.label('sw_done')
    a.pop_r(EDI)
    a.pop_r(ESI)
    a.pop_r(ECX)
    a.pop_r(EBX)
    a.pop_r(EBP)
    a.ret()

    # ---- int StrMax(fontId EAX, str EDX, maxPx EBX) ----
    a.label('strmax')
    a.push_r(EBP)
    a.push_r(EBX)
    a.push_r(ECX)
    a.push_r(ESI)
    a.push_r(EDI)
    a.sub_esp_imm(8)
    a.mov_mem_esp_r(4, EBX)                      # [esp+4] = maxPx
    a.mov_r_r(EBX, EAX)                          # fontId
    a._add(b'\x8B\x0C\x9D\x18\x74\x6B\x00')      # mov ecx,[ebx*4+0x6b7418]
    a.mov_r_mem_bp(EDI, ECX, 0x0E)
    a.mov_r_mem_bp(ESI, ECX, 0x0A)
    a.sar_r_imm(ESI, 0x10)
    a.mov_r_mem_bp(ECX, ECX, 6)
    a.sar_r_imm(ECX, 0x10)
    a.mov_mem_esp_r(0, ECX)                      # [esp] = default
    a.xor_r_r(EAX, EAX)                          # total
    a.xor_r_r(EBX, EBX)                          # count
    a.label('sm_loop')
    a.movzx_r32_mem8(ECX, EDX, 0)
    a.test_r_r(ECX, ECX)
    a.jcc_l('e', 'sm_done')
    a.cmp_r_imm(ECX, 0x81)
    a.jcc_l('b', 'sm_one')
    a.movzx_r32_mem8(EBP, EDX, 1)
    a.shl_r_imm(ECX, 8)
    a.add_r_r(ECX, EBP)
    # movzx ecx, word ptr [ecx*2 + table]
    a._add(b'\x0F\xB7\x0C\x4D' + struct.pack('<I', table_va & 0xFFFFFFFF))
    a.add_r_imm(EDX, 2)
    a.jmp_l('sm_have')
    a.label('sm_one')
    a.mov_r_r(EBP, ECX)
    a.inc_r(EDX)
    a.label('sm_have')
    a.mov_r_r(ECX, EBP)
    a.imul_r_r(ECX, ESI)
    a._add(b'\x0F\xBF\x0C\x0F')                  # movsx ecx, word [edi+ecx]
    a.add_r_r(EAX, ECX)
    a._add(b'\x03\x04\x24')                      # add eax,[esp]
    a._add(b'\x3B\x44\x24\x04')                  # cmp eax,[esp+4]
    a.jcc_l('g', 'sm_done')
    # Return a BYTE offset, not a character count, for DBCS text.
    a.cmp_r_imm(EBP, 0x81)
    a.jcc_l('b', 'sm_inc1')
    a.add_r_imm(EBX, 2)
    a.jmp_l('sm_next')
    a.label('sm_inc1')
    a.inc_r(EBX)
    a.label('sm_next')
    a.jmp_l('sm_loop')
    a.label('sm_done')
    a.mov_r_r(EAX, EBX)
    a.add_esp_imm(8)
    a.pop_r(EDI)
    a.pop_r(ESI)
    a.pop_r(ECX)
    a.pop_r(EBX)
    a.pop_r(EBP)
    a.ret()

    return a.resolve(), a.labels['strwidth'], a.labels['strmax']


def build_revstrmax(base, table_va):
    """GBK-aware Font_RevStrMax(fontId EAX, str EDX, maxPx EBX).

    Returns the byte offset of the suffix that fits, matching the original
    ASCII-only routine.  Walking forward is used to find character starts so
    a GBK trail byte is never mistaken for a standalone ASCII byte.
    """
    a = Asm(base)
    a.push_r(EBP)
    a.push_r(EBX)
    a.push_r(ECX)
    a.push_r(ESI)
    a.push_r(EDI)
    a.sub_esp_imm(16)
    a.mov_mem_esp_r(12, EBX)                 # maxPx
    a.mov_r_r(EBP, EDX)                      # str
    a.mov_r_r(EBX, EAX)                      # fontId
    a._add(b'\x8B\x0C\x9D\x18\x74\x6B\x00')  # mov ecx,[ebx*4+0x6b7418]
    a.mov_r_mem_bp(EDI, ECX, 0x0E)           # glyph base
    a.mov_r_mem_bp(ESI, ECX, 0x0A)           # stride<<16
    a.sar_r_imm(ESI, 0x10)
    a.mov_mem_esp_r(8, ESI)                  # stride
    a.mov_r_mem_bp(ECX, ECX, 6)              # default<<16
    a.sar_r_imm(ECX, 0x10)
    a.mov_mem_esp_r(4, ECX)                  # default
    a.mov_r_r(EDX, EBP)
    a.label('rlen')
    a.movzx_r32_mem8(ECX, EDX, 0)
    a.test_r_r(ECX, ECX)
    a.jcc_l('e', 'rlen_done')
    a.inc_r(EDX)
    a.jmp_l('rlen')
    a.label('rlen_done')                     # EDX = terminator
    a.label('rwalk')
    a._add(b'\x39\xEA')                      # cmp edx, ebp
    a.jcc_l('be', 'rall')
    # find the start of the last character before EDX
    a.mov_r_r(EBX, EBP)
    a.label('rfind')
    a._add(b'\x39\xD3')                      # cmp ebx, edx
    a.jcc_l('ae', 'rfound')
    a.movzx_r32_mem8(ECX, EBX, 0)
    a.cmp_r_imm(ECX, 0x81)
    a.jcc_l('b', 'radv1')
    a.movzx_r32_mem8(ESI, EBX, 1)
    a.cmp_r_imm(ESI, 0x40)
    a.jcc_l('b', 'radv1')
    a.add_r_imm(EBX, 2)
    a.jmp_l('rfind')
    a.label('radv1')
    a.inc_r(EBX)
    a.jmp_l('rfind')
    a.label('rfound')
    a.movzx_r32_mem8(ECX, EBX, 0)
    a.cmp_r_imm(ECX, 0x81)
    a.jcc_l('b', 'rone')
    a.movzx_r32_mem8(ESI, EBX, 1)
    a.shl_r_imm(ECX, 8)
    a.add_r_r(ECX, ESI)
    a._add(b'\x0F\xB7\x34\x4D' +
           struct.pack('<I', table_va & 0xFFFFFFFF))
    a.jmp_l('rhave')
    a.label('rone')
    a.mov_r_r(ESI, ECX)
    a.label('rhave')
    a.mov_r_r(ECX, ESI)
    a._add(b'\x0F\xAF\x4C\x24\x08')          # imul ecx,[esp+8]
    a._add(b'\x0F\xBF\x0C\x0F')              # movsx ecx,word [edi+ecx]
    a._add(b'\x03\x4C\x24\x04')              # add ecx,[esp+4]
    a._add(b'\x03\xC1')                      # add eax,ecx
    a._add(b'\x3B\x44\x24\x0C')              # cmp eax,[esp+12]
    a.jcc_l('g', 'rstop')
    a.mov_r_r(EDX, EBX)
    a.jmp_l('rwalk')
    a.label('rstop')
    a.mov_r_r(EAX, EBX)
    a.jmp_l('rdone')
    a.label('rall')
    a.xor_r_r(EAX, EAX)
    a.label('rdone')
    a.add_esp_imm(16)
    a.pop_r(EDI)
    a.pop_r(ESI)
    a.pop_r(ECX)
    a.pop_r(EBX)
    a.pop_r(EBP)
    a.ret()
    return a.resolve(), 0



def build_reply_data(base, mapping):
    """Layout: u32 count, count*(en_ptr,zh_ptr), en strings, zh strings."""
    items = sorted(mapping.items(), key=lambda kv: kv[0])
    n = len(items)
    table_off = 4
    strings_off = table_off + n * 8
    en_blob = b''.join(k.encode('ascii', 'replace') + b'\x00' for k, _ in items)
    zh_blob = b''.join(v.encode('gbk', 'replace') + b'\x00' for _, v in items)
    en_base = base + strings_off
    zh_base = en_base + len(en_blob)
    table = bytearray(struct.pack('<I', n))
    en_pos = 0
    zh_pos = 0
    for k, v in items:
        table += struct.pack('<II', en_base + en_pos, zh_base + zh_pos)
        en_pos += len(k.encode('ascii', 'replace')) + 1
        zh_pos += len(v.encode('gbk', 'replace')) + 1
    return bytes(table) + en_blob + zh_blob


def build_reply_code(base, count_va, table_va, back_va):
    """Wrapper for DecodeString: replace exact English reply text with Chinese."""
    a = Asm(base)
    a.push_r(ECX)
    a.push_r(ESI)
    a.push_r(EDI)
    a.push_r(EBP)
    a.sub_esp_imm(8)
    a.mov_mem_esp_r(0, EAX)          # original dest
    a.mov_mem_esp_r(4, EDX)          # original source
    a.mov_r_r(ESI, EDX)
    a.mov_r_mem_abs(ECX, count_va)
    a.mov_r_imm(EBX, table_va)
    a.label('rm_loop')
    a.test_r_r(ECX, ECX)
    a.jcc_l('e', 'rm_none')
    a.mov_r_mem_bp(EDI, EBX, 0)
    a.push_r(ECX)
    a.mov_r_r(EAX, ESI)
    a.mov_r_r(EDX, EDI)
    a.call_rel(0x5AB7F0)
    a.pop_r(ECX)
    a.test_r_r(EAX, EAX)
    a.jcc_l('e', 'rm_found')
    a.add_r_imm(EBX, 8)
    a.dec_r(ECX)
    a.jmp_l('rm_loop')
    a.label('rm_found')
    a.mov_r_mem_bp(EDX, EBX, 4)
    a.mov_r_mem_esp(EAX, 0)
    a.jmp_rel(back_va)
    a.label('rm_none')
    a.mov_r_mem_esp(EAX, 0)
    a.mov_r_mem_esp(EDX, 4)
    a.jmp_rel(back_va)
    return a.resolve()



def build_draw_map(base, count_va, table_va, back_va):
    """Map exact English reply strings to Chinese at Font_DrawString entry."""
    a = Asm(base)
    a.push_r(EAX)
    a.push_r(EBX)
    a.push_r(ECX)
    a.push_r(ESI)
    a.push_r(EDI)
    a.push_r(EBP)
    a.mov_r_r(EBP, EDX)
    a.movzx_r32_mem8(EAX, EBP, 0)
    a.test_r_r(EAX, EAX)
    a.jcc_l('e', 'dm_none')
    a.cmp_r_imm(EAX, 0x81)
    a.jcc_l('ae', 'dm_none')
    a.mov_r_r(ESI, EBP)
    a.mov_r_mem_abs(ECX, count_va)
    a.mov_r_imm(EBX, table_va)
    a.label('dm_loop')
    a.test_r_r(ECX, ECX)
    a.jcc_l('e', 'dm_none')
    a.mov_r_mem_bp(EDI, EBX, 0)
    a.push_r(ECX)
    a.mov_r_r(EAX, ESI)
    a.mov_r_r(EDX, EDI)
    a.call_rel(0x5AB7F0)
    a.pop_r(ECX)
    a.test_r_r(EAX, EAX)
    a.jcc_l('e', 'dm_found')
    a.add_r_imm(EBX, 8)
    a.dec_r(ECX)
    a.jmp_l('dm_loop')
    a.label('dm_found')
    a.mov_r_mem_bp(EDX, EBX, 4)
    a.jmp_l('dm_restore')
    a.label('dm_none')
    a.mov_r_r(EDX, EBP)
    a.label('dm_restore')
    a.pop_r(EBP)
    a.pop_r(EDI)
    a.pop_r(ESI)
    a.pop_r(ECX)
    a.pop_r(EBX)
    a.pop_r(EAX)
    a.jmp_rel(back_va)
    return a.resolve()


def load_table(path):
    table = bytearray(65536 * 2)
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        cp_hex, slot = line.split()
        ch = chr(int(cp_hex, 16))
        gbk = ch.encode('gbk')
        if len(gbk) != 2:
            continue
        code = (gbk[0] << 8) | gbk[1]
        struct.pack_into('<H', table, code * 2, int(slot))
    return bytes(table)


def patch_call(pe, va, target_va):
    buf = pe['buf']
    off = va_to_off(pe, va)
    rel = target_va - (va + 5)
    buf[off] = 0xE8
    struct.pack_into('<i', buf, off + 1, rel)


def main():
    raw, off = None, None
    b = open(ORIG, 'rb').read()

    def file_off(va):
        pe = read_pe(ORIG)
        for s in pe['secs']:
            if s['va'] <= va < s['va'] + s['rsz']:
                return s['ptr'] + (va - s['va'])
        raise ValueError(hex(va))

    body = bytearray(b[file_off(SRC_LO):file_off(SRC_LO) + (SRC_HI - SRC_LO)])
    table = load_table(MAP)
    print('body', len(body), 'table', len(table))

    import capstone
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    reloc = {}
    for ins in md.disasm(bytes(body), SRC_LO):
        if ins.mnemonic == 'call' and ins.operands and \
           ins.operands[0].type == capstone.x86.X86_OP_IMM:
            tgt = ins.operands[0].imm
            if tgt in (BLIT_M0, BLIT_M1):
                reloc[ins.address - SRC_LO] = (ins.size, tgt)
    print('relocations', [(hex(k), hex(v[1])) for k, v in reloc.items()])

    pe = read_pe(ORIG)
    buf = pe['buf']
    fa = pe['file_align']
    rsrc = [s for s in pe['secs'] if s['name'] == '.rsrc'][0]

    file_off_code = (len(buf) + fa - 1) // fa * fa
    if len(buf) < file_off_code:
        buf += b'\x00' * (file_off_code - len(buf))
    code_file_off = len(buf)
    code_va = rsrc['va'] + (code_file_off - rsrc['ptr'])

    L = len(body)
    hva, d_off, a_off = build_helpers(code_va, code_va + L, 0x069, 0x126, 0)
    table_va = code_va + L + len(hva)
    hva2, d2, a2 = build_helpers(code_va, code_va + L, 0x069, 0x126, table_va)
    assert len(hva) == len(hva2) and d_off == d2 and a_off == a2
    hva = hva2
    metrics_va = table_va + len(table)
    mbytes, sw_off, sm_off = build_metrics(metrics_va, table_va)
    rev_va = metrics_va + len(mbytes)
    rbytes, _ = build_revstrmax(rev_va, table_va)
    reply_map = json.load(open(r'D:\wwch\ref\draw_map.json',
                               encoding='utf-8'))
    reply_map = {k: glossary.resolve(v) for k, v in reply_map.items()}
    reply_data_va = rev_va + len(rbytes)
    reply_data_va = (reply_data_va + 3) & ~3
    reply_pad = b'\x00' * (reply_data_va - (rev_va + len(rbytes)))
    reply_data = build_reply_data(reply_data_va, reply_map)
    reply_code_va = (reply_data_va + len(reply_data) + 3) & ~3
    reply_code_pad = b'\x00' * (reply_code_va -
                                 (reply_data_va + len(reply_data)))
    reply_code = build_reply_code(reply_code_va, reply_data_va,
                                  reply_data_va + 4, 0x4A64B3)
    draw_map_va = (reply_code_va + len(reply_code) + 3) & ~3
    draw_pad = b'\x00' * (draw_map_va -
                           (reply_code_va + len(reply_code)))
    draw_map = build_draw_map(draw_map_va, reply_data_va,
                              reply_data_va + 4, code_va)
    full = (bytes(body) + hva + table + mbytes + rbytes + reply_pad +
            reply_data + reply_code_pad + reply_code + draw_pad + draw_map)
    print('code', hex(code_va), 'helper', len(hva), 'table', hex(table_va),
          'metrics', hex(metrics_va), 'total', len(full))

    def put_call(dst_off, target_va):
        rel = target_va - (code_va + dst_off + 5)
        return full[:dst_off] + b'\xE8' + struct.pack('<i', rel) + full[dst_off + 5:]

    full = put_call(0x063, code_va + L + d_off)
    full = put_call(0x120, code_va + L + a_off)

    for o, (size, tgt) in reloc.items():
        rel = tgt - (code_va + o + size)
        full = full[:o] + full[o:o + 1] + struct.pack('<i', rel) + full[o + 1 + 4:]

    buf += full
    end = (len(buf) + fa - 1) // fa * fa
    buf += b'\x00' * (end - len(buf))
    new_rsz = (code_file_off - rsrc['ptr'] + len(full))
    new_rsz = (new_rsz + fa - 1) // fa * fa
    struct.pack_into('<I', buf, rsrc['hdr_off'] + 8, new_rsz)
    struct.pack_into('<I', buf, rsrc['hdr_off'] + 16, new_rsz)
    cur = struct.unpack_from('<I', buf, pe['opt'] + 56)[0]
    need = (rsrc['va'] + new_rsz + 0xFFFF) & ~0xFFFF
    if need > cur:
        struct.pack_into('<I', buf, pe['opt'] + 56, need - pe['imagebase'])

    patch_jmp(pe, SRC_LO, draw_map_va)
    patch_jmp(pe, 0x424DCC, metrics_va + sw_off)
    patch_call(pe, 0x58965A, metrics_va + sm_off)
    patch_call(pe, 0x58969C, metrics_va + sm_off)
    patch_jmp(pe, 0x4A64AC, reply_code_va)
    open(OUT, 'wb').write(bytes(buf))
    print('wrote', OUT, 'size', len(buf), 'rsrc size', hex(new_rsz))


if __name__ == '__main__':
    main()
