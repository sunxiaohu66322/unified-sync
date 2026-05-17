# DeepSeek v2 5-Mode Performance Benchmarks

**Date**: 2026-05-11
**Test environment**: 1号Linux, API calls to api.deepseek.com

## Mode Performance Summary

| Mode | Model | Time | Reasoning | Content | Notes |
|------|-------|------|-----------|---------|-------|
| 🧠 Brainstorm | Flash | 31s | 2465 chars | 3535 chars | No thinking mode; fast ideation |
| ⚔️ Brainstorm-Attack | Pro (high) | 89s | 3556 chars | 7709 chars | Deep adversarial challenge |
| 🛡️ Review | Pro (high) | 75s | 4790 chars | 5113 chars | Original mode, backward compatible |
| 🔍 Cross-Validate | Pro (high, 2 calls) | 248s | 6304+6184 chars | 11750+6889 chars | Two-stage: independent analysis + comparison |
| 💻 Code Review | Pro (high) | 101s | 8285 chars | 4540 chars | Attacker mindset code audit |

## Key Observations

1. **Flash is ~3x faster than Pro** for ideation tasks (31s vs 89-101s)
2. **Cross-validation is the most expensive mode** — two Pro calls, ~4min total
3. **Flash produces less content** (3.5K chars vs 5-12K for Pro modes) — appropriate for ideation
4. **Code review reasoning is the longest** (8285 chars) — Pro thinks deeply about attack vectors
5. **Cross-validate Stage 1 produces the most content** (11750 chars) — independent analysis is thorough

## Cost Considerations

- Flash: significantly cheaper per token, no reasoning tokens
- Pro (high): moderate cost, includes reasoning tokens
- Pro (max): ~60% more tokens/time than high, 2.75x reasoning depth (see deepseek-thinking-mode-benchmarks.md)
- Cross-validate: 2x Pro cost (two separate API calls)

## Runner Script Usage

```bash
# Flash brainstorm (fast, cheap)
python3 ds_review_runner.py prompt.txt output.txt brainstorm

# Pro adversarial brainstorm (deep challenge)
python3 ds_review_runner.py prompt.txt output.txt brainstorm-attack

# Pro vulnerability review (original mode)
python3 ds_review_runner.py prompt.txt output.txt review

# Pro vulnerability review with max effort
python3 ds_review_runner.py prompt.txt output.txt review max

# Cross-validation (requires Hermes analysis file)
python3 ds_review_runner.py prompt.txt output.txt cross-validate hermes_analysis.txt

# Code review
python3 ds_review_runner.py prompt.txt output.txt code-review
```

## Error Handling Verified

- Invalid mode → exit 1 with error message listing valid modes
- Missing Hermes file for cross-validate → exit 1 with helpful error
- Missing Hermes file argument for cross-validate → exit 1 with usage hint
