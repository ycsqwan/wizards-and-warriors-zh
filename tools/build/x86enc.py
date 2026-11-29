# -*- coding: utf-8 -*-
"""x86-32 encoder.  Convention: _modrm(mod, rm, reg).

ModRM byte layout: [mod:2][reg:3][rm:3].
For two-operand instructions the table below states which operand goes
in which field for each opcode we use.
"""
import struct

CC = {
    'o': 0x0, 'no': 0x1, 'b': 0x2, 'c': 0x2, 'nae': 0x2, 'ae': 0x3,
    'nb': 0x3, 'nc': 0x3, 'e': 0x4, 'z': 0x4, 'ne': 0x5, 'nz': 0x5,
    'be': 0x6, 'na': 0x6, 'a': 0x7, 'nbe': 0x7, 's': 0x8, 'ns': 0x9,
    'p': 0xA, 'pe': 0xA, 'np': 0xB, 'po': 0xB, 'l': 0xC, 'nge': 0xC,
    'ge': 0xD, 'nl': 0xD, 'le': 0xE, 'ng': 0xE, 'g': 0xF, 'nle': 0xF,
}
EAX, ECX, EDX, EBX, ESP, EBP, ESI, EDI = range(8)


class Ins:
    __slots__ = ('off', 'data')

    def __init__(self, off, data):
        self.off = off
        self.data = bytearray(data)


class Asm:
    def __init__(self, base):
        self.base = base
        self.insns = []
        self.cur = 0
        self.labels = {}
        self.fixups = []          # (kind, label, Ins)

    # ---------- infrastructure ----------
    def _add(self, data):
        if isinstance(data, bytes):
            data = bytearray(data)
        ins = Ins(self.cur, data)
        self.insns.append(ins)
        self.cur += len(ins.data)
        return ins

    @property
    def size(self):
        return self.cur

    def label(self, name):
        """Must be called BEFORE emitting the target instruction."""
        self.labels[name] = self.cur

    # ---------- ModRM ----------
    def _modrm(self, mod, rm, reg):
        """ModRM byte = (mod<<6) | (reg<<3) | rm."""
        return ((mod & 3) << 6) | ((reg & 7) << 3) | (rm & 7)

    def _modrm_rr(self, rm, reg):
        """register-register ModRM (mod=3)."""
        return self._modrm(3, rm, reg)

    def _mem(self, reg, base, disp, is_abs=False):
        """Memory operand bytes.
        reg  -> /reg field, base -> rm field.
        mod values are the raw 2-bit encodings 0/1/2 (0=00,1=01,2=10).
        """
        if is_abs:
            return bytearray([self._modrm(0, 0x05, reg)]) + \
                   bytearray(struct.pack('<I', disp & 0xFFFFFFFF))
        need_sib = (base == ESP)
        force_disp8 = (base == EBP and disp == 0)
        if need_sib:
            mod = 0 if disp == 0 else (1 if -128 <= disp <= 127 else 2)
            out = bytearray([self._modrm(mod, 0x04, reg), 0x24])
            if mod == 1:
                out += bytes([disp & 0xFF])
            elif mod == 2:
                out += struct.pack('<i', disp)
            return out
        if disp == 0 and not force_disp8:
            return bytearray([self._modrm(0, base, reg)])
        if -128 <= disp <= 127:
            return bytearray([self._modrm(1, base, reg), disp & 0xFF])
        return bytearray([self._modrm(2, base, reg)]) + \
               bytearray(struct.pack('<i', disp))

    # ---------- register moves ----------
    def mov_r_r(self, dst, src):
        """mov dst, src   (89 /r : reg=src, rm=dst)"""
        self._add(bytes([0x89, self._modrm_rr(dst, src)]))

    def mov_load_r_r(self, dst, src):
        """mov dst, [src]   (8B /r : reg=dst, rm=src)"""
        self._add(bytes([0x8B, self._modrm_rr(src, dst)]))

    def mov_r_imm(self, r, imm32):
        """mov r32, imm32   (B8+rd)"""
        self._add(bytes([0xB8 + r]) + struct.pack('<I', imm32 & 0xFFFFFFFF))

    def mov_al_mem_abs(self, disp):
        self._add(b'\x8A' + self._mem(EAX, 0, disp, True))

    def mov_mem_abs_al(self, disp):
        self._add(b'\x88' + self._mem(EAX, 0, disp, True))

    def mov_r8_mem_bp(self, r8, base, disp=0):
        self._add(b'\x8A' + self._mem(r8, base, disp))

    # ---------- arithmetic ----------
    def xor_r_r(self, d, s):
        """xor d, s   (31 /r : rm=d, reg=s)"""
        self._add(bytes([0x31, self._modrm_rr(d, s)]))

    def imul_r_r(self, d, s):
        """imul d, s   (0F AF /r : reg=d, rm=s)"""
        self._add(b'\x0F\xAF' + bytes([self._modrm_rr(s, d)]))

    def add_r_r(self, d, s):
        """add d, s   (01 /r : rm=d, reg=s)"""
        self._add(bytes([0x01, self._modrm_rr(d, s)]))

    def sub_r_r(self, d, s):
        """sub d, s   (29 /r : rm=d, reg=s)"""
        self._add(bytes([0x29, self._modrm_rr(d, s)]))

    def test_r_r(self, d, s):
        """test d, s  (85 /r : rm=d, reg=s)"""
        self._add(bytes([0x85, self._modrm_rr(d, s)]))

    def sar_r_imm(self, r, imm):
        self._add(bytes([0xC1, 0xF8 | r, imm & 0xFF]))

    def shl_r_imm(self, r, imm):
        self._add(bytes([0xC1, 0xE0 | r, imm & 0xFF]))

    def add_r_imm(self, r, imm):
        if -128 <= imm <= 127:
            self._add(bytes([0x83, 0xC0 | r, imm & 0xFF]))
        else:
            self._add(bytes([0x81, 0xC0 | r]) + struct.pack('<i', imm))

    def cmp_r_imm(self, r, imm):
        if -128 <= imm <= 127:
            self._add(bytes([0x83, 0xF8 | r, imm & 0xFF]))
        else:
            self._add(bytes([0x81, 0xF8 | r]) + struct.pack('<i', imm))

    def inc_r(self, r): self._add(bytes([0x40 + r]))
    def dec_r(self, r): self._add(bytes([0x48 + r]))

    # ---------- memory ----------
    def mov_r_mem_abs(self, r, disp):
        self._add(b'\x8B' + self._mem(r, 0, disp, True))

    def mov_mem_abs_r(self, disp, r):
        self._add(b'\x89' + self._mem(r, 0, disp, True))

    def mov_r_mem_bp(self, r, base, disp=0):
        self._add(b'\x8B' + self._mem(r, base, disp))

    def mov_mem_bp_r(self, base, disp, r):
        self._add(b'\x89' + self._mem(r, base, disp))

    def mov_r16_mem_bp(self, r16, base, disp=0):
        self._add(b'\x66\x8B' + self._mem(r16, base, disp))

    def movzx_r32_mem8(self, r, base, disp=0):
        self._add(b'\x0F\xB6' + self._mem(r, base, disp))

    def movzx_r32_r16(self, d, s):
        self._add(b'\x0F\xB7' + bytes([self._modrm_rr(s, d)]))

    def mov_mem_esp_r(self, disp, r):
        self._add(b'\x89' + self._mem(r, ESP, disp))

    def mov_r_mem_esp(self, r, disp):
        self._add(b'\x8B' + self._mem(r, ESP, disp))

    def mov_r16_mem_esp(self, r16, disp):
        self._add(b'\x66\x8B' + self._mem(r16, ESP, disp))

    def mov_r_mem_indexed(self, r, idxreg, tbl):
        """mov r32, [idxreg*4 + disp32]   (8B 04 85 xx xx xx xx)"""
        self._add(bytes([0x8B, 0x04, 0x85]) +
                  struct.pack('<I', tbl & 0xFFFFFFFF))

    def cmp_r_mem_indexed(self, r, idxreg, tbl):
        """cmp r32, [idxreg*4 + disp32]"""
        self._add(bytes([0x39, 0x04, 0x85]) +
                  struct.pack('<I', tbl & 0xFFFFFFFF))

    # ---- special helpers for the GBK glyph table ----
    def cmp_ax_mem_edx(self):
        """cmp ax, word ptr [edx]   (66 3B 02)"""
        self._add(bytes([0x66, 0x3B, 0x02]))

    def cmp_word_edx_ffff(self):
        """cmp word ptr [edx], 0xFFFF   (66 81 3A FF FF)"""
        self._add(bytes([0x66, 0x81, 0x3A, 0xFF, 0xFF]))

    def inc_mem_abs(self, addr):
        """inc dword ptr [disp32]"""
        ins = Ins(self.cur, bytearray([0xFF, 0x05]) +
                  bytearray(struct.pack('<I', addr & 0xFFFFFFFF)))
        self.insns.append(ins)
        self.cur += len(ins.data)

    def lea_ebx2_ecx(self):
        """lea ecx, [ebx+ebx]"""
        self._add(b'\x8D\x0C\x1B')

    # ---------- stack ----------
    def push_r(self, r): self._add(bytes([0x50 + r]))
    def pop_r(self, r): self._add(bytes([0x58 + r]))
    def ret(self): self._add(b'\xC3')

    def sub_esp_imm(self, v):
        if -128 <= v <= 127:
            self._add(bytes([0x83, 0xEC, v & 0xFF]))
        else:
            self._add(bytes([0x81, 0xEC]) + struct.pack('<i', v))

    def add_esp_imm(self, v):
        if -128 <= v <= 127:
            self._add(bytes([0x83, 0xC4, v & 0xFF]))
        else:
            self._add(bytes([0x81, 0xC4]) + struct.pack('<i', v))

    # ---------- branches ----------
    def jmp_rel(self, target):
        rel = target - (self.base + self.cur + 5)
        self._add(b'\xE9' + struct.pack('<i', rel))

    def call_rel(self, target):
        rel = target - (self.base + self.cur + 5)
        self._add(b'\xE8' + struct.pack('<i', rel))

    def jcc_l(self, cc, label):
        ins = self._add(b'\x0F' + bytes([0x80 | CC[cc]]) + b'\x00\x00\x00\x00')
        self.fixups.append(('jcc', label, ins))

    def jmp_l(self, label):
        ins = self._add(b'\xE9\x00\x00\x00\x00')
        self.fixups.append(('jmp', label, ins))

    def resolve(self):
        """labels and ins.off are both section-relative; targets are absolute."""
        for kind, label, ins in self.fixups:
            tgt_abs = self.base + self.labels[label]
            at_abs = self.base + ins.off
            if kind == 'jcc':
                struct.pack_into('<i', ins.data, 2, tgt_abs - (at_abs + 6))
            else:
                struct.pack_into('<i', ins.data, 1, tgt_abs - (at_abs + 5))
        buf = bytearray()
        for ins in self.insns:
            buf += ins.data
        return bytes(buf)
