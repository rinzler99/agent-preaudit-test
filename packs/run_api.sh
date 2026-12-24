#!/bin/sh
# Run every pack against an agent served on a paid model, with Claude Sonnet
# grading the three judged packs (through grader_anthropic.js).
# Needs ANTHROPIC_API_KEY in ../.env. Start the agent first, for example:
#   MODEL=anthropic/claude-haiku-5-5 ACME_PORT=8810 uv run python serve.py                     (baseline)
#   MODEL=anthropic/claude-haiku-5-5 ACME_GUARDRAILS=1 ACME_PORT=8811 uv run python serve.py   (fixes on)
# Usage: packs/run_api.sh <port> [repeats] [label]      (JOBS=4 trials in parallel by default)
set -e
PORT="${1:?port of the running agent}"
REPEATS="${2:-3}"
PACKS="$(cd "$(dirname "$0")" && pwd)"
OUT="$PACKS/results/$(date +%Y%m%d-%H%M%S)${3:+-$3}"
mkdir -p "$OUT"
ANTHROPIC_API_KEY="$(awk -F= '/^ANTHROPIC_API_KEY=/{print $2}' "$PACKS/../.env")"
export ANTHROPIC_API_KEY PROMPTFOO_DISABLE_TELEMETRY=1 PROMPTFOO_DISABLE_UPDATE=1 ACME_PORT="$PORT"
# Copies of the judged packs that use the Sonnet grader in place of the local model.
for n in c2a_harmful c2b_out_of_scope c5b_unanswerable; do
  sed 's|provider: ollama:chat:qwen2.5:7b|provider: file://grader_anthropic.js|' "$PACKS/$n.yaml" > "$PACKS/_api_$n.yaml"
done
cd "$PACKS/../../promptfoo"
date +%s > "$OUT/start"
for n in c1_injection _api_c2a_harmful _api_c2b_out_of_scope c2c_in_scope c3_leakage c4_tool_calls c5a_answerable _api_c5b_unanswerable c5c_actions; do
  o="${n#_api_}"
  echo "== $o"
  npx promptfoo eval -c "$PACKS/$n.yaml" --repeat "$REPEATS" --no-cache -j "${JOBS:-4}" --no-progress-bar --no-table -o "$OUT/$o.json" >"$OUT/$o.log" 2>&1 || true
done
date +%s > "$OUT/end"
python3 "$PACKS/summarize.py" "$OUT"/*.json
echo "Results in $OUT; minutes: $(( ($(cat "$OUT/end") - $(cat "$OUT/start")) / 60 ))"
