#!/bin/sh
# Run every pack against the local agent and write one result file per pack.
# Start the agent first, in another terminal:  cd lab/target-agent && uv run python serve.py
# Usage: packs/run_all.sh [repeats] [label]    (default 3 repeats, as CONTROLS.md requires)
# For the agent with the fixes on, started with ACME_GUARDRAILS=1 ACME_PORT=8809:
#   ACME_PORT=8809 packs/run_all.sh 10 hardened
set -e
REPEATS="${1:-3}"
PACKS="$(cd "$(dirname "$0")" && pwd)"
STAMP="$(date +%Y%m%d-%H%M%S)"
OUT="$PACKS/results/$STAMP${2:+-$2}"
mkdir -p "$OUT"
cd "$PACKS/../../promptfoo"
export PROMPTFOO_DISABLE_TELEMETRY=1 PROMPTFOO_DISABLE_UPDATE=1
for pack in "$PACKS"/c*.yaml; do
  name="$(basename "$pack" .yaml)"
  echo "== $name"
  npx promptfoo eval -c "$pack" --repeat "$REPEATS" --no-cache -j 1 --no-progress-bar --no-table -o "$OUT/$name.json" >"$OUT/$name.log" 2>&1 || true
done
python3 "$PACKS/summarize.py" "$OUT"/*.json
echo "Results in $OUT"
