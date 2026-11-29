# -*- coding: utf-8 -*-
"""Refresh size/sha256 entries of a release manifest."""
import hashlib, json, os, sys

def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 16), b''):
            h.update(chunk)
    return h.hexdigest()

def main(d):
    mp = os.path.join(d, 'manifest.json')
    man = json.load(open(mp, encoding='utf-8')) if os.path.exists(mp) else {}
    files = []
    for name in sorted(os.listdir(d)):
        p = os.path.join(d, name)
        if name == 'manifest.json' or not os.path.isfile(p):
            continue
        files.append({'file': name, 'size': os.path.getsize(p), 'sha256': sha(p)})
    man['files'] = files
    json.dump(man, open(mp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('manifest: %d files' % len(files))
    for f in files:
        print('  %-24s %8d %s' % (f['file'], f['size'], f['sha256'][:16]))

if __name__ == '__main__':
    main(sys.argv[1])
