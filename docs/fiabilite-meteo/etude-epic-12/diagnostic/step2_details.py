"""Étape 2 : détail des mers observées (continue / partielle) et des vues bouchées : anneau,
profil du sommet (HR, couverture par niveau), position des nuages du sommet par rapport à son altitude."""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from diaglib import load_hours, profile, LEVELS_875  # noqa: E402

D = Path(__file__).parent
ROOT = Path("/Users/alex/Desktop/dev/cloudbreak")
CSV = ROOT / "docs/fiabilite-meteo/comparaison-deux-bassins-2026-12-06.csv"
FIX = {
    "Moucherotte": D / "data/capture_moucherotte_best_match_2026-11-07_2026-12-06.json",
    "Belvédère du Revard": D / "data/capture_belvedere-du-revard_best_match_2026-11-07_2026-12-06.json",
}
GRID_H = {"Moucherotte": 1412, "Belvédère du Revard": 1382}
truth = [r for r in csv.DictReader(CSV.open()) if r["observation"] != "sans_image"]
hours = {site: {h.date: h for h in load_hours(p, [12])} for site, p in FIX.items()}

for obs in ("continue", "partielle", "vue_bouchee", "absente"):
    print(f"\n===== {obs} =====")
    for r in truth:
        if r["observation"] != obs:
            continue
        h = hours[r["site"]][r["date"]]
        s = h.cells[0]
        ring = " ".join(
            f"{i}:{int(c.elevation)}m/{int(c.weather.cloud_cover_low) if hasattr(c.weather,'cloud_cover_low') else 'NA'}"
            for i, c in enumerate(h.cells) if i > 0)
        # profil du sommet : niveaux entre sol de la maille modèle et 3000 m
        sp = profile(s, LEVELS_875)
        below = [lv for lv in sp if lv.altitude_m < h.altitude - 50]
        above = [lv for lv in sp if lv.altitude_m >= h.altitude - 50]
        def cc(lv):
            return s.raw.get(f"cloud_cover_{lv.pressure_hpa}hPa")
        sprof = " ".join(
            f"{lv.pressure_hpa}:{lv.altitude_m}/{lv.relative_humidity:.0f}%/cc{cc(lv) if cc(lv) is not None else '-'}"
            for lv in sp if lv.altitude_m < 3200)
        print(f"{r['date']} {r['site'][:5]} s_ccl={s.weather.cloud_cover_low:.0f} mid={s.raw['cloud_cover_mid']} "
              f"rh2m={s.weather.humidity:.0f} pr={s.raw['precipitation']} vis={s.raw['visibility']} "
              f"blh={s.raw['boundary_layer_height']}\n    anneau {ring}\n    sommet(z modèle {GRID_H[r['site']]}): {sprof}")
        v = h.cells[2 if r['site'] == 'Moucherotte' else 7]
        vp = profile(v, LEVELS_875)
        vprof = " ".join(
            f"{lv.pressure_hpa}:{lv.altitude_m}/{lv.relative_humidity:.0f}%/{lv.temperature_c:.1f}°/cc{v.raw.get(f'cloud_cover_{lv.pressure_hpa}hPa','-')}"
            for lv in vp if lv.altitude_m < 3200)
        print(f"    vallée T2m={v.weather.temperature_2m} rh2m={v.weather.humidity} vis={v.raw['visibility']} blh={v.raw['boundary_layer_height']} : {vprof}")
