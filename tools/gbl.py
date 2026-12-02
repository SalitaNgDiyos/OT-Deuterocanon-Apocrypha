import sqlite3,collections,re,unicodedata,pickle,os
P='/tmp/claude-0/-home-claude/b274c1c8-f8be-5cab-8608-3341ba5b0fb9/scratchpad/apoc/final9_2026-11-20_0846/GBL-EPV_2026-11-20_0846.dct.twm'
def acl(w):
    w=unicodedata.normalize('NFD',w); w=''.join(c for c in w if not unicodedata.combining(c))
    return re.sub(r'[^\w ]','',w.lower()).replace('ς','σ').strip()
def load():
    cache='gbl.pkl'
    if os.path.exists(cache): return pickle.load(open(cache,'rb'))
    c=sqlite3.connect(P); c.text_factory=bytes
    t={i:(p,s.decode('utf-8','replace')) for i,p,s in c.execute('select id,pid,subject from topics')}
    num2lem={}; 
    for i,(p,s) in t.items():
        if re.fullmatch(r'G\d+',s) and p in t and t[p][0]==0:
            num2lem[s]=t[p][1]
    lem2num=collections.defaultdict(set)
    for n,l in num2lem.items(): lem2num[acl(l)].add(n)
    r=(num2lem,dict(lem2num)); pickle.dump(r,open(cache,'wb')); return r
