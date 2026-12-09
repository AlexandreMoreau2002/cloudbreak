import csv
from collections import Counter, defaultdict
V='..'
P2B={'Moucherotte':'grenoble','Belvédère du Revard':'chambery','Crêt de Châtillon':'annecy','La Dôle':'geneve','Puy de Dôme':'clermont'}
truth={(x['bassin'],x['date'],int(x['heure_locale'])):x for x in csv.DictReader(open(f'{V}/verite_terrain_30j_2026-11-08_2026-12-07.csv'))}
rows=list(csv.DictReader(open(f'{V}/replay_rows_5bassins.csv')))
print(Counter(r['v1_verdict'] for r in rows), Counter(r['v0_verdict'] for r in rows), Counter(r['unavailable_field'] for r in rows))
def alerts(r, m):
    if m=='V0 high': return r['v0_verdict']=='high'
    if m=='V1 high': return r['v1_verdict']=='high'
    if m=='V1 medium+': return r['v1_verdict'] in ('high','medium')
    if m=='repère': return r['ref_alert']=='True'
out=[]
for m in ['V0 high','V1 high','V1 medium+','repère']:
    tot=Counter()
    for pk,b in P2B.items():
        c=Counter()
        for r in rows:
            if r['peak']!=pk: continue
            t=truth.get((b,r['date'],int(r['hour'])))
            if not t or t['mer'] not in('True','False'): continue
            tr=t['mer']=='True'; al=alerts(r,m)
            c['TP' if tr and al else 'FN' if tr else 'FP' if al else 'TN']+=1
        tot+=c
        out.append(dict(methode=m,bassin=b,**c))
        print(m,b,dict(c),'rappel=%.0f%%'%(100*c['TP']/max(c['TP']+c['FN'],1)),'faux alertes/alertes=%d/%d'%(c['FP'],c['TP']+c['FP']))
    print(m,'TOTAL',dict(tot),'rappel=%.0f%%'%(100*tot['TP']/max(tot['TP']+tot['FN'],1)),'precision=%.0f%%'%(100*tot['TP']/max(tot['TP']+tot['FP'],1)))
w=csv.DictWriter(open(f'{V}/v1_vs_verite_par_bassin.csv','w',newline=''),fieldnames=['methode','bassin','TP','FN','FP','TN'],restval=0);w.writeheader();w.writerows(out)
# jours (midi) : mer détectée par V1 high = au moins un des 3 créneaux
print('--- par jour (>=1 créneau)')
for m in ['V1 high','V1 medium+']:
  for pk,b in P2B.items():
    d=defaultdict(lambda:[False,False])
    for r in rows:
        if r['peak']!=pk: continue
        t=truth.get((b,r['date'],int(r['hour'])))
        if not t or t['mer'] not in('True','False'): continue
        d[r['date']][0]|=t['mer']=='True'; d[r['date']][1]|=alerts(r,m)
    tp=sum(1 for a,c in d.values() if a and c);fn=sum(1 for a,c in d.values() if a and not c);fp=sum(1 for a,c in d.values() if c and not a)
    print(m,b,'jours mer vraie',tp+fn,'détectés',tp,'ratés',fn,'fausses alertes',fp)
