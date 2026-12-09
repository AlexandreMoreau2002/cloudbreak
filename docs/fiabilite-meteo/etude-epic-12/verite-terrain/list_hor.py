import sys,csv,gzip,collections
d=sys.argv[1]
r=csv.DictReader(gzip.open(f'raw/H_{d}.csv.gz','rt'),delimiter=';')
s={}
for x in r:
    if x['AAAAMMJJHH']<'2026110700': continue
    k=(x['NUM_POSTE'],x['NOM_USUEL'],x['ALTI'],x['LAT'],x['LON'])
    c=s.setdefault(k,collections.Counter())
    c['n']+=1
    for v in ('U','INS','GLO','N','NBAS','T'):
        if x[v].strip(): c[v]+=1
for k,c in sorted(s.items(), key=lambda kv: float(kv[0][2] or 0)):
    if float(k[2] or 0)>=500: print(d,k,dict(c))
