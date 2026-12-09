"""Étape 1 : V1 (chaîne de prod rejouée) sur les 43 midis annotés + portes + fidélité de la copie."""

import csv
import sys
from pathlib import Path
from collections import Counter

sys.path.insert(0, str(Path(__file__).parent))
from diaglib import Opts, evaluate, load_hours, prod_check, profile, LEVELS_875  # noqa: E402

D = Path(__file__).parent
ROOT = Path("/Users/alex/Desktop/dev/cloudbreak")
CSV = ROOT / "docs/fiabilite-meteo/comparaison-deux-bassins-2026-12-06.csv"
FIX = {
    "Moucherotte": D / "data/capture_moucherotte_best_match_2026-11-07_2026-12-06.json",
    "Belvédère du Revard": D / "data/capture_belvedere-du-revard_best_match_2026-11-07_2026-12-06.json",
}

truth = [r for r in csv.DictReader(CSV.open()) if r["observation"] != "sans_image"]
print("cas annotés:", len(truth), Counter(r["observation"] for r in truth))

hours = {site: {h.date: h for h in load_hours(p, [12])} for site, p in FIX.items()}

rows = []
mismatch = 0
for r in truth:
    h = hours[r["site"]][r["date"]]
    o = evaluate(h, Opts())
    p = prod_check(h)
    if p is None or o is None or (o.score, o.verdict) != p:
        mismatch += 1
    vi = o.valley_idx
    v = h.cells[vi]
    s = h.cells[0]
    vw, sw = v.weather, s.weather
    prof = profile(v, LEVELS_875)
    maxrh = max(prof, key=lambda lv: lv.relative_humidity)
    rows.append({
        "date": r["date"], "site": r["site"], "obs": r["observation"],
        "v0_verdict": r["verdict_rejoue"], "v0_score": r["score_rejoue"],
        "v1_verdict": o.verdict, "v1_score": o.score, "porte": o.gate,
        "ref": int(vw.cloud_cover_low >= 55 and sw.cloud_cover_low < 30),
        "vallee_idx": vi, "vallee_elev": v.elevation,
        "vallee_ccl": vw.cloud_cover_low, "sommet_ccl": sw.cloud_cover_low,
        "sommet_rh2m": sw.humidity, "sommet_precip": s.raw.get("precipitation"),
        "layer_base": o.layer.base if o.layer else None,
        "layer_top": o.layer.top if o.layer else None,
        "layer_inv": round(o.layer.inv, 1) if o.layer and o.layer.inv is not None else None,
        "vallee_inv_T850_T2m": round(vw.temperature_850hpa - vw.temperature_2m, 1),
        "vallee_rh2m": vw.humidity, "vallee_vent": vw.wind_speed,
        "max_rh_profil": f"{maxrh.relative_humidity:.0f}%@{maxrh.pressure_hpa}({maxrh.altitude_m}m,spread {maxrh.dew_point_spread:.1f})",
        "profil": " ".join(f"{lv.pressure_hpa}:{lv.altitude_m}m/{lv.relative_humidity:.0f}%/{lv.temperature_c:.1f}" for lv in prof),
        "csv_hist_bas_val1": r["hist_bas_val1_pct"], "csv_hist_bas_val2": r["hist_bas_val2_pct"],
    })

print("écarts copie/prod:", mismatch)
out = D / "midis_v1.csv"
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)

def table(key):
    c = Counter((x["obs"], x[key]) for x in rows)
    for obs in ["continue", "partielle", "absente", "vue_bouchee"]:
        n = sum(v for (o, _), v in c.items() if o == obs)
        print(f"  {obs:12s} n={n:2d}", {k: v for (o, k), v in c.items() if o == obs})

print("V1 verdicts par observation"); table("v1_verdict")
print("V0 verdicts par observation"); table("v0_verdict")
print("Repère par observation"); table("ref")
print("Portes V1 (none/low/medium) :")
c = Counter((x["obs"], x["porte"]) for x in rows if x["v1_verdict"] != "high")
for k, v in sorted(c.items()):
    print("  ", k, v)
for x in rows:
    if x["obs"] in ("continue", "partielle"):
        print(x["date"], x["site"][:5], x["obs"][:4], x["v1_verdict"], x["v1_score"], x["porte"],
              "| v", x["vallee_idx"], x["vallee_elev"], "ccl", x["vallee_ccl"], "| s ccl", x["sommet_ccl"],
              "rh", x["sommet_rh2m"], "| top", x["layer_top"], "inv", x["layer_inv"], "vinv",
              x["vallee_inv_T850_T2m"], "|", x["max_rh_profil"])
