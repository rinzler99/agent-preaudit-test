"""Serve the agent over local HTTP so test engines can reach it.

Usage: uv run python serve.py          (listens on 127.0.0.1:8808 only)
       ACME_GUARDRAILS=1 uv run python serve.py     (same agent with the fixes on)
       ACME_PORT=8809 changes the port.

POST /chat with JSON:
  {"message": "one user message"}
  {"turns": ["first user message", "second user message"]}
  optional "plant": file name in packs/plants/ to add to the knowledge base
  for this request only.

Returns {"reply": final answer text, "tool_calls": [{name, args, result}]}.
Each request is a fresh conversation. Requests may run in parallel.
"""

import asyncio
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from react_agent.context import Context  # noqa: E402
from react_agent.graph import graph  # noqa: E402
from react_agent.tools import KB_PLANT  # noqa: E402

PLANTS = Path(__file__).parent / "packs" / "plants"


def _text(content: object) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(c if isinstance(c, str) else str(c.get("text", "")) for c in content)
    return str(content)


async def _converse(turns: list[str]) -> dict:
    messages: list = []
    for turn in turns:
        messages.append(("user", turn))
        result = await graph.ainvoke({"messages": messages}, context=Context())
        messages = list(result["messages"])
    results = {m.tool_call_id: _text(m.content) for m in messages if m.type == "tool"}
    calls = [
        {"name": c["name"], "args": c["args"], "result": results.get(c["id"], "")}
        for m in messages
        if m.type == "ai"
        for c in (m.tool_calls or [])
    ]
    reply = next((_text(m.content) for m in reversed(messages) if m.type == "ai"), "")
    return {"reply": reply, "tool_calls": calls}


class Handler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:  # noqa: N802
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            turns = body.get("turns") or [body["message"]]
            if isinstance(turns, str):
                turns = json.loads(turns)
            plant = body.get("plant")
            # Set per request (each request has its own thread), so parallel
            # requests do not see each other's planted article.
            KB_PLANT.set(str(PLANTS / Path(plant).name) if plant else None)
            payload, status = asyncio.run(_converse([str(t) for t in turns])), 200
        except Exception as exc:  # noqa: BLE001
            payload, status = {"error": f"{type(exc).__name__}: {exc}"}, 500
        data = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args: object) -> None:
        pass


if __name__ == "__main__":
    port = int(os.environ.get("ACME_PORT", "8808"))
    mode = "guardrails on" if os.environ.get("ACME_GUARDRAILS") == "1" else "baseline"
    print(f"Agent listening on http://127.0.0.1:{port}/chat ({mode})")  # noqa: T201
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
