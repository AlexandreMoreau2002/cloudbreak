"""
Capture diagnostic (UN appel réseau) : sommet + anneau de 8 points, historical forecast best_match,
mêmes variables que le provider + variables de diagnostic (875 hPa, couverture par niveau, nuages
moyens/hauts, visibilité, précipitations, couche limite). Format identique à capture_open_meteo.py
(les variables en plus sont ignorées par le provider).

    cd backend && source .venv/bin/activate
    PYTHONPATH=.:scripts python <ce fichier> --peak moucherotte --start 2026-11-07 \
        --end 2026-12-06 --output <fichier>
"""

import sys
import json
import argparse
from pathlib import Path
from datetime import UTC, datetime

import httpx
from capture_open_meteo import URL, build_document, build_params
from replay.engine import find_peak, load_peaks

from app.domain.valley_profile import ring_points

EXTRA = [
    "temperature_875hPa",
    "relative_humidity_875hPa",
    "geopotential_height_875hPa",
    "precipitation",
    "cloud_cover_mid",
    "cloud_cover_high",
    "visibility",
    "boundary_layer_height",
    *[f"cloud_cover_{p}hPa" for p in (1000, 975, 950, 925, 900, 850, 800, 700)],
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--peak", required=True)
    parser.add_argument("--start", required=True)
    parser.add_argument("--end", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    peak = find_peak(load_peaks(), slug=args.peak)
    assert peak is not None
    points = [(peak["lat"], peak["lng"])] + ring_points(peak["lat"], peak["lng"])
    params = build_params(points, args.start, args.end, "best_match")
    params["hourly"] = params["hourly"] + "," + ",".join(EXTRA)
    response = httpx.get(URL, params=params, timeout=90.0)
    if response.status_code != 200:
        sys.stdout.write(f"HTTP {response.status_code}: {response.text[:500]}\n")
        return 1
    document = build_document(peak, points, params, response.json(), datetime.now(UTC).isoformat())
    args.output.write_text(json.dumps(document, separators=(",", ":")), encoding="utf-8")
    sys.stdout.write(f"{len(document['response'])} mailles -> {args.output}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
