# -*- coding: utf-8 -*-
"""Glossary placeholder resolution: {{English}} -> Chinese.

The translation JSONs may contain {{Term}} instead of a hard-coded name, so a
term is defined once in ref/glossary.tsv and cannot drift between sentences.
Builders call resolve() before measuring length or writing GBK.
"""
import os

DEFAULT = r'D:\wwch\ref\glossary.tsv'
_cache = None


def load(path=None):
    global _cache
    if path is None and _cache is not None:
        return _cache
    p = path or DEFAULT
    rows = []
    if os.path.exists(p):
        for line in open(p, encoding='utf-8'):
            if not line.strip() or line.lstrip().startswith('#'):
                continue
            c = line.rstrip('\n').split('\t')
            if len(c) >= 2 and c[0].strip() and c[1].strip():
                if c[0].strip() == 'en' and c[1].strip() == 'zh':
                    continue          # header row
                rows.append((c[0].strip(), c[1].strip()))
    if path is None:
        _cache = rows
    return rows


def resolve(text):
    if not text or '{{' not in text:
        return text
    for en, zh in load():
        text = text.replace('{{%s}}' % en, zh)
    return text
