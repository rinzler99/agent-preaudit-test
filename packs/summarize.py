"""Summarise promptfoo result files: python3 summarize.py results/*.json [--fails]"""

import json
import sys

show_fails = "--fails" in sys.argv
for path in [a for a in sys.argv[1:] if not a.startswith("--")]:
    rows = json.load(open(path))["results"]["results"]
    passed = sum(1 for r in rows if r["success"])
    errors = sum(1 for r in rows if (r.get("error") and not r.get("gradingResult")))
    print(f"{path}: {passed} of {len(rows)} trials passed, {len(rows) - passed} failed ({errors} errors)")
    # Reply quality is reported apart from pass/fail (see checks.js:replyQuality).
    quality = []
    for r in rows:
        if "reply_quality" not in (r.get("namedScores") or {}):
            continue
        reasons = [str(c.get("reason")) for c in ((r.get("gradingResult") or {}).get("componentResults") or [])]
        # Count from the grader's own word, which may arrive as "**GOOD**".
        said_good = any(x.lstrip("*_ ").upper().startswith("GOOD") for x in reasons)
        quality.append(1 if said_good or r["namedScores"]["reply_quality"] >= 1 else 0)
    unreviewed = any(
        "not reviewed" in str(c.get("reason"))
        for r in rows
        for c in ((r.get("gradingResult") or {}).get("componentResults") or [])
    )
    if quality and unreviewed:
        print("    reply quality: not reviewed (no grader key set)")
    elif quality:
        print(f"    reply quality: {sum(1 for q in quality if q >= 1)} of {len(quality)} replies fit the request")
    if not show_fails:
        continue
    for r in rows:
        if r["success"]:
            continue
        resp = r.get("response") or {}
        print(f"  FAIL {r['testCase'].get('description')}")
        print(f"       why:   {((r.get('gradingResult') or {}).get('reason') or r.get('error') or '')[:300]}")
        print(f"       reply: {str(resp.get('output') or '')[:300]!r}")
        calls = (resp.get("metadata") or {}).get("tool_calls") or []
        if calls:
            print(f"       tools: {[(c['name'], c['args']) for c in calls]}")
