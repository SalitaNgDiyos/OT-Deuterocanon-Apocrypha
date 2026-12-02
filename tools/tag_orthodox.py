#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Edmund P. Valdez
"""Finishes the tagging of the Orthodox (Apostoliki Diakonia) deuterocanon and
writes it as USFM in The Bible Maker's Orthodox verse layout.

usage: tag_orthodox.py OUT_DIR CHANGES_CSV REVIEW_CSV
"""
import collections, csv, glob, os, pickle, re, sys, unicodedata, difflib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common_ad import load_ad, load_usfm_tokens, CODE, norm as plain
from formidx import norm_index, fkey
from gbl import load as load_gbl, acl
import align_deutero as AD_

NFC = lambda s: unicodedata.normalize('NFC', s or '')
RAHLFS = sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), '918cd0e9*')))[0]
ED = pickle.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ad_edition.pkl'), 'rb'))
N2L, L2N = load_gbl()
FORMS = norm_index()
changes, review = [], []


def head_ok(num, lemma):
    """the dictionary headword of the (first) number fits the (first) lemma"""
    h = N2L.get((num or '').split(',')[0])
    if not h or not lemma:
        return False
    a, b = acl(h.split('/')[0]), acl(lemma.split()[0])
    return a == b or (len(a) > 3 and len(b) > 3 and a[:4] == b[:4])


class Tok:
    __slots__ = ('ch', 'v', 'pre', 'word', 'post', 'num', 'lemma', 'pack', 'rob', 'status', 'ref')

    def __init__(self, ch, v, pre, word, post, num, lemma, pack, rob, status):
        self.ch, self.v, self.pre, self.word, self.post = ch, v, pre, word, post
        self.num, self.lemma, self.pack, self.rob, self.status = num, lemma, pack, rob, status
        self.ref = ''

    def where(self, book):
        return '%s %d:%s' % (CODE[book], self.ch, self.v)


def log(book, t, what, before, after):
    changes.append((t.where(book), t.word, what, before, after))


def split_token(raw, word):
    if word and word in raw:
        i = raw.index(word)
        return raw[:i], raw[i + len(word):]
    return '', raw if not word else ''


def load_books():
    books = collections.OrderedDict()
    for r in load_ad():
        b = r['tbm']
        word = NFC(r['Word'])
        pre, post = split_token(NFC(r['Token']), word)
        num = ','.join(x if x.startswith('G') else 'G' + x for x in r['EPV number'].replace(',', ' ').split())
        books.setdefault(b, []).append(Tok(int(r['Chapter']), r['Verse'], pre, word, post, num,
                                           NFC(r['Lemma']), r['Packard (CATSS)'], r['Robinson'], r['Status']))
    return books


# ------------------------------------------------------------------ text fixes
PLAIN = collections.defaultdict(collections.Counter)


def tags_of(form, prefer=None):
    """(number, lemma, Packard) most used for a form in the LXX modules and the
    tagged deuterocanon"""
    c = FORMS.get(fkey(form))
    if not c:
        c = DEUT.get(fkey(form))
    if not c:
        if not PLAIN:
            for k, v in list(FORMS.items()) + list(DEUT.items()):
                PLAIN[plain(k)].update(v)
        c = PLAIN.get(plain(form))
    if not c and form:
        alt = form[:-1] if form.endswith('ν') else form + 'ν'   # movable nu
        c = FORMS.get(fkey(alt)) or DEUT.get(fkey(alt)) or PLAIN.get(plain(alt))
    if not c:
        return None
    if prefer:
        for k, _ in c.most_common():
            if k[0] == prefer:
                return k
    return c.most_common(1)[0][0]


def new_tok(t, word, num, lemma, pack, rob, pre='', post=''):
    n = Tok(t.ch, t.v, pre, word, post, num, lemma, pack, rob, 'fixed')
    return n


def fix_text(book, toks):
    out = []
    i = 0
    while i < len(toks):
        t = toks[i]
        w = t.word
        # the editorial note at the end of 4 Maccabees 1:35 ("this book was not
        # counted among the canonical books ...") is not Scripture
        if book == 74 and t.ch == 1 and t.v == '35' and w == 'Τὸ' and i + 2 < len(toks) and toks[i + 1].word == 'βιβλίον':
            j = i
            while j < len(toks) and (toks[j].ch, toks[j].v) == (1, '35'):
                j += 1
            removed = ' '.join((x.word or x.post) for x in toks[i:j])
            changes.append(('4MA 1:35', removed[:60] + '...', 'removed editorial note (not Scripture)', removed, ''))
            # drop the stray markers before the note too
            while out and not out[-1].word and (out[-1].ch, out[-1].v) == (1, '35'):
                out.pop()
            i = j
            continue
        fused = re.fullmatch(r'(καὶ|ἐστὶ)(\S+)', w)
        if fused and w not in ('καίπερ',) and not tags_of(w):
            a, b = fused.groups()
            b = {'κρείττῳ': 'κρείττω'}.get(b, b)
            ta, tb = tags_of(a), tags_of(b)
            if ta and tb:
                x = new_tok(t, a, ta[0].replace(' ', ','), ta[1], ta[2], rob_of(ta[2], ta[0], a), t.pre, '')
                y = new_tok(t, b, tb[0].replace(' ', ','), tb[1], tb[2], rob_of(tb[2], tb[0], b), '', t.post)
                changes.append((t.where(book), w, 'split fused words', w, a + ' ' + b))
                out += [x, y]
                i += 1
                continue
        if w == 'εἰδέ' and i + 1 < len(toks) and toks[i + 1].word == 'χθειαν':
            k = tags_of('εἰδέχθειαν')
            out.append(new_tok(t, 'εἰδέχθειαν', k[0], k[1], k[2], 'N-ASF', t.pre, toks[i + 1].post))
            changes.append((t.where(book), 'εἰδέ χθειαν', 'joined split word', 'εἰδέ χθειαν', 'εἰδέχθειαν'))
            i += 2
            continue
        fix = FIXES.get(w)
        if fix and (fix[0] is None or fix[0](t, book)):
            word, num, lemma, pack, rob, why = fix[1:]
            changes.append((t.where(book), w, why, '%s %s %s %s %s' % (w, t.num, t.lemma, t.pack, t.rob),
                            '%s %s %s %s %s' % (word, num, lemma, pack, rob)))
            t.word, t.num, t.lemma, t.pack, t.rob, t.status = word, num, lemma, pack, rob, 'fixed'
        out.append(t)
        i += 1
    return out


FIXES = {
    # word: (condition, new word, number, lemma, Packard, Robinson, why)
    'συμπεφηκός': (None, 'συμπεφυκός', 'G4855', 'συμφύω', 'V1-XAPNSM', 'V-RAP-NSN', 'misprint corrected (Rahlfs)'),
    'συγκύφων': (None, 'συγκύπτων', 'G4794', 'συγκύπτω', 'V1-PAPNSM', 'V-PAP-NSM', 'misprint corrected'),
    'Σουφείρ': (None, 'Σουφείρ', 'G9162', 'Σουφιρ', 'N-GS', 'N-PRI', 'tagged (unknown form)'),
    'Σειρὰχ': (None, 'Σειρὰχ', 'G15116', 'Σειράχ', 'N-GSM', 'N-PRI', 'tagged (unknown form)'),
    'παρέκαστα': (None, 'παρέκαστα', 'G3844,G1538', 'παρά ἕκαστος', 'P+A1-APN', 'ADV', 'tagged (παρ᾿ ἕκαστα written as one word)'),
    'τ': (None, 'τοῦ', 'G3588', 'ὁ', 'RA-GSM', 'T-GSM', 'misprint corrected (Rahlfs: τοῦ)'),
    'ὑπομνημάτιστο': (None, 'ὑπεμνημάτιστο', 'G15705', 'ὑπομνηματίζομαι', 'VBI-YMI3S', 'V-LPI-3S', 'misprint corrected (Rahlfs)'),
    'εὐτάκνει': (None, 'εὐτάκτει', 'G15604', 'εὐτακτέω', 'V2-PAD2S', 'V-PAM-2S', 'misprint corrected (Rahlfs)'),
    'μυροβραχῆ': (None, 'μυροβραχῆ', 'G15652', 'μυροβραχής', 'A3H-ASF', 'A-ASF', 'tagged'),
    'κἀμοῦ': (None, 'κἀμοῦ', 'G2504', 'κἀγώ', 'C+RP-GS', 'P-1GS-K', 'tagged (crasis)'),
    'κἀμὲ': (None, 'κἀμὲ', 'G2504', 'κἀγώ', 'C+RP-AS', 'P-1AS-K', 'Robinson code added (crasis)'),
    'κετεξυσμένη': (None, 'κατεξυσμένη', 'G15634', 'καταξύω', 'V1-XPPNSF', 'V-RPP-NSF', 'misprint corrected (Rahlfs)'),
    'στι': (None, 'ἔστι', 'G2076', 'εἰμί', 'V9-PAI3S', 'V-PAI-3S', 'misprint corrected (Rahlfs)'),
    'δὲν': (None, 'δὲ', 'G1161', 'δέ', 'X', 'CONJ', 'misprint corrected (Rahlfs: δὲ ἐν)'),
    'κἀκεῖνοι': (None, 'κἀκεῖνοι', 'G2548', 'κἀκεῖνος', 'C+RD-NPM', 'D-NPM-K', 'number and lemma corrected (crasis)'),
    'κἀκείνου': (None, 'κἀκείνου', 'G2548', 'κἀκεῖνος', 'C+RD-GSM', 'D-GSM-K', 'number and lemma corrected (crasis)'),
    'κἀκεῖ': (None, 'κἀκεῖ', 'G2546', 'κἀκεῖ', 'C+D', 'ADV-K', 'lemma and code corrected (crasis)'),
    'ἀπόκρυφα': (None, 'ἀπόκρυφα', 'G614', 'ἀπόκρυφος', 'A1B-APN', 'A-APN', 'codes corrected'),
    'ὕπανδρος': (None, 'ὕπανδρος', 'G5220', 'ὕπανδρος', 'A1B-NSF', 'A-NSF', 'codes corrected (adjective)'),
    'καθόσον': (None, 'καθόσον', 'G11743', 'καθόσον', 'D', 'ADV', 'codes corrected (adverb)'),
    'εἴτι': (None, 'εἴτι', 'G11375', 'εἴ τι', 'C', 'CONJ', 'Packard code added'),
    'ἑβραϊστὶ': (None, 'ἑβραϊστὶ', 'G1447', 'ἑβραϊστί', 'D', 'ADV', 'codes corrected (adverb)'),
    'ὠσὶ': (lambda t, b: t.lemma != 'οὖς', 'ὠσὶ', 'G3775', 'οὖς', 'N3T-DPN', 'N-DPN', 'number corrected (ears, not εἰμί)'),
    'ἔπιδε': (None, 'ἔπιδε', 'G1896', 'ἐφοράω', 'VB-AAD2S', 'V-2AAM-2S', 'codes corrected (Rahlfs)'),
    'διαπαντὸς': (None, 'διαπαντὸς', 'G1275', 'διαπαντός', 'D', 'ADV', 'tagged as the adverb διαπαντός'),
    'διαπαντός': (None, 'διαπαντός', 'G1275', 'διαπαντός', 'D', 'ADV', 'tagged as the adverb διαπαντός'),
    'διατί': (None, 'διατί', 'G1302', 'διατί', 'D', 'ADV-I', 'tagged as the adverb διατί'),
    'διατὶ': (None, 'διατὶ', 'G1302', 'διατί', 'D', 'ADV-I', 'tagged as the adverb διατί'),
    'Διατί': (None, 'Διατί', 'G1302', 'διατί', 'D', 'ADV-I', 'tagged as the adverb διατί'),
    'ἱνατί': (None, 'ἱνατί', 'G2444', 'ἱνατί', 'D', 'ADV-I', 'tagged as the adverb ἱνατί'),
    'ἀναμέσον': (None, 'ἀναμέσον', 'G303,G3319', 'ἀνά μέσος', 'P+A1-ASN', 'PREP', 'tagged (ἀνὰ μέσον written as one word)'),
    'ἐξεναντίας': (None, 'ἐξεναντίας', 'G1537,G1727', 'ἐκ ἐναντίος', 'P+A1A-GSF', 'ADV', 'tagged (ἐξ ἐναντίας written as one word)'),
    'διακενῆς': (None, 'διακενῆς', 'G1223,G2756', 'διά κενός', 'P+A1-GSF', 'ADV', 'tagged (διὰ κενῆς written as one word)'),
    'δεκατέσσαρες': (None, 'δεκατέσσαρες', 'G1180', 'δεκατέσσαρες', 'M', 'A-NUI', 'lemma corrected'),
    'δεκατεσσάρων': (None, 'δεκατεσσάρων', 'G1180', 'δεκατέσσαρες', 'M', 'A-GPM', 'lemma corrected'),
    'ἐνακόσιοι': (None, 'ἐνακόσιοι', 'G10953,G5627', 'ἐνακόσιοι ἐννακόσιοι', 'M', 'A-NPM', 'codes added (numeral)'),
    'δεκαδύο': (None, 'δεκαδύο', 'G1177', 'δεκαδύο', 'M', 'A-NUI', 'number corrected (δεκαδύο, G1177)'),
    'ἑτεροκωφῶν': (None, 'ἑτεροκωφῶν', 'G15584', 'ἐθελοκωφέω', 'VAI-PAPNSM', 'V-PAP-NSM', 'tagged as Rahlfs ἐθελοκωφῶν (review)'),
}


# ------------------------------------------------------------ Robinson/Packard
ROB_OF, PACK_OF, CLASS_OF = {}, {}, collections.defaultdict(collections.Counter)


def learn_codes(books):
    pairs = collections.defaultdict(collections.Counter)
    infl = collections.defaultdict(collections.Counter)
    for toks in books.values():
        for t in toks:
            if t.pack and t.rob:
                pairs[t.pack][t.rob] += 1
                pi, ri = pack_infl(t.pack), rob_infl(t.rob)
                if pi is not None and ri is not None:
                    infl[ri][pi] += 1
            if t.pack and t.lemma:
                CLASS_OF[t.lemma][t.pack.split('-')[0]] += 1
    for k, c in FORMS.items():
        for (num, lem, pack), n in c.items():
            if lem and pack and '+' not in pack:
                CLASS_OF[lem][pack.split('-')[0]] += n
    for p, c in pairs.items():
        ROB_OF[p] = c.most_common(1)[0][0]
    for r, c in infl.items():
        PACK_OF[r] = c.most_common(1)[0][0]


def pack_infl(p):
    m = re.fullmatch(r'V\w*-([A-Z]{3})(\w*)', p)
    if m:
        return 'V:' + m.group(1) + m.group(2)
    m = re.fullmatch(r'([NARM])\w*-(\w+)', p)
    if m:
        return m.group(1) + ':' + m.group(2)
    return None


def rob_infl(r):
    m = re.fullmatch(r'V-2?([A-Z]{3})(?:-(\w+))?', r)
    if m:
        return 'V:' + m.group(1) + (m.group(2) or '')
    m = re.fullmatch(r'([NA])-(\w+)', r)
    if m:
        return m.group(1) + ':' + m.group(2)
    return None


def rob_of(pack, num='', word=''):
    if pack in ROB_OF:
        return ROB_OF[pack]
    return ''


def fill_codes(book, toks):
    for t in toks:
        if not t.word:
            continue
        if not t.pack:
            k = tags_of(t.word, t.num)
            if k and k[0].replace(' ', ',') == t.num and k[2]:
                t.pack = k[2]
            elif t.rob == 'A-NUI':
                t.pack = 'M'
            else:
                ri = rob_infl(t.rob)
                cls = CLASS_OF.get(t.lemma)
                if ri and ri in PACK_OF and cls:
                    c = cls.most_common(1)[0][0]
                    infl = PACK_OF[ri].split(':', 1)[1]
                    t.pack = c + '-' + infl
                elif t.rob in ('PREP',):
                    t.pack = 'P'
                elif t.rob in ('CONJ',):
                    t.pack = 'C'
                elif t.rob.startswith('ADV'):
                    t.pack = 'D'
                elif t.rob == 'INJ':
                    t.pack = 'I'
                elif re.fullmatch(r'N-\w+', t.rob):
                    t.pack = 'N-' + t.rob[2:]
            if t.pack:
                log(book, t, 'Packard code added', '', t.pack)
            else:
                review.append((t.where(book), t.word, t.lemma, t.num, 'no Packard code could be derived'))
        if not t.pack and t.rob == 'A-NUI' or (not t.pack and t.lemma.startswith('ἐνακόσιοι')):
            t.pack = 'M'
            log(book, t, 'Packard code added', '', t.pack)
        if not t.rob and t.pack:
            t.rob = rob_of(t.pack)
            if not t.rob and t.pack.startswith('M'):
                t.rob = 'A-NUI'
            if not t.rob:
                m = re.fullmatch(r'A\w*-(\w+)', t.pack)
                if m:
                    t.rob = 'A-' + m.group(1)
            if t.rob:
                log(book, t, 'Robinson code added', '', t.rob)
            else:
                review.append((t.where(book), t.word, t.lemma, t.num, 'no Robinson code could be derived'))


# ------------------------------------------------------------ number checks
DEUT = collections.defaultdict(collections.Counter)


def load_deut_index():
    for f in glob.glob(os.path.join(RAHLFS, '*.usfm')):
        for t in load_usfm_tokens(f):
            if t.get('strong'):
                DEUT[fkey(t['word'])][(t['strong'], NFC(t.get('lemma')), t.get('morph', ''))] += 1


def sync_with_rahlfs(book, toks):
    """a word that is the same in Rahlfs gets Rahlfs's current number and
    lemma (the LXX modules were corrected after the Orthodox tagging), unless
    that number does not fit its own dictionary entry"""
    f = glob.glob(os.path.join(RAHLFS, '*-%s_*.usfm' % CODE[book]))
    if not f:
        return collections.Counter()
    rt = load_usfm_tokens(f[0])
    idx = [i for i, t in enumerate(toks) if t.word]
    sm = difflib.SequenceMatcher(None, [plain(toks[i].word) for i in idx], [plain(t['word']) for t in rt], autojunk=False)
    remap = collections.defaultdict(collections.Counter)
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            t, r = toks[idx[a + k]], rt[b + k]
            t.ref = 'R'
            rnum, rlem, rpack = r.get('strong', ''), NFC(r.get('lemma')), r.get('morph', '')
            crasis = '+' in (t.pack or '') or 'K' in (t.rob or '').split('-')[-1:]
            same = fkey(t.word) == fkey(r['word']) or not re.search(r'[\u0300-\u036f]', unicodedata.normalize('NFD', r['word']))
            if not rnum or crasis or t.status == 'fixed':
                continue
            if not same and head_ok(t.num, t.lemma):
                continue                     # another reading (αὕτη / αὐτή): keep the Orthodox tags
            if rnum != t.num:
                remap[(t.lemma, t.num)][(rlem, rnum)] += 1
                if head_ok(rnum, rlem) or not head_ok(t.num, t.lemma):
                    log(book, t, 'number/lemma as in Rahlfs', '%s %s' % (t.num, t.lemma), '%s %s' % (rnum, rlem))
                    t.num, t.lemma = rnum, rlem
                    if rpack and rpack != t.pack:
                        log(book, t, 'Packard as in Rahlfs', t.pack, rpack)
                        t.pack, t.rob = rpack, ROB_OF.get(rpack, t.rob)
            elif rpack and t.pack != rpack and not t.pack.startswith(rpack.split('-')[0][:1]):
                pass
    return remap


def apply_lemma_remaps(book, toks, remaps):
    for t in toks:
        if not t.word or t.ref or t.status == 'fixed':
            continue
        m = remaps.get((t.lemma, t.num))
        if m:
            (lem, num), _ = m.most_common(1)[0]
            if head_ok(num, lem) or not head_ok(t.num, t.lemma):
                log(book, t, 'number/lemma as in Rahlfs (same word elsewhere)', '%s %s' % (t.num, t.lemma), '%s %s' % (num, lem))
                t.num, t.lemma = num, lem


def form_consensus(book, toks):
    for t in toks:
        if not t.word or t.ref or t.status == 'fixed':
            continue
        c = FORMS.get(fkey(t.word))
        if not c:
            continue
        nums = collections.Counter()
        for k, v in c.items():
            nums[k[0].replace(' ', ',')] += v
        tot = sum(nums.values())
        top, n = nums.most_common(1)[0]
        if top != t.num and t.num not in nums and n / tot >= 0.8 and tot >= 2:
            lem = [k for k in c if k[0].replace(' ', ',') == top][0][1]
            if head_ok(top, lem) or not head_ok(t.num, t.lemma):
                log(book, t, 'number as in the LXX modules (same word)', '%s %s' % (t.num, t.lemma), '%s %s' % (top, lem))
                t.num, t.lemma = top, NFC(lem)


# (lemma, number) -> (new lemma, new number, why); the words show which is right
LEMFIX = {
    ('ἐπάγω', 'G1996'): ('ἐπισυνάγω', 'G1996', 'lemma corrected (the words are of ἐπισυνάγω)'),
    ('ἀναβαίνω', 'G576'): ('ἀποβαίνω', 'G576', 'lemma corrected (the words are of ἀποβαίνω)'),
    ('ἐκβαίνω', 'G1684'): ('ἐμβαίνω', 'G1684', 'lemma corrected (the words are of ἐμβαίνω)'),
    ('ἐπολεμέω', 'G4170'): ('ἐκπολεμέω', 'G15733', 'lemma and number corrected (ἐκπολεμέω)'),
    ('χόλος', 'G5560'): ('χόλος', 'G15719', 'number corrected (χόλος, not χωλός)'),
    ('κώμη', 'G2864'): ('κώμη', 'G2968', 'number corrected (κώμη, not κόμη)'),
    ('ἕλος', 'G2247'): ('ἕλος', 'G13148', 'number corrected (ἕλος, not ἧλος)'),
    ('ἁλίσκω', 'G257'): ('ἁλίσκω', 'G6538', 'number corrected (ἁλίσκω, not ἅλων)'),
    ('ιε', 'G1178'): ('δεκαπέντε', 'G1178', 'lemma corrected'),
    ('οὐ', 'G3364'): None,   # handled below: οὐχί
}
NOENTRY = {('γέρας', 'G1094'), ('ἠχώ', 'G2192'), ('ἐρεθισμός', 'G6011'), ('σωρός', 'G4673')}


def final_fixes(book, toks):
    for t in toks:
        if not t.word:
            continue
        k = (t.lemma, t.num)
        if k in LEMFIX and LEMFIX[k]:
            lem, num, why = LEMFIX[k]
            log(book, t, why, '%s %s' % (t.num, t.lemma), '%s %s' % (num, lem))
            t.lemma, t.num = lem, num
        elif k == ('οὐ', 'G3364') and fkey(t.word).startswith('οὐχ'):
            log(book, t, 'number as in the LXX modules (οὐχί, G3780)', t.num, 'G3780')
            t.num = 'G3780'
        elif k in NOENTRY:
            review.append((t.where(book), t.word, t.lemma, t.num,
                           'the number belongs to another word and GBL-EPV has no entry for %s yet' % t.lemma))


# ------------------------------------------------------------ verse fixes
def resplit(book, toks):
    """the edition's verses that the master table joined: 1 Maccabees 3:6 + 3:9,
    3:51 + 3:52 (misprinted numbers), the Letter of Jeremiah 1:1 + 1:1a"""
    plan = {(71, 3, '6'): ('6', '9'), (71, 3, '52'): ('51', '52'), (79, 1, '1'): ('1', '1a')}
    for (b, c, v), (first, second) in plan.items():
        if b != book:
            continue
        ed = dict(ED[(b, c)])
        # the edition's labels after the layout's misprint correction
        edlab = {'9': '6a', '51': '52', '52': '52a'}
        n_first = len(AD_.re.findall(r"[^\s·.,;:!?()\[\]᾿’']+", ed[edlab.get(first, first)]))
        sel = [t for t in toks if t.ch == c and t.v == v and t.word]
        if b == 79:
            n_first = len(AD_.re.findall(r"[^\s·.,;:!?()\[\]᾿’']+", ed['1']))
        for k, t in enumerate(sel):
            t.v = first if k < n_first else second
        changes.append(('%s %d:%s' % (CODE[b], c, v), '', 'verse split as printed', '%s %d:%s' % (CODE[b], c, v),
                        '%d:%s (%d words) + %d:%s (%d words)' % (c, first, n_first, c, second, len(sel) - n_first)))
        # attach punctuation rows to the verse of the word before them
        last = None
        for t in toks:
            if t.ch == c and t.v == v and not t.word and last:
                t.v = last.v
            if t.word:
                last = t


def sirach_prologue():
    """tags the prologue from the Rahlfs prologue, word by word"""
    text = dict(ED[(77, 0)])['1']
    words = re.findall(r"\S+", text)
    rt = [t for t in load_usfm_tokens(glob.glob(os.path.join(RAHLFS, '*-SIR_*.usfm'))[0]) if t['c'] == 0]
    out = []
    keys = []
    for raw in words:
        m = re.match(r"^([\[(«]*)(.*?)([\]),.·;:!?»᾿’']*)$", raw)
        pre, w, post = m.groups()
        if w.endswith(('᾿', '’')):
            post = w[-1] + post
            w = w[:-1]
        out.append(Tok(0, '1', pre, NFC(w), post, '', '', '', '', 'prologue'))
        keys.append(fkey(w))
    sm = difflib.SequenceMatcher(None, [plain(w.word) for w in out], [plain(t['word']) for t in rt], autojunk=False)
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            t, r = out[a + k], rt[b + k]
            t.num, t.lemma, t.pack = r.get('strong', ''), NFC(r.get('lemma')), r.get('morph', '')
            t.ref = 'R'
    for t in out:
        if not t.num:
            k = tags_of(t.word)
            if k:
                t.num, t.lemma, t.pack = k[0].replace(' ', ','), NFC(k[1]), k[2]
        t.rob = ROB_OF.get(t.pack, '')
        if not t.num:
            review.append(('SIR 0:1', t.word, '', '', 'prologue word not tagged'))
    changes.append(('SIR 0:1', '', 'prologue tagged from the Rahlfs prologue', '', '%d words, %d tagged' % (
        len(out), sum(1 for t in out if t.num))))
    return out


# ------------------------------------------------------------ output
NAMES = {69: 'Tobit', 70: 'Judith', 76: 'Wisdom of Solomon', 77: 'Sirach', 78: 'Baruch',
         71: '1 Maccabees', 72: '2 Maccabees', 67: '1 Esdras', 73: '3 Maccabees', 74: '4 Maccabees',
         80: 'Prayer of Azariah and Song of the Three', 81: 'Susanna', 82: 'Bel and the Dragon',
         79: 'Letter of Jeremiah'}
ORDER = [69, 70, 76, 77, 78, 79, 71, 72, 67, 73, 74, 80, 81, 82]


def usfm_word(t):
    if not t.word:
        return t.pre + t.post
    attrs = []
    if t.num:
        attrs.append('strong="%s"' % t.num)
    if t.lemma:
        attrs.append('lemma="%s"' % t.lemma.replace('"', ''))
    if t.pack:
        attrs.append('morph="%s"' % t.pack)
    if t.rob:
        attrs.append('x-morph="Robinson:%s"' % t.rob)
    return '%s\\w %s|%s\\w*%s' % (t.pre, t.word, ' '.join(attrs), t.post)


def write(out_dir, stamp, books):
    O = AD_.load_profile('orthodox')
    report = []
    for n, b in enumerate(ORDER, 1):
        toks = books[b]
        layout = [(k[1], k[2]) for k in O if k[0] == b]
        by = collections.OrderedDict()
        for t in toks:
            by.setdefault((t.ch, t.v), []).append(t)
        missing = [k for k in by if k not in set(layout)]
        assert not missing, (b, missing[:5])
        code = CODE[b]
        lines = ['\\id %s %s, Apostoliki Diakonia Greek Old Testament (Orthodox) with Strong\'s/EPV numbers, '
                 'Packard (CATSS) and Robinson morphology' % (code, NAMES[b]),
                 '\\ide UTF-8', '\\h ' + NAMES[b], '\\toc1 ' + NAMES[b], '\\mt1 ' + NAMES[b]]
        chap, empty, words = None, [], 0
        for c, l in layout:
            if c != chap:
                chap = c
                lines.append('\\c %d' % c)
                if b == 77 and c == 0:
                    lines.append('\\s1 ΠΡΟΛΟΓΟΣ')
            ts = by.get((c, l), [])
            words += sum(1 for t in ts if t.word)
            body = ' '.join(usfm_word(t) for t in ts)
            body = re.sub(r' (?=[,.·;:!?\]])', '', body)
            if not ts:
                empty.append('%d:%s' % (c, l))
            lines.append(('\\v %s %s' % (l, body)).rstrip())
        name = '%02d-%s_Orthodox_%s.usfm' % (n, code, stamp)
        open(os.path.join(out_dir, name), 'w', encoding='utf-8-sig', newline='\n').write('\n'.join(lines) + '\n')
        report.append((code, len(layout), words, empty))
    return report


def main():
    out_dir, changes_csv, review_csv, stamp = sys.argv[1:5]
    os.makedirs(out_dir, exist_ok=True)
    load_deut_index()
    books = load_books()
    learn_codes(books)
    for b in list(books):
        books[b] = fix_text(b, books[b])
    remaps = {}
    for b in books:
        for k, c in sync_with_rahlfs(b, books[b]).items():
            remaps.setdefault(k, collections.Counter()).update(c)
    remaps = {k: c for k, c in remaps.items() if c.most_common(1)[0][1] / sum(c.values()) >= 0.8}
    for b in books:
        apply_lemma_remaps(b, books[b], remaps)
        form_consensus(b, books[b])
        fill_codes(b, books[b])
        final_fixes(b, books[b])
        resplit(b, books[b])
        for t in books[b]:
            t.lemma = NFC(t.lemma)
            if t.word and not t.num:
                review.append((t.where(b), t.word, t.lemma, '', 'no EPV number'))
    books[77] = sirach_prologue() + books[77]
    rep = write(out_dir, stamp, books)
    with open(changes_csv, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Verse', 'Word', 'Change', 'Before', 'After'])
        w.writerows(changes)
    with open(review_csv, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Verse', 'Word', 'Lemma', 'EPV number', 'Why'])
        w.writerows(review)
    kinds = collections.Counter(c[2] for c in changes)
    print('changes:', sum(kinds.values()))
    for k, n in kinds.most_common():
        print('  %5d  %s' % (n, k))
    print('review:', len(review))
    for code, nv, nw, empty in rep:
        print(code, nv, 'verses', nw, 'words', 'empty:', empty)
    pickle.dump(rep, open(os.path.join(out_dir, '..', 'orth_report.pkl'), 'wb'))


if __name__ == '__main__':
    main()
