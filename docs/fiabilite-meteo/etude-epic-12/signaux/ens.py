import json,re,collections,statistics as st
d=json.load(open('call2_ensemble.json'));r=d['resp']
h=r[0]['hourly'];t=h['time']
print(len(t),t[0],t[-1])
groups=collections.defaultdict(lambda:collections.defaultdict(list))
for k,v in h.items():
    if k=='time':continue
    m=re.match(r'(.+?)(?:_member\d+)?_(icon_d2_eps|icon_eu_eps|ecmwf_ifs025_ensemble)$',k)
    if not m: continue
    groups[m.group(2)][m.group(1)].append(k)
for mod,g in groups.items():
    print(mod,{var:(len(ks),sum(any(x is not None for x in h[k]) for k in ks)) for var,ks in g.items()})
# probability of mer per day: member says valley cc_low>=70 & summit cc_low<=30 (9-15h)
import sys
for mod in ['icon_d2_eps','icon_eu_eps']:
    print(mod)
    nm=len(groups[mod]['cloud_cover_low'])
    days=sorted({x[:10] for x in t})
    for day in days:
        idx=[k for k,x in enumerate(t) if x[:10]==day and 9<=int(x[11:13])<=15]
        probs=[];sund=[]
        for mem in range(nm):
            def col(i,var):
                k=sorted(groups[mod][var])[mem]; return r[i]['hourly'][k]
            cs,cv=col(0,'cloud_cover_low'),col(1,'cloud_cover_low')
            ss,sv=col(0,'sunshine_duration'),col(1,'sunshine_duration')
            n=c=0;sd=[]
            for k in idx:
                if cs[k] is None or cv[k] is None: continue
                n+=1; c+= (cv[k]>=70 and cs[k]<=30)
                if ss[k] is not None and sv[k] is not None: sd.append((ss[k]-sv[k])/3600)
            if n: probs.append(c/n)
            if sd: sund.append(st.mean(sd))
        if probs: print(' ',day,'membres',len(probs),'part membres (>=50% des heures 9-15h valee couvert/sommet degage)=',round(sum(p>=0.5 for p in probs)/len(probs),2),'| moy heures=',round(st.mean(probs),2),'| dsun moy',round(st.mean(sund),2) if sund else None)
