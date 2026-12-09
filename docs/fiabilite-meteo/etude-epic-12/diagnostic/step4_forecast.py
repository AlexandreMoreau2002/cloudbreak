"""Étape 4 : les 175 heures de prévision (8-14/12) : porte par jour, profil des cas G3/G4/G1."""

import sys
import glob
from pathlib import Path
from collections import Counter, defaultdict

sys.path.insert(0, str(Path(__file__).parent))
from diaglib import Opts, evaluate, load_hours, profile, LEVELS_PROD  # noqa: E402
from app.domain.weather_types import WeatherData  # noqa: E402

SCR = Path("/private/tmp/claude-501/s/588760693778/scratchpad")
fc = []
for f in sorted(glob.glob(str(SCR / "forecast/capture_*.json"))):
    fc += load_hours(Path(f), [6, 9, 12, 15, 18])

B = Opts()
byday = defaultdict(Counter)
for h in fc:
    o = evaluate(h, B)
    k = o.verdict if o.verdict != "none" else o.gate.split("_")[0]
    byday[h.date][k] += 1
for d in sorted(byday):
    print(d, dict(byday[d]))

print("\nDétail des cas G3/G4/G1 à 9 h et 12 h (profil de vallée : niveau/alt/HR ; s=sommet ccl ; anneau bas ccl)")
for h in fc:
    if h.hour not in (9, 12):
        continue
    o = evaluate(h, B)
    v = h.cells[o.valley_idx]
    vw = v.weather
    prof = profile(v, LEVELS_PROD)
    lows = [int(c.weather.cloud_cover_low) for i, c in enumerate(h.cells)
            if i > 0 and isinstance(c.weather, WeatherData) and c.elevation < h.altitude - 600]
    highs = [int(c.weather.cloud_cover_low) for i, c in enumerate(h.cells)
             if i > 0 and isinstance(c.weather, WeatherData) and c.elevation >= h.altitude - 600]
    sat = "".join("#" if (lv.relative_humidity >= 88 and lv.dew_point_spread < 2) else "." for lv in prof)
    print(f"{h.peak[:10]:10s} {h.date[5:]} {h.hour:2d}h {o.verdict:6s} {o.score:3d} {o.gate[:40]:40s} "
          f"v{o.valley_idx}({int(v.elevation)}m) ccl={vw.cloud_cover_low:.0f} mid={vw.cloud_cover if vw.cloud_cover is not None else '-'} "
          f"s={h.cells[0].weather.cloud_cover_low:.0f} bas={lows} hauts={highs} sat[{sat}] "
          f"vinv={vw.temperature_850hpa - vw.temperature_2m:.1f} "
          + " ".join(f"{lv.pressure_hpa}:{lv.altitude_m}/{lv.relative_humidity:.0f}" for lv in prof))
