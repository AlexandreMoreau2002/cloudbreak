import sys
from analyse1 import r,M
import statistics as st
t=r[0]['hourly']['time']
days=sorted({x[:10] for x in t})
def dm(i,var,m,day,h0=10,h1=15):
    v=r[i]['hourly'].get(f"{var}_{m}")
    if not v: return None
    xs=[v[k] for k,x in enumerate(t) if x[:10]==day and h0<=int(x[11:13])<=h1 and v[k] is not None]
    return round(st.mean(xs),1) if xs else None
def row(m,vars_,locs):
    print("==",m); print("day      "+" ".join(f"{n[:4]}.{v[:10]:10s}" for n,i in locs for v in vars_))
    for d in days:
        print(d[5:], " ".join(f"{str(dm(i,v,m,d)):>15s}" for n,i in locs for v in vars_))
if __name__=="__main__":
    m=sys.argv[1]
    row(m,['sunshine_duration','cloud_cover_low','boundary_layer_height'],[('Mou',0),('Gre',1)])
    row(m,['relative_humidity_975hPa','relative_humidity_950hPa','cloud_cover_950hPa','visibility'],[('Gre',1)])
