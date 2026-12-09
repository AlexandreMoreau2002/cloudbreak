"""Chargement des observations (METAR IEM, Météo-France horaire, MeteoSwiss horaire)."""
import csv
import gzip
from datetime import datetime, timedelta, timezone, UTC
from pathlib import Path
from zoneinfo import ZoneInfo

RAW = Path(__file__).resolve().parent.parent / "raw"
PARIS = ZoneInfo("Europe/Paris")
FT = 0.3048


def load_metar(icao):
    out = []
    for r in csv.DictReader(open(RAW / f"{icao}.csv")):
        t = datetime.strptime(r["valid"], "%Y-%m-%d %H:%M").replace(tzinfo=UTC)
        layers = []
        for i in range(1, 5):
            c, h = r[f"skyc{i}"], r[f"skyl{i}"]
            if c in ("M", "") :
                continue
            layers.append((c, float(h) if h not in ("M", "") else None))
        out.append({"t": t, "metar": r["metar"], "layers": layers,
                    "elev": float(r["elevation"])})
    out.sort(key=lambda x: x["t"])
    return out


def ceiling_msl(rec):
    """Base (m, altitude) de la plus basse couche BKN/OVC/VV ; None si aucune."""
    best = None
    for c, h in rec["layers"]:
        if c in ("BKN", "OVC", "VV") and h is not None:
            b = rec["elev"] + h * FT
            best = b if best is None or b < best else best
    return best


def lowest_any_msl(rec):
    best = None
    for c, h in rec["layers"]:
        if c in ("FEW", "SCT", "BKN", "OVC", "VV") and h is not None:
            b = rec["elev"] + h * FT
            best = b if best is None or b < best else best
    return best


def cover_below(rec, z):
    """Plus forte couverture (ordre FEW<SCT<BKN<OVC) dont la base est sous z (m)."""
    order = {"FEW": 1, "SCT": 2, "BKN": 3, "OVC": 4, "VV": 4}
    m = 0
    for c, h in rec["layers"]:
        if c in order and h is not None and rec["elev"] + h * FT <= z:
            m = max(m, order[c])
    return m


def last_metar(recs, t_utc, max_age_min=70):
    best = None
    for r in recs:
        if r["t"] <= t_utc and t_utc - r["t"] <= timedelta(minutes=max_age_min):
            best = r
    return best


def f(x):
    try:
        return float(x.replace(",", "."))
    except Exception:
        return None


def load_mf(dep, poste):
    out = {}
    for r in csv.DictReader(gzip.open(RAW / f"H_{dep}.csv.gz", "rt"), delimiter=";"):
        if r["NUM_POSTE"] != poste or r["AAAAMMJJHH"] < "2026110600":
            continue
        t = datetime.strptime(r["AAAAMMJJHH"], "%Y%m%d%H").replace(tzinfo=UTC)
        out[t] = {"T": f(r["T"]), "TD": f(r["TD"]), "U": f(r["U"]),
                  "INS": f(r["INS"]), "GLO": f(r["GLO"]), "alt": float(r["ALTI"])}
    return out


def load_ch(abbr, alt):
    out = {}
    for r in csv.DictReader(open(RAW / f"ch_{abbr}_h_recent.csv"), delimiter=";"):
        t = datetime.strptime(r["reference_timestamp"], "%d.%m.%Y %H:%M").replace(tzinfo=UTC)
        if t < datetime(2026, 11, 6, tzinfo=UTC):
            continue
        out[t] = {"T": f(r["tre200h0"]), "TD": f(r["tde200h0"]), "U": f(r["ure200h0"]),
                  "INS": f(r["sre000h0"]), "GLO": f(r["gre000h0"]), "alt": alt}
    return out


def local_to_utc(day, hour):
    return datetime(day.year, day.month, day.day, hour, tzinfo=PARIS).astimezone(UTC)
