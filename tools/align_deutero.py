#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Edmund P. Valdez
"""Re-splits tagged Greek USFM books at the verse boundaries of a versification
layout, by matching the Greek words. Every token keeps its tags.

usage: align_deutero.py EDITION USFM_DIR OUT_DIR [REPORT]
  EDITION  swete | rahlfs
Reference Greek: swete = eliranwong/LXX-Swete-1930 (verse starts + words);
rahlfs = CATSS (words.csv, catss_verses.csv, rahlfs_verses.tsv).
"""
import collections, difflib, glob, os, re, sys, unicodedata

SWETE = '/home/claude/eliranwong/LXX-Swete-1930/'
CATSS = '/home/claude/lxxv11n/'


def stem(w):
    w = unicodedata.normalize('NFD', w)
    w = ''.join(ch for ch in w if not unicodedata.combining(ch))
    w = re.sub(r'[^\w]', '', w.lower()).replace('ς', 'σ')
    return w[:5]


def read_tokens(path):
    """header lines, tokens [(stem, text, chapter, label)], heading lines"""
    head, toks, pro = [], [], []
    started = False
    chap = 0
    for line in open(path, encoding='utf-8-sig').read().split('\n'):
        if not line.strip():
            continue
        if line.startswith(('\\id', '\\ide', '\\h ', '\\toc', '\\mt')):
            head.append(line)
            continue
        mc = re.match(r'\\c (\d+)', line)
        if mc:
            started = True
            chap = int(mc.group(1))
            continue
        if line.startswith('\\s1'):
            pro.append(line)
            continue
        m = re.match(r'\\v (\S+) (.*)$', line)
        body = m.group(2) if m else re.sub(r'^\\p ?', '', line)
        for t in re.findall(r'\\w .*?\\w\*[^\s\\]*|[^\s\\]+', body):
            wm = re.match(r'\\w ([^|]*)\|', t)
            toks.append((stem(wm.group(1)) if wm else None, t, chap if m else 0,
                         m.group(1) if m else ''))
    return head, toks, pro


def swete_ref(code):
    """[(chapter, label, [stems])] in Swete order for the book code(s)"""
    words = {}
    for line in open(SWETE + '02-Swete_word_without_punctuations.csv', encoding='utf-8-sig'):
        a = line.rstrip('\n').split('\t')
        words[int(a[0])] = a[1]
    rows = [l.rstrip('\n').split('\t') for l in open(SWETE + '00-Swete_versification.csv', encoding='utf-8-sig') if l.strip()]
    starts = [(int(r[0]), r[1]) for r in rows]
    out = []
    for i, (s, ref) in enumerate(starts):
        b, cv = ref.split('.', 1)
        if b not in code:
            continue
        e = starts[i + 1][0] if i + 1 < len(starts) else s + 40
        c, v = cv.split(':')
        c = 0 if b == 'Sip' else int(c)
        out.append((c, v, [stem(words[j]) for j in range(s, e) if j in words]))
    return out


def rahlfs_ref(book_id, codes):
    words = {}
    for line in open(CATSS + 'words.csv', encoding='utf-8-sig'):
        a = line.rstrip('\n').split('\t')
        words[int(a[0])] = a[-1]
    start = {}
    for l in open(CATSS + 'catss_verses.csv', encoding='utf-8-sig'):
        if l.strip():
            r = l.rstrip('\n').split('\t')
            start[r[0]] = int(r[1])
    allst = sorted(set(start.values()))
    nxt = {s: (allst[i + 1] if i + 1 < len(allst) else s + 30) for i, s in enumerate(allst)}
    out = []
    for line in open(CATSS + 'rahlfs_verses.tsv', encoding='utf-8'):
        b, c, v, sub, label, ref = line.rstrip('\n').split('\t')[:6]
        if int(b) != book_id:
            continue
        s = start[ref]
        out.append((int(c), label, [stem(words[j]) for j in range(s, nxt[s]) if j in words]))
    return out


def align(toks, ref):
    """verse index of every token"""
    rseq = [(i, w) for i, (c, l, ws) in enumerate(ref) for w in ws]
    ra = [w for _, w in rseq]
    rv = [i for i, _ in rseq]
    ta = [t[0] for t in toks]
    assign = [None] * len(toks)
    ridx = [j for j in range(len(ra))]
    # iterative longest-block matching: monotonic first, then leftovers
    free_t = [i for i in range(len(toks)) if ta[i] is not None]
    free_r = list(ridx)
    used_r = [False] * len(ra)
    for rnd in range(6):
        if not free_t or not free_r:
            break
        sm = difflib.SequenceMatcher(None, [ta[i] for i in free_t], [ra[j] for j in free_r], autojunk=False)
        got = 0
        for a, b, n in sm.get_matching_blocks():
            if n < (6 if rnd else 1):
                continue
            for k in range(n):
                assign[free_t[a + k]] = rv[free_r[b + k]]
                used_r[free_r[b + k]] = True
                got += 1
        if not got:
            break
        free_t = [i for i in free_t if assign[i] is None]
        free_r = [j for j in free_r if not used_r[j]]
    # unmatched tokens take the verse of the previous token (or the next one)
    last = None
    for i in range(len(toks)):
        if assign[i] is None:
            assign[i] = last
        else:
            last = assign[i]
    nxt = None
    for i in range(len(toks) - 1, -1, -1):
        if assign[i] is None:
            assign[i] = nxt
        else:
            nxt = assign[i]
    return assign


def write_book(path, head, pro, ref, toks, assign, tag, kind):
    by = collections.defaultdict(list)
    for t, a in zip(toks, assign):
        by[a].append(t[1])
    lines = list(head)
    chap = None
    empty = []
    for i, (c, l, ws) in enumerate(ref):
        if c != chap:
            chap = c
            lines.append('\\c %d' % c)
            if c == 0 and pro:
                lines.append('\\s1 Prologue')
        body = ' '.join(by.get(i, []))
        if not body:
            empty.append('%d:%s' % (c, l))
        lines.append(('\\v %s %s' % (l, body)).rstrip())
    open(path, 'w', encoding='utf-8-sig', newline='\n').write('\n'.join(lines) + '\n')
    return empty


REPO = '/home/claude/the-bible-maker/'


def load_profile(name):
    """[(book, chapter, label)] in order -> (kb, kc, kv, part)"""
    s = open(REPO + 'include/lxx_%s_defs.inc' % name, encoding='utf-8').read()
    chapters = [tuple(map(int, m)) for m in re.findall(
        r'\(BookID: (\d+); Chapter: (\d+); VerseCount: (\d+)\)', s)]
    labels = {(int(b), int(c), int(v)): l for b, c, v, l in re.findall(
        r"\(BookID: (\d+); Chapter: (\d+); VerseIndex: (\d+); LabelText: '([^']*)'\)", s)}
    over = {}
    for m in re.findall(r'\(BookID: (\d+); Chapter: (\d+); VerseIndex: (\d+); KjvBook: (-?\d+); '
                        r'KjvChapter: (-?\d+); KjvVerse: (-?\d+); KjvPart: (\d+)\)', s):
        b, c, v, kb, kc, kv, pt = map(int, m)
        over[(b, c, v)] = (kb, kc, kv, pt)
    out = collections.OrderedDict()
    for b, c, n in chapters:
        for i in range(1, n + 1):
            out[(b, c, labels.get((b, c, i), str(i)))] = over.get((b, c, i), (b, c, i, 0))
    return out


BOOKS = {  # file code -> (Swete codes, Rahlfs book id)
    'TOB': (('Tob',), 69), 'JDT': (('Jdt',), 70), 'WIS': (('Wis',), 76),
    'SIR': (('Sip', 'Sir'), 77), 'BAR': (('Bar',), 78), '1MA': (('1Ma',), 71),
    '2MA': (('2Ma',), 72), '1ES': (('1Es',), 67), '3MA': (('3Ma',), 73),
    '4MA': (('4Ma',), 74), 'SUS': (('Sut',), 81), 'BEL': (('Bet',), 82),
    'LJE': (('Epj',), 79),
}


def pivot(toks, bid, B, R, rref):
    """Brenton layout verse (chapter, label) of every token, through the Rahlfs verse
    and its KJV Apocrypha reference; None when that is not found"""
    assign = align(toks, rref)
    by_kjv = {}
    for key, kj in B.items():
        if key[0] == bid:
            cur = by_kjv.get(kj[:3])
            if cur is None or (cur[1] and not kj[3]):
                by_kjv[kj[:3]] = (key, kj[3])
    res = []
    for i in assign:
        tgt = None
        if i is not None:
            c, l, _ = rref[i]
            rk = R.get((bid, c, l))
            if rk is not None:
                m = by_kjv.get(rk[:3])
                if m:
                    tgt = (m[0][1], m[0][2])
        res.append(tgt)
    return res


def main_brenton(src, out):
    os.makedirs(out, exist_ok=True)
    B, R = load_profile('brenton'), load_profile('rahlfs')
    rep = []
    for f in sorted(glob.glob(os.path.join(src, '*.usfm'))):
        code = re.search(r'\d\d-(\w+?)_', os.path.basename(f)).group(1)
        base = os.path.basename(f)
        if code not in BOOKS or code == 'MAN':
            open(os.path.join(out, base), 'wb').write(open(f, 'rb').read())
            rep.append('%s: copied unchanged' % code)
            continue
        bid = BOOKS[code][1]
        head, toks, pro = read_tokens(f)
        layout = [(k[1], k[2]) for k in B if k[0] == bid]
        lset = set(layout)
        rref = rahlfs_ref(bid, None)
        pv = pivot(toks, bid, B, R, rref)
        place, moved, kept, fall = [], 0, 0, 0
        last = None
        nat_labels = collections.defaultdict(set)
        for t in toks:
            nat_labels[t[2]].add(t[3])
        lay_labels = collections.defaultdict(set)
        for c, l in layout:
            lay_labels[c].add(l)
        # Sirach 30, 33 and 36: Brenton's English follows the order of the KJV
        # Apocrypha, the Greek text the order of the Greek; these go by the Greek
        # words, through Rahlfs and its KJV Apocrypha verse. Everywhere else the
        # Greek verse number is the layout's; a number the layout lacks joins the
        # verse before it.
        # a Greek verse number the layout lacks takes the layout's number that the
        # Greek lacks, in order, when the chapter has as many of one as of the other
        remap = {}
        gchap = collections.OrderedDict()
        for t in toks:
            if t[3]:
                gchap.setdefault(t[2], collections.OrderedDict())[t[3]] = 1
        for c, gl in gchap.items():
            if bid == 77 and c in (30, 33, 36):
                continue
            lay = [l for cc, l in layout if cc == c]
            gonly = [l for l in gl if (c, l) not in lset]
            lonly = [l for l in lay if l not in gl]
            if gonly and len(gonly) == len(lonly):
                for g, l in zip(gonly, lonly):
                    seen = collections.Counter(pv[i] for i, t in enumerate(toks) if (t[2], t[3]) == (c, g))
                    top = seen.most_common(1)[0][0] if seen else None
                    if top is None or re.sub(r'\D', '', top[1]) == re.sub(r'\D', '', l):
                        remap[(c, g)] = (c, l)
                        rep.append('   %s %d: Greek %s -> layout %s' % (code, c, g, l))
        for t, p in zip(toks, pv):
            nat = (t[2], t[3])
            if bid == 77 and t[2] in (30, 33, 36):
                if p is None:
                    p = nat if nat in lset else last
                    fall += 1
            elif t[3] and nat in lset:
                p = nat
            elif t[3] and nat in remap:
                p = remap[nat]
            elif t[3] and p is not None:
                pass                         # the Greek words say which verse
            else:
                p = last if t[3] else p
                if t[3]:
                    fall += 1
            if p is not None:
                last = p
            if p != nat:
                moved += 1
            place.append(p)
        by = collections.defaultdict(list)
        for t, p in zip(toks, place):
            by[p].append(t[1])
        lines = list(head)
        chap = None
        empty = []
        for c, l in layout:
            if c != chap:
                chap = c
                lines.append('\\c %d' % c)
                if c == 1:
                    lines.extend(pro)
            body = ' '.join(by.get((c, l), []))
            if not body:
                empty.append('%d:%s' % (c, l))
            lines.append(('\\v %s %s' % (l, body)).rstrip())
        open(os.path.join(out, base), 'w', encoding='utf-8-sig', newline='\n').write('\n'.join(lines) + '\n')
        rep.append('%s: %d tokens, %d moved from their own verse number, %d placed by fallback, %d verses, %d empty %s' % (
            code, len(toks), moved, fall, len(layout), len(empty), empty[:14]))
    print('\n'.join(rep))


def main():
    edition, src, out = sys.argv[1:4]
    if edition == 'brenton':
        return main_brenton(src, out)
    os.makedirs(out, exist_ok=True)
    rep = []
    for f in sorted(glob.glob(os.path.join(src, '*.usfm'))):
        code = re.search(r'\d\d-(\w+?)_', os.path.basename(f)).group(1)
        if code not in BOOKS:
            open(os.path.join(out, os.path.basename(f)), 'wb').write(open(f, 'rb').read())
            rep.append('%s: copied unchanged (not in the %s layout)' % (code, edition))
            continue
        head, toks, pro = read_tokens(f)
        ref = swete_ref(BOOKS[code][0]) if edition == 'swete' else rahlfs_ref(BOOKS[code][1], None)
        assign = align(toks, ref)
        un = sum(1 for t in toks if t[0] is None)
        empty = write_book(os.path.join(out, os.path.basename(f)), head, pro, ref, toks, assign, edition, code)
        nref = sum(len(w) for _, _, w in ref)
        rep.append('%s: %d tokens, %d reference words, %d verses, %d empty %s' % (
            code, len(toks), nref, len(ref), len(empty), empty[:12]))
    print('\n'.join(rep))


main()
