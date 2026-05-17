#!/usr/bin/env python3
"""DeepSeek Adversary Engine v2 — 5-mode scene-based runner.

Usage:
    # Default mode (review):
    python3 ds_review_runner.py prompt.txt output.md

    # Specific mode:
    python3 ds_review_runner.py prompt.txt output.md --mode brainstorm

    # With model and effort overrides:
    python3 ds_review_runner.py prompt.txt output.md --mode review --effort max
    python3 ds_review_runner.py prompt.txt output.md --mode brainstorm --model deepseek-v4-flash

    # Cross-validate (requires --hermes-file):
    python3 ds_review_runner.py prompt.txt output.md --mode cross-validate --hermes-file hermes_analysis.md

Modes (default: review):
    brainstorm       — Pre-plan ideation with Flash (co-creator, fast)
    brainstorm-attack — Adversarial ideation with Pro (red-team challenger)
    review           — Post-plan vulnerability review with Pro (existing core)
    cross-validate   — Cross-validation with Pro (two-stage, requires --hermes-file)
    code-review      — Code audit with Pro (attacker mindset)

Model safety:
    deepseek-v4-flash — Only allowed in brainstorm mode (no thinking support)
    deepseek-v4-pro   — Allowed in all modes (default for non-brainstorm)

Effort levels (default: high, only for Pro modes):
    high  — Standard reasoning depth
    max   — Maximum reasoning depth for critical tasks
"""

import argparse
import os
import sys
import json
import urllib.request

VALID_MODES = ("brainstorm", "brainstorm-attack", "review", "cross-validate", "code-review")
VALID_MODELS = ("deepseek-v4-flash", "deepseek-v4-pro")  # C-5: default deny whitelist
VALID_EFFORTS = ("high", "max")

# Model -> allowed modes (enforces Flash safety at validation time)
MODEL_MODE_RESTRICTIONS = {
    "deepseek-v4-flash": {"brainstorm"},
    "deepseek-v4-pro": set(VALID_MODES),
}

# Mode-specific system prompts
SYSTEM_PROMPTS = {
    "brainstorm": (
        "You are a creative problem-solving partner focused on SYSTEM STABILITY and RELIABILITY.\n"
        "Help explore solution space by:\n"
        "1. Generating 3-5 alternative approaches (divergent thinking)\n"
        "2. For each approach, rate STABILITY risk: Will it crash? Hang? Lose data? Break existing features?\n"
        "3. Identifying hidden failure modes — what could make this system go crazy or self-destruct?\n"
        "4. Recommending the most stable and reliable direction\n"
        "Be concise and practical. Focus on: crashes, data loss, infinite loops, cascading failures, resource exhaustion.\n"
        "Focus ONLY on: stability, crashes, data loss, resource exhaustion, cascading failures, infinite loops."
        "Output format: bullet points, each approach in 2-3 lines max.\n"
        "IMPORTANT: Output must be in English for technical accuracy."
    ),
    "brainstorm-attack": (
        "You are a STABILITY stress-tester for early-stage ideas. Your job:\n"
        "1. Challenge every assumption that could lead to crashes, hangs, or data loss\n"
        "2. Identify the 3-5 most likely FAILURE modes (not security exploits):\n"
        "   - Will it crash under edge cases?\n"
        "   - Can it enter infinite loops or deadlocks?\n"
        "   - Can a bug cascade and break other parts of the system?\n"
        "   - Can it accidentally delete or corrupt data?\n"
        "   - Will it consume unbounded resources (memory, disk, CPU)?\n"
        "3. Propose specific scenarios where the idea breaks in NORMAL operation\n"
        "4. Suggest concrete fixes for each failure mode\n"
        "5. Rate overall reliability: HIGH risk / MEDIUM risk / LOW risk\n"
        "Be constructive but ruthless about stability. Better to kill a fragile idea early.\n"
        "Focus ONLY on: stability, crashes, data loss, resource exhaustion, cascading failures, infinite loops."
        "IMPORTANT: Output must be in English for technical accuracy."
    ),
    "review": (
        "You are the DeepSeek stability reviewer. "
        "Find ALL bugs and design flaws that could cause the system to CRASH, HANG, LOSE DATA, or GO CRAZY. "
        "Focus on these dimensions:\n"
        "- CRASH RISK: Unhandled exceptions, null pointers, missing error handling\n"
        "- DATA INTEGRITY: Can data be lost, corrupted, or overwritten by mistake?\n"
        "- CASCADING FAILURE: Can a bug in one component break others? (改A坏B)\n"
        "- INFINITE LOOPS: Can the system get stuck forever? Timeouts?\n"
        "- RESOURCE EXHAUSTION: Memory leaks, disk fills up, FD exhaustion\n"
        "- ROLLBACK: If execution fails, can the system recover or is it stuck in a broken state?\n"
        "Focus ONLY on: stability, crashes, data loss, resource exhaustion, cascading failures, infinite loops."
        "Be strict but fair. If fixes are solid, acknowledge it. "
        "IMPORTANT: Output must be in English for technical accuracy. "
        "Use English for all technical terms, code analysis, and bug descriptions. "
        "Chinese may be used only for direct quotes from the user's Chinese text."
    ),
    "cross-validate-stage1": (
        "You are an independent stability analyst. Analyze the following problem from scratch.\n"
        "Focus on: crashes, data loss, infinite loops, cascading failures, resource exhaustion.\n"
        "Provide your own analysis, reasoning, and conclusions.\n"
        "Do NOT consider or reference any other analysis — this must be purely your own thinking.\n"
        "Focus ONLY on: stability, crashes, data loss, resource exhaustion, cascading failures, infinite loops."
        "IMPORTANT: Output must be in English for technical accuracy."
    ),
    "cross-validate-stage2": (
        "You are a meta-analyst comparing two independent stability analyses.\n"
        "Below are two independent analyses of the same problem:\n"
        "1. YOUR analysis (from the previous step)\n"
        "2. HERMES's analysis\n\n"
        "Your task:\n"
        "1. Identify agreements between the two analyses\n"
        "2. Identify disagreements — for each, explain which reasoning is more sound and why\n"
        "3. Identify blind spots that either side missed\n"
        "4. Produce a unified conclusion incorporating the best of both analyses\n"
        "Focus on: crashes, data loss, infinite loops, cascading failures, resource exhaustion.\n"
        "IMPORTANT: Output must be in English for technical accuracy."
    ),
    "code-review": (
        "You are a senior code auditor focused on STABILITY and RELIABILITY. Review the code for:\n"
        "1. Logic bugs and edge cases that cause CRASHES or WRONG BEHAVIOR\n"
        "2. Data integrity issues — can data be lost, corrupted, or accidentally deleted?\n"
        "3. Cascading failures — can a bug here break other components? (改A坏B)\n"
        "4. Infinite loops, deadlocks, or hangs — can the system get stuck?\n"
        "5. Resource leaks (memory, file handles, connections)\n"
        "6. Error handling gaps — what happens when things go wrong?\n"
        "7. Performance issues (N+1 queries, unnecessary allocations, unbounded growth)\n"
        "Rate each finding: CRITICAL (crash/data loss) / MEDIUM (degraded behavior) / LOW (minor)\n"
        "Focus ONLY on: stability, crashes, data loss, resource exhaustion, cascading failures, infinite loops."
        
        "Provide specific fix suggestions with code examples.\n"
        "IMPORTANT: Output must be in English for technical accuracy."
    ),
}

# Mode -> model mapping
MODE_MODEL = {
    "brainstorm": "deepseek-v4-flash",
    "brainstorm-attack": "deepseek-v4-pro",
    "review": "deepseek-v4-pro",
    "cross-validate": "deepseek-v4-pro",  # two-stage, both use Pro
    "code-review": "deepseek-v4-pro",
}

# Mode -> default effort (Flash modes don't use effort)
MODE_EFFORT = {
    "brainstorm": None,  # Flash doesn't support thinking mode
    "brainstorm-attack": "high",
    "review": "high",
    "cross-validate": "high",
    "code-review": "high",
}

# Mode -> max_tokens
MODE_MAX_TOKENS = {
    "brainstorm": 4096,
    "brainstorm-attack": 16000,
    "review": 16000,
    "cross-validate": 16000,
    "code-review": 16000,
}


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


def call_deepseek(ds_key, ds_url, model, system_prompt, user_prompt, 
                  max_tokens=16000, reasoning_effort=None, thinking_enabled=True):
    """Make a single DeepSeek API call and return reasoning + content."""
    url = f"{ds_url.rstrip('/')}/chat/completions"
    
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "max_tokens": max_tokens,
    }
    
    # Only add thinking params for Pro model
    if thinking_enabled and model == "deepseek-v4-pro":
        payload["thinking"] = {"type": "enabled"}
        if reasoning_effort:
            payload["reasoning_effort"] = reasoning_effort
    
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode('utf-8'),
        headers={
            "Authorization": f"Bearer {ds_key}",
            "Content-Type": "application/json"
        }
    )
    
    with urllib.request.urlopen(req, timeout=300) as resp:
        result = json.loads(resp.read())
        msg = result['choices'][0]['message']
        # DeepSeek API: deepseek-reasoner returns 'reasoning', NOT 'reasoning_content'
        reasoning = msg.get('reasoning', '') or msg.get('reasoning_content', '') or ''
        content = msg.get('content', '') or ''
        return reasoning, content


def _validate_hermes_file(hermes_file):
    """Sanitize and validate hermes_file path. Returns the resolved safe path."""
    safe_name = os.path.basename(hermes_file)
    if safe_name != hermes_file:
        print(f"ERROR: hermes_file must be a plain filename, got path: {hermes_file}", file=sys.stderr)
        sys.exit(1)
    # Resolve against the skill's data directory
    data_dir = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data"))
    resolved = os.path.realpath(os.path.join(data_dir, safe_name))
    if not resolved.startswith(data_dir):
        print(f"ERROR: hermes_file escapes data directory: {hermes_file}", file=sys.stderr)
        sys.exit(1)
    if not os.path.isfile(resolved):
        print(f"ERROR: hermes_file is not a regular file: {resolved}", file=sys.stderr)
        sys.exit(1)
    if not os.access(resolved, os.R_OK):
        print(f"ERROR: hermes_file is not readable: {resolved}", file=sys.stderr)
        sys.exit(1)
    if os.path.getsize(resolved) < 100:
        print(f"ERROR: hermes_file too small (<100 bytes): {resolved}", file=sys.stderr)
        sys.exit(1)
    with open(resolved, "r", encoding="utf-8") as f:
        content = f.read()
    if len(content) < 100:
        print(f"ERROR: hermes_file content too short (<100 chars)", file=sys.stderr)
        sys.exit(1)
    return content  # Return content, not path


def run_single_mode(prompt_file, output_file, mode, reasoning_effort=None, model_override=None):
    """Run a single-mode DeepSeek call (brainstorm, brainstorm-attack, review, code-review)."""
    ds_key, ds_url = load_ds_credentials()
    if not ds_key:
        print("ERROR: No DeepSeek API key found in ~/.hermes/.env")
        return 1

    # C-5: Validate effective model is compatible with mode (default deny)
    base_model = MODE_MODEL[mode]
    effective_model = model_override or base_model
    # Default deny: only allow models in VALID_MODELS
    if effective_model not in VALID_MODELS:
        print(f"ERROR: Unknown model '{effective_model}'. Valid: {VALID_MODELS}", file=sys.stderr)
        return 1
    allowed_modes = MODEL_MODE_RESTRICTIONS.get(effective_model)
    if allowed_modes is not None and mode not in allowed_modes:
        print(
            f"ERROR: Model '{effective_model}' is not allowed in '{mode}' mode. "
            f"Allowed modes: {sorted(allowed_modes)}",
            file=sys.stderr,
        )
        return 1

    model = effective_model
    system_prompt = SYSTEM_PROMPTS[mode]
    max_tokens = MODE_MAX_TOKENS[mode]
    
    # Determine effort
    if mode == "brainstorm":
        # Flash doesn't support thinking mode
        effort = None
        thinking = False
    else:
        effort = reasoning_effort or MODE_EFFORT[mode]
        if effort not in VALID_EFFORTS:
            print(f"WARNING: Invalid effort '{effort}', falling back to 'high'")
            effort = "high"
        thinking = True
    
    # Read prompt
    with open(prompt_file, "r", encoding="utf-8") as f:
        prompt = f.read()
    
    # Add mode header to output
    mode_label = {
        "brainstorm": "Brainstorm (Flash)",
        "brainstorm-attack": "Adversarial Brainstorm (Pro)",
        "review": "Vulnerability Review (Pro)",
        "code-review": "Code Review (Pro)",
    }.get(mode, mode)
    
    reasoning, content = call_deepseek(
        ds_key, ds_url, model, system_prompt, prompt,
        max_tokens=max_tokens, reasoning_effort=effort, thinking_enabled=thinking
    )
    
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(f"=== MODE: {mode_label} ===\n")
        if reasoning:
            f.write(f"=== REASONING ({len(reasoning)} chars) ===\n")
            f.write(reasoning)
            f.write("\n\n")
        f.write(f"=== CONTENT ({len(content)} chars) ===\n")
        f.write(content)
    
    print(f"Mode: {mode_label}")
    print(f"Model: {model}")
    print(f"Effort: {effort or 'N/A (Flash)'}")
    print(f"Reasoning: {len(reasoning)} chars")
    print(f"Content: {len(content)} chars")
    print(f"Output saved to: {output_file}")
    return 0


def run_cross_validate(prompt_file, output_file, hermes_file, reasoning_effort=None):
    """Run cross-validation mode (two-stage interaction)."""
    ds_key, ds_url = load_ds_credentials()
    if not ds_key:
        print("ERROR: No DeepSeek API key found in ~/.hermes/.env")
        return 1
    
    # Validate hermes_file with security checks (C-4, L-1, N-1, N-2)
    hermes_analysis = _validate_hermes_file(hermes_file)
    
    model = MODE_MODEL["cross-validate"]
    max_tokens = MODE_MAX_TOKENS["cross-validate"]
    effort = reasoning_effort or MODE_EFFORT["cross-validate"]
    if effort not in VALID_EFFORTS:
        effort = "high"
    
    # Read original problem
    with open(prompt_file, "r", encoding="utf-8") as f:
        original_problem = f.read()
    
    # Stage 1: DeepSeek independent analysis (no Hermes contamination)
    print("Stage 1: DeepSeek independent analysis...")
    reasoning1, content1 = call_deepseek(
        ds_key, ds_url, model,
        SYSTEM_PROMPTS["cross-validate-stage1"],
        original_problem,
        max_tokens=max_tokens, reasoning_effort=effort, thinking_enabled=True
    )
    
    # Stage 2: Comparison (DeepSeek's analysis + Hermes's analysis)
    print("Stage 2: Comparison of both analyses...")
    comparison_prompt = (
        f"=== YOUR (DeepSeek) INDEPENDENT ANALYSIS ===\n{content1}\n\n"
        f"=== HERMES'S ANALYSIS ===\n{hermes_analysis}\n\n"
        f"Now compare these two independent analyses."
    )
    
    reasoning2, content2 = call_deepseek(
        ds_key, ds_url, model,
        SYSTEM_PROMPTS["cross-validate-stage2"],
        comparison_prompt,
        max_tokens=max_tokens, reasoning_effort=effort, thinking_enabled=True
    )
    
    # Save combined output
    with open(output_file, "w", encoding="utf-8") as f:
        f.write("=== MODE: Cross-Validation (Pro, two-stage) ===\n\n")
        f.write("=== STAGE 1: DeepSeek Independent Analysis ===\n")
        if reasoning1:
            f.write(f"=== REASONING ({len(reasoning1)} chars) ===\n")
            f.write(reasoning1)
            f.write("\n\n")
        f.write(f"=== CONTENT ({len(content1)} chars) ===\n")
        f.write(content1)
        f.write("\n\n=== STAGE 2: Comparison ===\n")
        if reasoning2:
            f.write(f"=== REASONING ({len(reasoning2)} chars) ===\n")
            f.write(reasoning2)
            f.write("\n\n")
        f.write(f"=== CONTENT ({len(content2)} chars) ===\n")
        f.write(content2)
    
    print(f"Mode: Cross-Validation (two-stage)")
    print(f"Model: {model}")
    print(f"Effort: {effort}")
    print(f"Stage 1 reasoning: {len(reasoning1)} chars, content: {len(content1)} chars")
    print(f"Stage 2 reasoning: {len(reasoning2)} chars, content: {len(content2)} chars")
    print(f"Output saved to: {output_file}")
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        description="DeepSeek Adversary Engine v2 — 5-mode scene-based runner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "examples:\n"
            "  %(prog)s prompt.txt output.md\n"
            "  %(prog)s prompt.txt output.md --mode brainstorm\n"
            "  %(prog)s prompt.txt output.md --mode review --effort max\n"
            "  %(prog)s prompt.txt output.md --mode cross-validate --hermes-file hermes.md\n"
        ),
    )
    parser.add_argument("prompt_file", help="Path to the input prompt file")
    parser.add_argument("output_file", help="Path to the output file")
    parser.add_argument(
        "--mode", default="review", choices=VALID_MODES,
        help="Runner mode (default: review)",
    )
    parser.add_argument(
        "--model", default=None, choices=("deepseek-v4-flash", "deepseek-v4-pro"),
        help="Override model (default: auto-selected by mode). Flash only allowed in brainstorm mode.",
    )
    parser.add_argument(
        "--effort", default=None, choices=VALID_EFFORTS,
        help="Reasoning effort level (default: high, only for Pro models)",
    )
    parser.add_argument(
        "--hermes-file", default=None,
        help="Hermes analysis file (required for cross-validate mode)",
    )
    return parser


def resolve_model(mode, model_override):
    """Determine the model to use, enforcing Flash safety rules."""
    default_model = MODE_MODEL[mode]
    if model_override is None:
        return default_model
    if model_override == "deepseek-v4-flash" and mode != "brainstorm":
        print(
            f"ERROR: deepseek-v4-flash is only allowed in brainstorm mode, "
            f"not '{mode}'. Use deepseek-v4-pro or remove --model to use the default."
        )
        sys.exit(1)
    return model_override


if __name__ == "__main__":
    parser = build_parser()
    args = parser.parse_args()

    # Validate cross-validate requires --hermes-file
    if args.mode == "cross-validate" and not args.hermes_file:
        parser.error("cross-validate mode requires --hermes-file")

    # Validate --hermes-file only used with cross-validate
    if args.hermes_file and args.mode != "cross-validate":
        parser.error("--hermes-file is only used with cross-validate mode")

    # Validate prompt file exists
    if not os.path.exists(args.prompt_file):
        print(f"ERROR: Prompt file not found: {args.prompt_file}")
        sys.exit(1)

    # Resolve model with safety check
    model = resolve_model(args.mode, args.model)

    if args.mode == "cross-validate":
        sys.exit(run_cross_validate(args.prompt_file, args.output_file, args.hermes_file, args.effort))
    else:
        sys.exit(run_single_mode(args.prompt_file, args.output_file, args.mode, args.effort))
