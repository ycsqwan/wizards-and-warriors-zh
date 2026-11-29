# -*- coding: utf-8 -*-
"""Inspect D6ITEM.DAT name fields against the documented char[22] rule."""
import sys, os, struct, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'ref', 'OpenDeep6SDK', 'formats'))
import d6data

def probe(buf):
    """Return (has_nul, nbytes_used, issues)."""
    issues = []
    nul = buf.find(b'\0')
    if nul < 0:
        issues.append('NO-NUL')
        nul = len(buf)
    body = buf[:nul]
    # dangling GBK lead byte inside the name
    i = 0
    while i < len(body):
        b = body[i]
        if 0x81 <= b <= 0xFE:
            if i + 1 >= len(body):
                issues.append('DANGLING-LEAD@%d' % i)
                i += 1
            else:
                try:
                    body[i:i + 2].decode('gbk')
                except Exception:
                    issues.append('BAD-GBK@%d' % i)
                i += 2
        else:
            i += 1
    if any(b > 0x7E for b in body):
        issues.append('NONASCII')
    junk = buf[nul + 1:]
    if any(junk):
        issues.append('JUNK-AFTER-NUL')
    return nul, body, issues

def scan(path, label):
    data = open(path, 'rb').read()
    t = d6data.ItemTable.parse(data)
    print('== %s  %s  %d bytes  sha256=%s' % (label, os.path.basename(path), len(data), hashlib.sha256(data).hexdigest()[:16]))
    print('   records: %d' % len(t.records))
    bad = 0
    for idx in range(1, len(t.records) + 1):
        r = t.records[idx - 1]
        for fname, off in (('name', 0x00), ('unidname', 0x16)):
            buf = r.raw[off:off + 22]
            nul, body, issues = probe(buf)
            if issues and issues != ['JUNK-AFTER-NUL'] and issues != ['NONASCII']:
                bad += 1
                if bad <= 25:
                    try:
                        txt = body.decode('gbk')
                    except Exception:
                        txt = repr(body)
                    print('   #%-4d %-8s null@%-2d %-40s %s' % (idx, fname, nul, txt, ','.join(issues)))
    print('   problem records: %d' % bad)
    return data

if __name__ == '__main__':
    for p, lab in ([(sys.argv[1], 'arg')] if len(sys.argv) > 1 else []):
        scan(p, lab)
