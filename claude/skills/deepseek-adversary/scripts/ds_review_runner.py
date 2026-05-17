#!/usr/bin/env python3
"""DeepSeek v4-pro adversarial review runner.

Usage:
    python3 ds_review_runner.py <prompt_file> <output_file> [effort]

The runner reads a prompt from a file and sends it to DeepSeek v4-pro,
then saves the reasoning and content to the output file.

The prompt file should contain the full review context including:
- Environment state
- Problem background
- Plan details
- Known constraints
- Historical lessons
- Dependencies
- Review dimensions

The output file will contain:
- === REASONING (N chars) ===
- [full reasoning content]
- === CONTENT (N chars) ===
- [final answer]

Optional third argument: reasoning_effort level
- "high" (default): suitable for routine reviews, small vulnerability checks
- "max": for complex architecture reviews, multi-round adversarial debates,
  large-scale plan audits — tasks that need deep, exhaustive reasoning
"""

import sys
import os
import urllib.request
import json


def load_ds_credentials():
    """Load DeepSeek API key and base URL from .env file."""
    ds_key = None
    ds_url = "https://api.deepseek.com"
    env_path = os.path.expanduser("~/.hermes/.env")
    if os.path.exists(env_path):
        with open(env_path) as f:
            for line in f:
                if line.startswith("DEEPSEEK_API_KEY="):
                    ds_key = line.strip().split("=", 1)[1]
                elif line.startswith("DEEPSEEK_BASE_URL="):
                    ds_url = line.strip().split("=", 1)[1]
    return ds_key, ds_url


def run_review(prompt_file, output_file, reasoning_effort="high"):
    ds_key, ds_url = load_ds_credentials()
    if not ds_key:
        print("ERROR: No DeepSeek API key found in ~/.hermes/.env")
        return 1

    # Validate effort level
    valid_efforts = ("high", "max")
    if reasoning_effort not in valid_efforts:
        print(f"WARNING: Invalid reasoning_effort '{reasoning_effort}', falling back to 'high'")
        reasoning_effort = "high"

    # Read prompt
    with open(prompt_file, "r", encoding="utf-8") as f:
        prompt = f.read()

    url = f"{ds_url.rstrip('/')}/chat/completions"
    payload = {
        "model": "deepseek-v4-pro",
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are the DeepSeek adversarial reviewer (red team). "
                    "Find ALL vulnerabilities in the plan, especially critical-severity ones. "
                    "Be strict but fair. If fixes are solid, acknowledge it. "
                    "IMPORTANT: Output must be in English for technical accuracy. "
                    "Use English for all technical terms, code analysis, and vulnerability descriptions. "
                    "Chinese may be used only for direct quotes from the user's Chinese text."
                )
            },
            {"role": "user", "content": prompt}
        ],
        "max_tokens": 16000,
        # DeepSeek thinking mode — always enabled for adversarial reviews
        "reasoning_effort": reasoning_effort,
        # thinking param via extra_body equivalent (direct in payload for REST API)
        "thinking": {"type": "enabled"},
        # NOTE: temperature/top_p/presence_penalty/frequency_penalty are NOT set
        # because they are ignored under thinking mode (DeepSeek API docs).
        # Setting them would be misleading, not functional.
    }

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode('utf-8'),
        headers={
            "Authorization": f"Bearer {ds_key}",
            "Content-Type": "application/json"
        }
    )

    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            result = json.loads(resp.read())
            msg = result['choices'][0]['message']
            reasoning = msg.get('reasoning_content', '') or ''
            content = msg.get('content', '') or ''

            with open(output_file, "w", encoding="utf-8") as f:
                f.write(f"=== REASONING ({len(reasoning)} chars) ===\n")
                f.write(reasoning)
                f.write(f"\n\n=== CONTENT ({len(content)} chars) ===\n")
                f.write(content)

            print(f"Review saved to {output_file}")
            print(f"  reasoning_effort: {reasoning_effort}")
            print(f"  reasoning: {len(reasoning)} chars")
            print(f"  content: {len(content)} chars")
            return 0

    except Exception as e:
        print(f"ERROR: {e}")
        return 1


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(f"Usage: {sys.argv[0]} <prompt_file> <output_file> [effort]")
        print(f"  effort: 'high' (default) or 'max'")
        sys.exit(1)

    effort = sys.argv[3] if len(sys.argv) > 3 else "high"
    sys.exit(run_review(sys.argv[1], sys.argv[2], effort))
