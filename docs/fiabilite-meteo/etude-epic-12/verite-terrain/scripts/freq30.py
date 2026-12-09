import csv, json
from datetime import date, timedelta
from label import *
D0, D1 = date(2026, 11, 8), date(2026, 12, 7)
days = [D0 + timedelta(i) for i in range((D1 - D0).days + 1)]
HOURS = (9, 12, 15)
out = []
summ = {}
for name in BASINS:
    b = basin(name)
    s = dict(jours=len(days), creneaux_dispo=0, creneaux_mer=0, jours_mer_midi=0, jours_mer_any=0, jours_mer_2plus=0, jours_cove_metar_seul=0, seq=[])
    for d in days:
        flags = {}
        for h in HOURS:
            tu = local_to_utc(d, h)
            l = label(name, tu)
            l2 = label(name, tu, umax=100)
            flags[h] = l['mer']
            if l['mer'] is not None: s['creneaux_dispo'] += 1
            if l['mer']: s['creneaux_mer'] += 1
            out.append(dict(bassin=name, sommet=b['peak'], date=d.isoformat(), heure_locale=h, mer=l['mer'], mer_metar_seul=l2['mer'],
                            base_couche_m=l['base'] and round(l['base']), couverture_okta_max=l['cov'], humidite_station_alt=l['U'],
                            t_station_alt=l['T'], anomalie_thermique=l['anom'] and round(l['anom'], 1), metar=l['metar']))
            if h == 12 and l2['mer']: s['jours_cove_metar_seul'] += 1
        n = sum(1 for v in flags.values() if v)
        s['jours_mer_midi'] += bool(flags[12]); s['jours_mer_any'] += n >= 1; s['jours_mer_2plus'] += n >= 2
        s['seq'].append(('M' if flags[12] else ('m' if n else '.')))
    s['seq'] = ''.join(s['seq'])
    summ[name] = s
    print(name, b['icao'], b['altname'], b['altz'], {k: v for k, v in s.items()})
w = csv.DictWriter(open('../verite_terrain_30j_2026-11-08_2026-12-07.csv', 'w', newline=''), fieldnames=list(out[0]))
w.writeheader(); w.writerows(out)
json.dump(summ, open('../frequence_30j.json', 'w'), ensure_ascii=False, indent=1)
