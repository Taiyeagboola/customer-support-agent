import asyncio
import io
import os
import sys

# Force utf-8 encoding for printing to console
if isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if isinstance(sys.stderr, io.TextIOWrapper):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from google.adk.runners import InMemoryRunner
from google.genai import types

from app.agent import app


async def main():
    runner = InMemoryRunner(app=app)
    runner.auto_create_session = True

    queries = [
        "How do I track my package?",
        "What are your shipping rates?",
        "What is the capital of France?",
    ]

    for query in queries:
        print(f"\nUser Query: {query}")
        new_message = types.Content(parts=[types.Part.from_text(text=query)])
        async for event in runner.run_async(
            user_id="customer_1",
            session_id=f"session_{abs(hash(query))}",
            new_message=new_message,
        ):
            message_text = ""
            if event.content and event.content.parts:
                message_text = "".join(p.text for p in event.content.parts if p.text)
            elif event.output:
                message_text = str(event.output)

            if message_text:
                node_name = event.node_info.name if event.node_info else 'unknown'
                print(f"[{event.author or 'System'} (Node: {node_name})] -> {message_text}")

if __name__ == "__main__":
    if "GEMINI_API_KEY" not in os.environ:
        raise ValueError("Please set the GEMINI_API_KEY environment variable before running.")
    asyncio.run(main())
