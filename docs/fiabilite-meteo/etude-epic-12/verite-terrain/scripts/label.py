"""Règle d'étiquetage « mer de nuages probable » à partir d'observations réelles.

Mer probable (heure locale h, bassin B, sommet Z) si :
  1. couche nuageuse de vallée : le METAR de l'aéroport (dernier rapport <= 70 min) a une couche
     BKN/OVC/VV (ou, variante souple, >= SCT) dont la base (altitude MSL) est
     <= Z - marge  ET  <= altitude de la station d'altitude - 50 m ;
  2. station d'altitude hors du nuage : humidité relative <= UMAX (85 %).
"""
import re
from obs import *

COV = {"FEW": 1, "SCT": 2, "BKN": 3, "OVC": 4, "VV": 4}
BASINS = {
    "grenoble": dict(icao="LFLS", peak="moucherotte", z=1901, alt=("mf", "38", "38567002", "Chamrousse"), tz="Moucherotte"),
    "chambery": dict(icao="LFLB", peak="belvedere-du-revard", z=1506, alt=("mf", "73", "73051001", "Mont du Chat"), tz="Belvédère du Revard"),
    "annecy": dict(icao="LFLP", peak="cret-de-chatillon", z=1702, alt=("mf", "73", "73051001", "Mont du Chat")),
    "geneve": dict(icao="LSGG", peak="la-dole", z=1678, alt=("ch", "dol", 1670, "La Dôle")),
    "clermont": dict(icao="LFLC", peak="puy-de-dome", z=1464, alt=("mf", "63", "63098001", "Chastreix")),
}
_cache = {}


def basin(name):
    if name in _cache:
        return _cache[name]
    b = dict(BASINS[name])
    b["metar"] = load_metar(b["icao"])
    a = b["alt"]
    b["altobs"] = load_mf(a[1], a[2]) if a[0] == "mf" else load_ch(a[1], a[2])
    b["altname"] = a[3]
    b["altz"] = next(iter(b["altobs"].values()))["alt"]
    _cache[name] = b
    return b


def tair(metar_text):
    mm = re.search(r" (M?\d\d)/(M?\d\d)? ", metar_text)
    return float(mm[1].replace("M", "-")) if mm else None


def label(name, tu, margin=100, umax=85, min_cov=3, maxage=70):
    """tu : instant UTC. Retourne un dict de diagnostic, 'mer' True/False/None (donnée absente)."""
    b = basin(name)
    m = last_metar(b["metar"], tu, maxage)
    a = b["altobs"].get(tu.replace(minute=0, second=0, microsecond=0))
    out = dict(mer=None, metar=m["metar"] if m else None, base=None, cov=None, U=None, T=None, anom=None)
    if m is None or a is None or a["U"] is None:
        return out
    limit = min(b["z"] - margin, b["altz"] - 50)
    cov = cover_below(m, limit)
    base = None
    for c, h in m["layers"]:
        if COV.get(c, 0) >= min_cov and h is not None:
            bb = m["elev"] + h * FT
            if bb <= limit and (base is None or bb < base):
                base = bb
    tv = tair(m["metar"])
    out.update(base=base, cov=cov, U=a["U"], T=a["T"], limit=limit)
    if tv is not None and a["T"] is not None:
        out["anom"] = a["T"] - tv + 6.5 * (a["alt"] - m["elev"]) / 1000
    out["mer"] = bool(base is not None and a["U"] <= umax)
    return out
