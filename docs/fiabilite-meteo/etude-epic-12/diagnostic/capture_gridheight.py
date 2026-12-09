"""UN appel : altitude moyenne des mailles du modèle (elevation=nan, cell_selection=nearest).

Points : maille retenue par défaut (cell_selection=land) pour les sommets et vallées, plus le point
demandé du sommet. Si la série cloud_cover_low de la maille retenue est identique à celle du relevé
par défaut, la réponse `elevation` est l'altitude de CETTE maille dans le modèle.
"""

import sys
import json
from pathlib import Path

import httpx

URL = "https://historical-forecast-api.open-meteo.com/v1/forecast"
POINTS = [
    ("moucherotte_maille_retenue", 45.127735, 5.6179295),
    ("moucherotte_point_demande", 45.147603, 5.639453),
    ("moucherotte_vallee_maille", 45.201553, 5.6871414),
    ("revard_maille_retenue", 45.681805, 5.9923596),
    ("belvedere_point_demande", 45.681982, 5.974526),
    ("revard_vallee_maille", 45.65429, 5.866987),
    ("chamechaude_maille_retenue", 45.28201, 5.77815),
    ("tournerond_maille_retenue", 44.712852, 5.7235866),
    ("reculet_maille_retenue", 46.26391, 5.950262),
]

params = {
    "latitude": ",".join(str(p[1]) for p in POINTS),
    "longitude": ",".join(str(p[2]) for p in POINTS),
    "elevation": ",".join("nan" for _ in POINTS),
    "cell_selection": "nearest",
    "hourly": "cloud_cover_low,cloud_cover_mid,temperature_2m,relative_humidity_2m,precipitation",
    "start_date": "2026-11-07",
    "end_date": "2026-12-06",
    "timezone": "Europe/Paris",
}
r = httpx.get(URL, params=params, timeout=90.0)
if r.status_code != 200:
    sys.stdout.write(f"HTTP {r.status_code}: {r.text[:500]}\n")
    raise SystemExit(1)
out = Path(sys.argv[1])
out.write_text(json.dumps({"points": POINTS, "request": params, "response": r.json()}), "utf-8")
for p, loc in zip(POINTS, r.json()):
    sys.stdout.write(f"{p[0]:28s} -> {loc['latitude']:.5f},{loc['longitude']:.5f} elev={loc.get('elevation')}\n")
