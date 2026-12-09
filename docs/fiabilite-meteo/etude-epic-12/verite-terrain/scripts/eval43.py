import csv, itertools
from datetime import date
from label import *
rows = [x for x in csv.DictReader(open('/Users/alex/Desktop/dev/cloudbreak/docs/fiabilite-meteo/comparaison-deux-bassins-2026-12-06.csv')) if x['observation'] != 'sans_image']
SITE = {'Moucherotte': 'grenoble', 'Belvédère du Revard': 'chambery'}

def run(**kw):
    res = []
    for x in rows:
        tu = local_to_utc(date.fromisoformat(x['date']), 12)
        l = label(SITE[x['site']], tu, **kw)
        res.append((x, l))
    return res

def score(res, pos=('continue',), neutral=('partielle',)):
    tp = fp = fn = tn = 0
    for x, l in res:
        o = x['observation']
        if o in neutral: continue
        t = o in pos
        p = bool(l['mer'])
        tp += t and p; fn += t and not p; fp += (not t) and p; tn += (not t) and not p
    return tp, fp, fn, tn

if __name__ == '__main__':
    import sys
    print('Répartition vérité:', {o: sum(1 for x in rows if x['observation']==o) for o in set(x['observation'] for x in rows)})
    for kw in [dict(), dict(min_cov=2), dict(umax=100), dict(margin=0), dict(margin=300), dict(umax=75), dict(umax=90), dict(umax=97), dict(margin=200), dict(margin=50, umax=90, min_cov=2)]:
        r = run(**kw)
        tp, fp, fn, tn = score(r)
        part = [bool(l['mer']) for x, l in r if x['observation']=='partielle']
        site = {s: score([(x,l) for x,l in r if x['site']==s]) for s in SITE}
        print(kw, 'TP/FP/FN/TN=', (tp, fp, fn, tn), 'précision=%.2f rappel=%.2f' % (tp/max(tp+fp,1), tp/max(tp+fn,1)), 'partielles prédites:', sum(part), '/', len(part), site)
    print()
    for x, l in run():
        if x['observation'] in ('continue',) or l['mer']:
            print(x['date'], x['site'][:4], x['observation'], l['mer'], l['base'] and round(l['base']), l['U'], l['anom'] and round(l['anom'],1))
