import csv,collections,re,glob,unicodedata,difflib
S='/tmp/claude-0/-home-claude/b274c1c8-f8be-5cab-8608-3341ba5b0fb9/scratchpad/fix/out_2026-11-19_1026/Deuterocanon_master_2026-11-19_1026.csv'
E2T={67:69,68:70,69:76,70:77,71:78,72:71,73:72,74:67,76:73,77:74,80:80,81:81,82:82,83:79}
CODE={69:'TOB',70:'JDT',76:'WIS',77:'SIR',78:'BAR',71:'1MA',72:'2MA',67:'1ES',73:'3MA',74:'4MA',80:'S3Y',81:'SUS',82:'BEL',79:'LJE'}
def norm(w):
    w=unicodedata.normalize('NFD',w)
    w=''.join(c for c in w if not unicodedata.combining(c))
    return re.sub(r'[^\w]','',w.lower()).replace('ς','σ')
def load_ad():
    rows=[r for r in csv.DictReader(open(S,encoding='utf-8-sig')) if r['Text']=='AD']
    for r in rows: r['tbm']=E2T[int(r['e-Sword book'])]
    return rows
def load_usfm_tokens(path):
    out=[];c=0
    for l in open(path,encoding='utf-8-sig'):
        m=re.match(r'\\c (\d+)',l)
        if m: c=int(m.group(1)); continue
        m=re.match(r'\\v (\S+) ?(.*)',l)
        body=m.group(2) if m else (re.sub(r'^\\p ?','',l) if l.startswith('\\p') else None)
        if body is None: continue
        v=m.group(1) if m else '0'
        for w,a in re.findall(r'\\w ([^|]*)\|([^\\]*)\\w\*',body):
            at=dict(re.findall(r'([\w-]+)="([^"]*)"',a))
            out.append(dict(word=w,c=c,v=v,**at))
    return out
