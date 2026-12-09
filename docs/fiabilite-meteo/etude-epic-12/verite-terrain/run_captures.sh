#!/bin/zsh
cd /Users/alex/Desktop/dev/cloudbreak/backend && source .venv/bin/activate && export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.:scripts
for p in moucherotte belvedere-du-revard cret-de-chatillon la-dole puy-de-dome; do
  python scripts/capture_open_meteo.py --peak $p --start 2026-11-08 --end 2026-12-07 --output /private/tmp/claude-501/s/588760693778/scratchpad/epic12/verite-terrain/capture/capture_${p}_best_match_2026-11-08_2026-12-07.json
  echo "done $p $(date)"
  sleep 80
done
