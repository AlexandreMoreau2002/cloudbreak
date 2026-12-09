import json,re,collections,statistics as st
d=json.load(open('call2_ensemble.json'));r=d['resp'];h=r[0]['hourly'];t=h['time']
mem=collections.defaultdict(list)
for k in h:
    m=re.match(r'sunshine_duration(?:_member\d+)?_(icon_d2_eps|icon_eu_eps|ecmwf_ifs025_ensemble)$',k)
    if m and k[len('sunshine_duration_'):].startswith('member'): mem[m.group(1)].append(k)
for mod,ks in mem.items():
    print(mod,len(ks))
    for day in sorted({x[:10] for x in t}):
        idx=[k for k,x in enumerate(t) if x[:10]==day and 9<=int(x[11:13])<=15]
        res=[];ok=0
        for k in ks:
            s,v=r[0]['hourly'][k],r[1]['hourly'][k]
            xs=[(s[i]-v[i])/3600 for i in idx if s[i] is not None and v[i] is not None]
            if xs: res.append(st.mean(xs))
        if res: print(' ',day,len(res),'membres: part dsun_moyen>=0.4 =',round(sum(x>=0.4 for x in res)/len(res),2),'| dsun min/med/max',round(min(res),2),round(st.median(res),2),round(max(res),2))
