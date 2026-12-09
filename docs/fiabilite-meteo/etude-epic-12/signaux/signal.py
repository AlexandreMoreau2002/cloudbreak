import csv
from analyse1 import r
t=r[0]['hourly']['time']
def v(i,var,m): return r[i]['hourly'].get(f"{var}_{m}")
pairs=[('moucherotte',0,1),('chamechaude',2,1),('revard',3,4)]
out=[]
for m in ['meteoswiss_icon_ch2','icon_d2','best_match','meteofrance_arome_france_hd','ecmwf_ifs025']:
  for name,s,va in pairs:
    for d in sorted({x[:10] for x in t}):
        idx=[k for k,x in enumerate(t) if x[:10]==d and 9<=int(x[11:13])<=15]
        def cnt(f):
            c=n=0
            for k in idx:
                try:
                    if f(k): c+=1
                    n+=1
                except TypeError: pass
            return c,n
        ss,sv,cs,cv=[v(s,'sunshine_duration',m),v(va,'sunshine_duration',m),v(s,'cloud_cover_low',m),v(va,'cloud_cover_low',m)]
        a=cnt(lambda k: ss[k]/3600-sv[k]/3600>=0.5) if ss else (0,0)
        b=cnt(lambda k: cv[k]>=70 and cs[k]<=30)
        out.append([m,name,d,f"{a[0]}/{a[1]}",f"{b[0]}/{b[1]}"])
w=csv.writer(open('signal_hours_9_15.csv','w'));w.writerow(['model','peak','day','h_sun_diff>=0.5','h_valleyCClow>=70_&_summitCClow<=30']);w.writerows(out)
for m in ['meteoswiss_icon_ch2','icon_d2','best_match','meteofrance_arome_france_hd']:
    print(m)
    for name in ['moucherotte','revard']:
        print(' ',name,' '.join(f"{o[2][8:]}:{o[3]}|{o[4]}" for o in out if o[0]==m and o[1]==name))
