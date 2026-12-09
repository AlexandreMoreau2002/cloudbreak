import csv, sys
from datetime import date
sys.path.insert(0, '.')
from obs import *
rows = list(csv.DictReader(open('/Users/alex/Desktop/dev/cloudbreak/docs/fiabilite-meteo/comparaison-deux-bassins-2026-12-06.csv')))
B = {
 'Moucherotte': dict(metar='LFLS', z=1901, alt=load_mf('38','38567002')),
 'Belvédère du Revard': dict(metar='LFLB', z=1506, alt=load_mf('73','73051001')),
}
M = {k: load_metar(v['metar']) for k, v in B.items()}
for x in rows:
    if x['observation'] == 'sans_image': continue
    b = B[x['site']]
    d = date.fromisoformat(x['date'])
    tu = local_to_utc(d, 12)
    m = last_metar(M[x['site']], tu)
    a = b['alt'].get(tu)
    ce = ceiling_msl(m) if m else None
    A = a['T'] if a else None
    # anomalie : T_alt - T_vallée + 6.5 dz/1000
    anom = None
    if m and a and a['T'] is not None:
        import re
        mm = re.search(r' (M?\d\d)/(M?\d\d)? ', m['metar'])
        if mm:
            tv = float(mm[1].replace('M','-'))
            anom = a['T'] - tv + 6.5*(a['alt']-m['elev'])/1000
    print(x['date'], x['site'][:4], f"{x['observation']:11}", 'ce=%s' % (round(ce) if ce else None), 'U=%s T=%s' % (a and a['U'], a and a['T']), 'anom=%s' % (anom and round(anom,1)), (m or {}).get('metar','')[:70])
