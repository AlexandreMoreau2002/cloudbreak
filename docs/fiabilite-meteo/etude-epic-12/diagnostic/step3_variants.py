"""Étape 3 : contrefactuels sur les 43 midis annotés, les 175 heures de prévision (8-14/12) et
histogrammes des portes (43 midis, 175 heures, 14 jours Moucherotte, 30 jours x 2 sites)."""

import csv
import sys
import glob
from pathlib import Path
from collections import Counter, defaultdict

sys.path.insert(0, str(Path(__file__).parent))
from diaglib import Opts, evaluate, load_hours, interp_rh, profile, LEVELS_875, replace, Hour, dump  # noqa: E402
from app.domain.weather_types import WeatherData  # noqa: E402

D = Path(__file__).parent
ROOT = Path("/Users/alex/Desktop/dev/cloudbreak")
SCR = Path("/private/tmp/claude-501/s/588760693778/scratchpad")
CSV = ROOT / "docs/fiabilite-meteo/comparaison-deux-bassins-2026-12-06.csv"
FIX = {
    "Moucherotte": D / "data/capture_moucherotte_best_match_2026-11-07_2026-12-06.json",
    "Belvédère du Revard": D / "data/capture_belvedere-du-revard_best_match_2026-11-07_2026-12-06.json",
}
truth = [r for r in csv.DictReader(CSV.open()) if r["observation"] != "sans_image"]
all30 = {site: load_hours(p, [6, 9, 12, 15, 18]) for site, p in FIX.items()}
noon = {site: {h.date: h for h in hs if h.hour == 12} for site, hs in all30.items()}
fc = []
for f in sorted(glob.glob(str(SCR / "forecast/capture_*.json"))):
    fc += load_hours(Path(f), [6, 9, 12, 15, 18])
mouch14 = load_hours(
    ROOT / "backend/tests/fixtures/replay/capture_moucherotte_best_match_2026-11-23_2026-12-06.json",
    [6, 9, 12, 15, 18])

B = Opts()
VARIANTS = [
    B,
    replace(B, name="CF1 sans contrôle nuages bas sommet (D4/D1)", summit_check="none"),
    replace(B, name="CF2 sommet = HR profil vallée à l'altitude < 90 %", summit_check="profile"),
    replace(B, name="CF3a seuil HR 85 / T-Td 2.5", rh_thr=85.0, spread_thr=2.5),
    replace(B, name="CF3b seuil HR 80 / T-Td 3", rh_thr=80.0, spread_thr=3.0),
    replace(B, name="CF4 + niveau 875 hPa", levels=tuple(LEVELS_875)),
    replace(B, name="CF5 haut = milieu des niveaux", top_mode="mid"),
    replace(B, name="CF6 sans plafond D7 (T850-T2m)", valley_inv_cap=False),
    replace(B, name="CF7 aucune inversion exigée", valley_inv_cap=False, layer_inv_required=False),
    replace(B, name="CF8 vallée = maille basse la plus couverte", valley_mode="max_ccl_low"),
    replace(B, name="CF9 couche = cloud_cover par niveau >= 50", layer_source="cc_level"),
    replace(B, name="CF10 seuil ciel clair 45 -> 30", clear_sky=30.0, high_min_ccl=45.0),
]
COMBOS = [
    replace(B, name="C1 = CF8 + CF6", valley_mode="max_ccl_low", valley_inv_cap=False),
    replace(B, name="C2 = CF8 + CF6 + CF2", valley_mode="max_ccl_low", valley_inv_cap=False,
            summit_check="profile"),
    replace(B, name="C3 = C2 + 875 + HR85 + milieu", valley_mode="max_ccl_low",
            valley_inv_cap=False, summit_check="profile", levels=tuple(LEVELS_875), rh_thr=85.0,
            spread_thr=2.5, top_mode="mid"),
    replace(B, name="C4 = CF8 + CF7 + CF2", valley_mode="max_ccl_low", valley_inv_cap=False,
            layer_inv_required=False, summit_check="profile"),
    replace(B, name="C5 = CF8 + CF6 + CF1", valley_mode="max_ccl_low", valley_inv_cap=False,
            summit_check="none"),
]


# Repères simples (sans profil) ---------------------------------------------------------------
def low_cells(h: Hour):
    return [c for i, c in enumerate(h.cells) if i > 0 and isinstance(c.weather, WeatherData)
            and c.elevation < h.altitude - 600]


def ref_simple(h: Hour) -> bool | None:
    from diaglib import choose_valley
    vi = choose_valley(h, B)
    v, s = h.cells[vi].weather, h.cells[0].weather
    if not isinstance(v, WeatherData) or not isinstance(s, WeatherData):
        return None
    return v.cloud_cover_low >= 55 and s.cloud_cover_low < 30


def ref_ring(h: Hour) -> bool | None:
    """Repère anneau : >= 2 mailles basses (z < sommet-600) à ccl >= 55 et sommet hors nuage
    d'après le profil de la maille basse la plus couverte (HR à l'altitude du sommet < 90 %)."""
    lows = low_cells(h)
    if not lows:
        return None
    covered = [c for c in lows if c.weather.cloud_cover_low >= 55]
    if len(covered) < 2:
        return False
    best = max(covered, key=lambda c: c.weather.cloud_cover_low)
    rh = interp_rh(best, h.altitude)
    return rh is None or rh < 90


def ref_ring_ccl(h: Hour) -> bool | None:
    """Repère anneau + contraste : >= 2 mailles basses couvertes (>= 55) ET maille sommet < 30."""
    lows = low_cells(h)
    s = h.cells[0].weather
    if not lows or not isinstance(s, WeatherData):
        return None
    covered = [c for c in lows if c.weather.cloud_cover_low >= 55]
    return len(covered) >= 2 and s.cloud_cover_low < 30


REFS = {"R0 repère banc (vallée>=55 & sommet<30)": ref_simple,
        "R1 anneau (>=2 mailles basses>=55) + HR profil sommet<90": ref_ring,
        "R2 anneau (>=2 mailles basses>=55) + ccl sommet<30": ref_ring_ccl}

OBS = ["continue", "partielle", "absente", "vue_bouchee"]


def score_truth(fn):
    res = defaultdict(Counter)
    for r in truth:
        h = noon[r["site"]][r["date"]]
        res[r["observation"]][fn(h)] += 1
    return res


def fmt(res, strict_keys, broad_keys):
    out = {}
    for obs in OBS:
        n = sum(res[obs].values())
        s = sum(res[obs][k] for k in strict_keys)
        b = sum(res[obs][k] for k in broad_keys)
        out[obs] = (s, b, n)
    return out


lines = []
summary = []
hdr = f"{'variante':58s} | mer continue | partielle | absente (FA) | bouchée (FA) | 175 h: high / high+med"
lines.append(hdr)
lines.append("-" * len(hdr))

for opts in VARIANTS + COMBOS:
    res = score_truth(lambda h: (evaluate(h, opts).verdict if evaluate(h, opts) else "NA"))
    t = fmt(res, ["high"], ["high", "medium"])
    fcv = Counter(evaluate(h, opts).verdict for h in fc if evaluate(h, opts))
    pd = {(h.peak, h.date) for h in fc if (o := evaluate(h, opts)) and o.verdict in ("high", "medium")}
    cell = lambda k: f"{t[k][0]}/{t[k][1]} sur {t[k][2]}"  # noqa: E731
    lines.append(f"{opts.name[:58]:58s} | {cell('continue'):12s} | {cell('partielle'):9s} | "
                 f"{cell('absente'):12s} | {cell('vue_bouchee'):12s} | {fcv['high']:3d} / "
                 f"{fcv['high'] + fcv['medium']:3d}  (jours-sommets alertés {len(pd)}/35)")
    summary.append({"variante": opts.name, **{k: t[k] for k in OBS}, "fc": dict(fcv), "fc_jours": len(pd)})

lines.append("Format : high / (high ou medium) sur effectif. FA = fausse alerte.")
lines.append("")
for name, fn in REFS.items():
    res = score_truth(fn)
    t = fmt(res, [True], [True])
    fcv = Counter(fn(h) for h in fc)
    pd = {(h.peak, h.date) for h in fc if fn(h)}
    lines.append(f"{name[:58]:58s} | " + " | ".join(f"{t[k][0]} sur {t[k][2]}" for k in OBS)
                 + f" | 175 h alertes {fcv[True]}  (jours-sommets {len(pd)}/35)")
    summary.append({"variante": name, **{k: t[k] for k in OBS}, "fc": {str(k): v for k, v in fcv.items()}, "fc_jours": len(pd)})

# V0 depuis le CSV (score rejoué de la contre-enquête, sommet seul)
res = defaultdict(Counter)
for r in truth:
    res[r["observation"]][r["verdict_rejoue"]] += 1
t = fmt(res, ["high"], ["high", "medium"])
lines.append("V0 (CSV contre-enquête, rejeu sommet seul) | " + " | ".join(f"{t[k][0]}/{t[k][1]} sur {t[k][2]}" for k in OBS))

text = "\n".join(lines)
print(text)
(D / "contrefactuels.txt").write_text(text + "\n", "utf-8")
dump(summary, D / "contrefactuels.json")


# Histogrammes des portes ---------------------------------------------------------------------
def gate_hist(hs, opts=B):
    c = Counter()
    for h in hs:
        o = evaluate(h, opts)
        if o is None:
            c["indisponible"] += 1
            continue
        if o.verdict == "high":
            c["high"] += 1
        elif o.verdict == "none":
            c[o.gate] += 1
        else:
            # low/medium : porte = premier plafond actif (ordre de lecture) ou score brut
            c[f"{o.verdict}:{o.gate}"] += 1
    return c


def simplified(c):
    s = Counter()
    for k, v in c.items():
        if k.startswith("G") or k in ("high", "indisponible"):
            s[k] += v
            continue
        verdict, rest = k.split(":", 1)
        if "C_sommet_dans_nuage" in rest:
            s[f"{verdict}: sommet dans le nuage (D1/D4 ccl>=30)"] += v
        if "pas_inversion" in rest:
            tag = "vallée D7 seule" if "couche" not in rest else ("couche+D7" if "vallee" in rest else "couche seule")
            s[f"{verdict}: pas d'inversion ({tag})"] += v
        if "marge_D4" in rest:
            s[f"{verdict}: marge D4 (haut > sommet-150)"] += v
        if "vallee<55" in rest:
            s[f"{verdict}: vallée < 55 %"] += v
        if "vent" in rest:
            s[f"{verdict}: vent >= 20"] += v
        if "score_brut" in rest:
            s[f"{verdict}: score brut < seuil, sans plafond"] += v
    return s


out = []
for label, hs in [
    ("43 midis annotés", [noon[r["site"]][r["date"]] for r in truth]),
    ("175 heures prévision 8-14/12 (5 sommets)", fc),
    ("14 jours Moucherotte 23/11-6/12 (fixture repo, 6-18 h)", mouch14),
    ("30 jours Moucherotte 7/11-6/12 (6-18 h)", all30["Moucherotte"]),
    ("30 jours Belvédère du Revard 7/11-6/12 (6-18 h)", all30["Belvédère du Revard"]),
]:
    c = gate_hist(hs)
    out.append(f"\n## {label} : {len(hs)} cellules")
    out.append("  portes 'none' et verdicts : " + ", ".join(f"{k}={v}" for k, v in sorted(c.items(), key=lambda x: -x[1]) if k.startswith("G") or k in ("high", "indisponible")))
    out.append("  plafonds actifs sur low/medium (un cas peut en cumuler) :")
    for k, v in sorted(simplified(c).items(), key=lambda x: -x[1]):
        if ":" in k:
            out.append(f"    {k} : {v}")
text = "\n".join(out)
print(text)
(D / "portes.txt").write_text(text + "\n", "utf-8")

# Détail des 175 heures : porte par sommet
per = defaultdict(Counter)
for h in fc:
    o = evaluate(h, B)
    per[h.peak][o.gate.split(":")[0] if o.verdict == "none" else o.verdict] += 1
for p, c in per.items():
    print(p, dict(c))
