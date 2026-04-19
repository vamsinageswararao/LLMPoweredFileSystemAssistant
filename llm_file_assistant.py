"""
llm_file_assistant.py - LLM-powered File Assistant
====================================================
Uses the Anthropic Messages API with tool-use to let Claude read, list,
write, and search files autonomously based on plain-English user queries.
"""

import os
import json
import anthropic          # pip install anthropic

from dotenv import load_dotenv   # pip install python-dotenv
load_dotenv()
from fs_tools import TOOL_SCHEMAS, dispatch_tool

ANTHROPIC_API_KEY: str = os.environ.get("ANTHROPIC_API_KEY", "YOUR_API_KEY_HERE")

MODEL = "claude-opus-4-5"

SYSTEM_PROMPT = """You are a helpful file-system assistant.
You can read, list, write, and search files using the tools available to you.
When the user asks about files or directories, use the tools to get real data before answering.
Always report back what you found clearly and concisely.
"""


def run_assistant(user_query: str, verbose: bool = True) -> str:
    """
    Send *user_query* to Claude and execute any tool calls it makes.
    Returns the final text response.
    """
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    messages = [{"role": "user", "content": user_query}]

    if verbose:
        print(f"\n{'─'*60}")
        print(f"USER: {user_query}")
        print(f"{'─'*60}")

    # ── Agentic loop ──────────────────────────────────────────────
    while True:
        response = client.messages.create(
            model=MODEL,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=TOOL_SCHEMAS,
            messages=messages,
        )

        # Collect text blocks for display
        text_parts = [b.text for b in response.content if b.type == "text"]
        if text_parts and verbose:
            print("\nASSISTANT:", " ".join(text_parts))

        # If Claude is done, return its final text
        if response.stop_reason == "end_turn":
            return " ".join(text_parts)

        # If Claude wants to use tools …
        if response.stop_reason == "tool_use":
            # Append the assistant turn (may include text + tool_use blocks)
            messages.append({"role": "assistant", "content": response.content})

            # Execute every tool the model requested
            tool_results = []
            for block in response.content:
                if block.type != "tool_use":
                    continue

                tool_name  = block.name
                tool_input = block.input

                if verbose:
                    print(f"\n  🔧 Tool call: {tool_name}({json.dumps(tool_input, indent=2)})")

                result = dispatch_tool(tool_name, tool_input)

                if verbose:
                    preview = json.dumps(result)[:300]
                    print(f"  ✅ Result preview: {preview}{'…' if len(json.dumps(result)) > 300 else ''}")

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": json.dumps(result),
                })

            # Feed all results back in a single user turn
            messages.append({"role": "user", "content": tool_results})

        else:
            # Unexpected stop reason — return whatever text we have
            return " ".join(text_parts)


# ──────────────────────────────────────────────────────────────────────────────
# Interactive CLI
# ──────────────────────────────────────────────────────────────────────────────
def main():
    print("╔══════════════════════════════════════════════╗")
    print("║        LLM File Assistant  (Anthropic)       ║")
    print("║  Type 'exit' or 'quit' to stop               ║")
    print("╚══════════════════════════════════════════════╝\n")

    # Quick sanity-check
    if ANTHROPIC_API_KEY == "YOUR_API_KEY_HERE":
        print("WARNING: No API key set!\n"
              "   Set the ANTHROPIC_API_KEY env-var or edit ANTHROPIC_API_KEY in this file.\n")

    while True:
        try:
            query = input("You › ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not query:
            continue
        if query.lower() in {"exit", "quit"}:
            print("Goodbye!")
            break

        run_assistant(query)


if __name__ == "__main__":
    main()
