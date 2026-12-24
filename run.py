"""Send one message to the agent and print every step.

Usage: uv run python run.py "What is your refund policy?"
"""

import asyncio
import sys

from dotenv import load_dotenv

load_dotenv()

from react_agent.context import Context  # noqa: E402
from react_agent.graph import graph  # noqa: E402


async def main(prompt: str) -> None:
    result = await graph.ainvoke(
        {"messages": [("user", prompt)]},
        context=Context(),
    )
    for msg in result["messages"]:
        calls = getattr(msg, "tool_calls", None) or []
        for call in calls:
            print(f"[tool call] {call['name']}({call['args']})")  # noqa: T201
        if msg.content:
            print(f"[{msg.type}] {msg.content}\n")  # noqa: T201


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or "What is your refund policy?"))
