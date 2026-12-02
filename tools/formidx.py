import re,collections,pickle,os,unicodedata
M='/home/claude/lxx-strongs-and-rma-codes/modules/'
FILES=['LXX_Rahlfs_2026-11-21_2015.ot','LXX_Brenton_2026-11-21_2015.ot','SweteLXX_2026-11-21_2015.ot']
TOK=re.compile(r'<wt>([^<]*)((?:<WG[^>]*>)+)((?:<WT[^>]*>)+)')
def nfc(s): return unicodedata.normalize('NFC',s)
def build():
    if os.path.exists('formidx.pkl'): return pickle.load(open('formidx.pkl','rb'))
    exact=collections.defaultdict(collections.Counter); lem=collections.defaultdict(collections.Counter)
    for f in FILES:
        for line in open(M+f,encoding='utf-8-sig'):
            for w,wg,wt in TOK.findall(line):
                nums=' '.join('G'+x for x in re.findall(r'<WG(\d+)',wg))
                codes=re.findall(r'<WT([^ >]*)',wt); lems=re.findall(r'l="([^"]*)"',wt)
                key=(nums,nfc(' '.join(lems)),'+'.join(codes) if len(codes)>1 else (codes[0] if codes else ''))
                w=nfc(w.strip())
                exact[w][key]+=1
                for l in lems: lem[nfc(l)][nums]+=1
    r=(dict(exact),dict(lem)); pickle.dump(r,open('formidx.pkl','wb')); return r

def fkey(w):
    w=unicodedata.normalize('NFD',w).replace('̀','́')
    w=unicodedata.normalize('NFC',w).lower()
    return re.sub(r'[^\ẁ-ͯ]','',w)
def norm_index():
    if os.path.exists('normidx.pkl'): return pickle.load(open('normidx.pkl','rb'))
    e,_=build(); n=collections.defaultdict(collections.Counter)
    for w,c in e.items(): n[fkey(w)].update(c)
    n=dict(n); pickle.dump(n,open('normidx.pkl','wb')); return n
