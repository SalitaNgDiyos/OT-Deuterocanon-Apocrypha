#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Edmund P. Valdez
"""Applies the number and lemma corrections found while tagging the Orthodox
deuterocanon to the Rahlfs, Swete and Brenton Greek USFM files.

usage: fix_sets.py SRC_DIR OUT_DIR STAMP CHANGES_CSV EDITION
"""
import csv, glob, os, re, sys, unicodedata

PAIRS = {
    ('ἐπάγω', 'G1996'): ('ἐπισυνάγω', 'G1996'),
    ('ἀναβαίνω', 'G576'): ('ἀποβαίνω', 'G576'),
    ('ἐκβαίνω', 'G1684'): ('ἐμβαίνω', 'G1684'),
    ('ἐπολεμέω', 'G4170'): ('ἐκπολεμέω', 'G15733'),
    ('χόλος', 'G5560'): ('χόλος', 'G15719'),
    ('κώμη', 'G2864'): ('κώμη', 'G2968'),
    ('ἕλος', 'G2247'): ('ἕλος', 'G13148'),
    ('ἁλίσκω', 'G257'): ('ἁλίσκω', 'G6538'),
    ('Ιουδιν', 'G5963'): ('Ἰουδίθ', 'G14314'),
    ('Νινευη', 'G3535'): ('Νινευη', 'G7544'),
    ('καΐἐκεῖνος', 'G12331'): ('κἀκεῖνος', 'G2548'),
    ('καΐἐκεῖ', 'G2546'): ('κἀκεῖ', 'G2546'),
    ('Αζαρια', 'G9875'): ('Αζαριας', 'G9053'),
    ('θεε', 'G13032'): ('θεός', 'G2316'),
    ('εἴπερ', 'G1512'): ('εἴπερ', 'G13859'),
}


def plain(w):
    w = unicodedata.normalize('NFD', w)
    return ''.join(c for c in w if not unicodedata.combining(c)).lower()


def main():
    src, out, stamp, changes_csv, edition = sys.argv[1:6]
    os.makedirs(out, exist_ok=True)
    rows = []
    for f in sorted(glob.glob(os.path.join(src, '*.usfm'))):
        text = open(f, encoding='utf-8-sig').read()
        book = re.search(r'\\id (\S+)', text).group(1)
        chap, verse = '0', '0'
        lines = []
        for line in text.split('\n'):
            m = re.match(r'\\c (\S+)', line)
            if m:
                chap = m.group(1)
            m = re.match(r'\\v (\S+)', line)
            if m:
                verse = m.group(1)

            def sub(mo):
                word, attrs = mo.group(1), mo.group(2)
                lem = re.search(r'lemma="([^"]*)"', attrs)
                num = re.search(r'strong="([^"]*)"', attrs)
                if not lem or not num:
                    return mo.group(0)
                lemma = unicodedata.normalize('NFC', lem.group(1))
                key = (lemma, num.group(1))
                new = PAIRS.get(key)
                if key == ('οὐ', 'G3364') and plain(word).startswith('ουχ'):
                    new = ('οὐ', 'G3780')
                if key == ('Ως', 'G5745') and plain(word) == 'ωσ':
                    new = ('ὡς', 'G5613')
                if not new:
                    return mo.group(0)
                a = attrs.replace('lemma="%s"' % lem.group(1), 'lemma="%s"' % new[0]).replace(
                    'strong="%s"' % num.group(1), 'strong="%s"' % new[1])
                rows.append((edition, '%s %s:%s' % (book, chap, verse), word, '%s %s' % (key[1], key[0]),
                             '%s %s' % (new[1], new[0])))
                return '\\w %s|%s\\w*' % (word, a)
            lines.append(re.sub(r'\\w ([^|\\]*)\|([^\\]*)\\w\*', sub, line))
        name = re.sub(r'_\d{4}-\d\d-\d\d_\d{4}\.usfm$', '_%s.usfm' % stamp, os.path.basename(f))
        open(os.path.join(out, name), 'w', encoding='utf-8-sig', newline='\n').write('\n'.join(lines))
    new = not os.path.exists(changes_csv)
    with open(changes_csv, 'a', encoding='utf-8-sig', newline='') as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(['Edition', 'Verse', 'Word', 'Before', 'After'])
        w.writerows(rows)
    print(edition, len(rows), 'changes')


main()
