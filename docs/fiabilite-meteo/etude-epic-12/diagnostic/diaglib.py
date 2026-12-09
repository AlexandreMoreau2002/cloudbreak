"""
Diagnostic Epic 12 : copie paramétrable de la logique V1 (score.py, cloud_layer.py) + instrumentation
des portes. Lecture seule sur le repo : on importe les fonctions pures du domaine, on ne modifie rien.

Lancer depuis backend/ : PYTHONPATH=.:scripts python <script du dossier diagnostic>
"""

import json
import math
from typing import Any
from pathlib import Path
from dataclasses import dataclass, field, replace

from app.domain.score import calculate_score
from app.domain.weather_types import WeatherData, PressureLevelData, UnavailableWeather
from app.domain.valley_profile import dew_point_magnus, is_underground, select_valley
from app.domain.score_components import (
    WEIGHT_WIND,
    WEIGHT_HUMIDITY,
    WEIGHT_PRESSURE,
    WEIGHT_INVERSION,
    WEIGHT_CLOUD_BASE,
    _wind_component,
    _pressure_component,
    _humidity_component,
    _cloud_base_component,
    _inversion_component_from_delta,
)
from app.services.weather_providers.open_meteo import OpenMeteoProvider
from replay.engine import FixtureClient, load_fixture, Fixture

LEVELS_PROD = [1000, 975, 950, 925, 900, 850, 800, 700]
LEVELS_875 = [1000, 975, 950, 925, 900, 875, 850, 800, 700]


@dataclass
class Cell:
    """Une maille à une heure : WeatherData de prod + valeurs brutes utiles au diagnostic."""

    elevation: float
    grid_lat: float
    grid_lng: float
    weather: WeatherData | UnavailableWeather
    raw: dict[str, Any]


@dataclass
class Hour:
    peak: str
    altitude: int
    date: str
    hour: int
    cells: list[Cell]  # 0 = sommet, 1..8 anneau


def _raw_at(hourly: dict[str, list[Any]], index: int) -> dict[str, Any]:
    return {k: v[index] for k, v in hourly.items() if k != "time"}


def load_hours(path: Path, hours: list[int], dates: list[str] | None = None) -> list[Hour]:
    fixture: Fixture = load_fixture(path)
    doc = fixture.document
    out: list[Hour] = []
    for date in fixture.dates:
        if dates is not None and date not in dates:
            continue
        for hour in hours:
            stamp = f"{date}T{hour:02d}:00"
            cells = []
            for loc in doc["response"]:
                hourly = loc["hourly"]
                idx = hourly["time"].index(stamp)
                elev = float(loc["elevation"])
                try:
                    w: WeatherData | UnavailableWeather = OpenMeteoProvider._weather_from_hourly(
                        hourly, date, idx, elev
                    )
                except Exception as exc:  # noqa: BLE001
                    w = UnavailableWeather(missing_field=str(exc))
                cells.append(
                    Cell(elev, loc["latitude"], loc["longitude"], w, _raw_at(hourly, idx))
                )
            out.append(Hour(fixture.name, fixture.altitude, date, hour, cells))
    return out


# ── Profil paramétrable ───────────────────────────────────────────────────────


def profile(cell: Cell, levels: list[int]) -> list[PressureLevelData]:
    """Niveaux au-dessus du sol DEM + 50 m, depuis les valeurs brutes (875 hPa possible)."""
    out = []
    for p in levels:
        z = cell.raw.get(f"geopotential_height_{p}hPa")
        t = cell.raw.get(f"temperature_{p}hPa")
        rh = cell.raw.get(f"relative_humidity_{p}hPa")
        if z is None or t is None or rh is None:
            continue
        if is_underground(z, cell.elevation):
            continue
        td = dew_point_magnus(t, rh)
        out.append(PressureLevelData(p, int(z), t, rh, t - td))
    return sorted(out, key=lambda lv: lv.altitude_m)


@dataclass(frozen=True)
class Opts:
    name: str = "V1"
    rh_thr: float = 88.0
    spread_thr: float = 2.0
    levels: tuple[int, ...] = tuple(LEVELS_PROD)
    top_mode: str = "majorant"  # majorant | mid
    layer_source: str = "skewt"  # skewt | cc_level
    cc_level_thr: float = 50.0
    summit_check: str = "ccl"  # ccl | none | rh2m | profile
    summit_ccl_max: float = 30.0
    summit_rh2m_max: float = 90.0
    valley_inv_cap: bool = True  # D7 : T850 - T2m <= 0 => pas d'inversion
    layer_inv_required: bool = True  # inversion au-dessus de la couche <= 0 => pas d'inversion
    margin: int = 150
    clear_sky: float = 45.0
    high_min_ccl: float = 55.0
    valley_mode: str = "lowest"  # lowest | max_ccl_low | lowest_covered
    fog_rule: bool = True


@dataclass
class Layer:
    kind: str
    base: int | None
    top: int | None
    inv: float | None
    last_sat_alt: int | None = None


def detect_layer(cell: Cell, opts: Opts) -> Layer | None:
    w = cell.weather
    assert isinstance(w, WeatherData)
    levels = profile(cell, list(opts.levels))
    if opts.layer_source == "skewt":
        sat = [lv.relative_humidity >= opts.rh_thr and lv.dew_point_spread < opts.spread_thr
               for lv in levels]
    else:
        sat = []
        for lv in levels:
            cc = cell.raw.get(f"cloud_cover_{lv.pressure_hpa}hPa")
            sat.append(cc is not None and cc >= opts.cc_level_thr)
    first = next((i for i, s in enumerate(sat) if s), None)
    if first is None:
        if opts.fog_rule and (
            w.temperature_2m - w.dew_point_2m < 1.0 and w.humidity > 95.0 and w.wind_speed < 10.0
        ):
            return Layer("ground_fog", None, None, w.temperature_850hpa - w.temperature_2m)
        return None
    last = first
    while last + 1 < len(levels) and sat[last + 1]:
        last += 1
    if last + 1 >= len(levels):
        return Layer("unbounded", levels[first].altitude_m, None, None, levels[last].altitude_m)
    above = levels[last + 1:]
    ref = next((lv for lv in above if lv.pressure_hpa == 850), above[0])
    inv = ref.temperature_c - levels[last].temperature_c
    top = levels[last + 1].altitude_m
    if opts.top_mode == "mid":
        top = (levels[last].altitude_m + levels[last + 1].altitude_m) // 2
    return Layer("levels", levels[first].altitude_m, top, inv, levels[last].altitude_m)


def interp_rh(cell: Cell, altitude: float) -> float | None:
    """HR interpolée à une altitude sur le profil de la maille (niveaux 875 compris)."""
    levels = profile(cell, LEVELS_875)
    for a, b in zip(levels, levels[1:]):
        if a.altitude_m <= altitude <= b.altitude_m:
            f = (altitude - a.altitude_m) / max(1, b.altitude_m - a.altitude_m)
            return a.relative_humidity + f * (b.relative_humidity - a.relative_humidity)
    return None


def choose_valley(h: Hour, opts: Opts) -> int:
    pts = [c for c in h.cells]
    valid = [i for i, c in enumerate(pts) if isinstance(c.weather, WeatherData)]
    if opts.valley_mode == "lowest":
        # même règle que la prod (sur toutes les mailles, disponibles ou non)
        from app.domain.weather_types import AreaPoint
        return select_valley([AreaPoint(c.grid_lat, c.grid_lng, c.elevation) for c in pts])
    low = [i for i in valid if i != 0 and pts[i].elevation < h.altitude - 600]
    if not low:
        return min(valid, key=lambda i: pts[i].elevation)
    if opts.valley_mode == "max_ccl_low":
        return max(low, key=lambda i: (pts[i].weather.cloud_cover_low, -pts[i].elevation))  # type: ignore[union-attr]
    raise ValueError(opts.valley_mode)


def summit_ok(h: Hour, summit: Cell, valley: Cell, opts: Opts) -> tuple[bool, float]:
    """(le sommet est hors nuage ?, valeur testée)."""
    sw = summit.weather
    assert isinstance(sw, WeatherData)
    if opts.summit_check == "none":
        return True, float("nan")
    if opts.summit_check == "ccl":
        return sw.cloud_cover_low < opts.summit_ccl_max, sw.cloud_cover_low
    if opts.summit_check == "rh2m":
        pr = summit.raw.get("precipitation") or 0.0
        return (sw.humidity < opts.summit_rh2m_max and pr < 0.2), sw.humidity
    if opts.summit_check == "profile":
        rh = interp_rh(valley, h.altitude)
        if rh is None:
            return True, float("nan")
        return rh < opts.summit_rh2m_max, rh
    raise ValueError(opts.summit_check)


@dataclass
class Outcome:
    score: int
    verdict: str
    gate: str  # porte principale
    caps: list[str] = field(default_factory=list)
    valley_idx: int = 0
    layer: Layer | None = None
    summit_val: float = float("nan")


def evaluate(h: Hour, opts: Opts) -> Outcome | None:
    vi = choose_valley(h, opts)
    summit, valley = h.cells[0], h.cells[vi]
    sw, vw = summit.weather, valley.weather
    if not isinstance(sw, WeatherData) or not isinstance(vw, WeatherData):
        return None
    if vw.cloud_cover_low < opts.clear_sky:
        return Outcome(0, "none", "G1_vallee_sans_nuages_bas", valley_idx=vi)
    layer = detect_layer(valley, opts)
    if layer is None:
        return Outcome(0, "none", "G2_aucune_couche_saturee", valley_idx=vi)
    if layer.kind == "unbounded":
        return Outcome(0, "none", "G3_couche_ouverte_vers_le_haut", valley_idx=vi, layer=layer)
    if layer.top is not None and layer.top >= h.altitude:
        return Outcome(0, "none", "G4_haut_de_couche>=sommet", valley_idx=vi, layer=layer)

    alt = h.altitude
    cb = _cloud_base_component(layer.top, alt) if layer.top is not None else 0.0
    hum = _humidity_component(vw.humidity)
    wind = _wind_component(vw.wind_speed)
    inv = _inversion_component_from_delta(layer.inv) if layer.inv is not None else 0.0
    vinv = vw.temperature_850hpa - vw.temperature_2m
    if vinv > 3.0:
        inv = max(inv, _inversion_component_from_delta(vinv))
    pres = _pressure_component(vw.pressure_msl)
    raw = (WEIGHT_CLOUD_BASE * cb + WEIGHT_HUMIDITY * hum + WEIGHT_WIND * wind
           + WEIGHT_INVERSION * inv + WEIGHT_PRESSURE * pres)
    raw_score = int(round(min(1.0, raw) * 100))

    layer_inv_absent = layer.inv is None or layer.inv <= 0.0
    valley_inv_absent = vinv <= 0.0
    inv_absent = (opts.layer_inv_required and layer_inv_absent) or (
        opts.valley_inv_cap and valley_inv_absent)
    s_ok, s_val = summit_ok(h, summit, valley, opts)

    caps: list[str] = []
    score = raw_score
    if inv_absent:
        tag = []
        if opts.layer_inv_required and layer_inv_absent:
            tag.append("couche")
        if opts.valley_inv_cap and valley_inv_absent:
            tag.append("vallee_D7")
        caps.append("C_pas_inversion(" + "+".join(tag) + ")")
        score = min(score, min(39, int(round(raw_score * 0.55))))
    if layer.top is not None and layer.top > alt - opts.margin:
        caps.append("C_marge_D4")
        score = min(score, min(55, int(round(raw_score * 0.78))))
    if vw.cloud_cover_low < 55.0:
        caps.append("C_vallee<55")
        score = min(score, min(55, int(round(raw_score * 0.82))))
    if vw.wind_speed >= 20.0:
        caps.append("C_vent")
        score = min(score, min(39, int(round(raw_score * 0.6))))
    if not s_ok:
        caps.append("C_sommet_dans_nuage")
        score = min(score, 39)
    score = max(0, score)

    emerges = layer.top is not None and layer.top <= alt - opts.margin and s_ok
    if score >= 70 and not inv_absent and emerges and vw.cloud_cover_low >= opts.high_min_ccl:
        verdict = "high"
    elif score >= 40:
        verdict = "medium"
    else:
        verdict = "low"
    gate = "OK" if verdict == "high" else ("caps:" + ",".join(caps) if caps else "score_brut<seuil")
    if verdict != "high" and not caps:
        gate = f"score_brut={raw_score}"
    return Outcome(score, verdict, gate, caps, vi, layer, s_val)


def prod_check(h: Hour) -> tuple[int, str] | None:
    """Score de prod (calculate_score) pour vérifier que la copie V1 est fidèle."""
    from app.domain.weather_types import AreaPoint
    vi = select_valley([AreaPoint(c.grid_lat, c.grid_lng, c.elevation) for c in h.cells])
    sw, vw = h.cells[0].weather, h.cells[vi].weather
    if not isinstance(sw, WeatherData) or not isinstance(vw, WeatherData):
        return None
    r = calculate_score(sw, vw, h.altitude)
    return r["score"], r["verdict"]


def ref_alert(h: Hour) -> bool | None:
    o = evaluate(h, Opts())
    if o is None:
        return None
    vw = h.cells[o.valley_idx].weather
    sw = h.cells[0].weather
    return vw.cloud_cover_low >= 55 and sw.cloud_cover_low < 30  # type: ignore[union-attr]


def dump(obj: Any, path: Path) -> None:
    path.write_text(json.dumps(obj, indent=1, ensure_ascii=False, default=str), encoding="utf-8")


def isnan(x: float) -> bool:
    return isinstance(x, float) and math.isnan(x)


__all__ = ["Opts", "Hour", "Cell", "load_hours", "evaluate", "prod_check", "replace", "profile",
           "interp_rh", "dump", "ref_alert", "LEVELS_875", "LEVELS_PROD", "detect_layer"]
