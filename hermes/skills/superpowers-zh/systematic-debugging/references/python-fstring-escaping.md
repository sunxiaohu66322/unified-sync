# Python F-String Escaping Pitfall

## The Problem

When inserting a variable containing JSON (or any text with `{...}`) into an f-string:

```python
json_example = '{"approved": true/false, "confidence": 0.0-1.0}'
prompt = f"""请以JSON格式返回：
{{json_example}}"""   # WRONG: json_example is NOT a variable reference here!
```

`{{` escapes to a literal `{` in the output — it does NOT create a variable interpolation.

**Correct:**
```python
json_example = '{"approved": true/false, "confidence": 0.0-1.0}'
prompt = f"""请以JSON格式返回：
{json_example}"""   # Correct — but RISKY (see below)
```

## The Hidden Trap: Variable Content Re-parsing

When Python evaluates `f"...{json_example}..."`, it:
1. Evaluates `json_example` → gets the string value
2. Substitutes that value into the f-string result
3. **Re-parses the result for format specifiers**

So if `json_example = '{"confidence": 0.0-1.0}'`, the final string contains `{0.0-1.0}` — and Python tries to parse `0.0-1.0` as a format specifier → `ValueError: Invalid format specifier`.

## The Fix: Double-Escape the Variable Content

```python
json_example = '{"approved": true/false, "confidence": 0.0-1.0}'
# Pre-escape braces so they survive the f-string's re-parsing pass
json_example = json_example.replace('{', '{{').replace('}', '}}')
prompt = f"""请以JSON格式返回：
{json_example}"""
# Output: 请以JSON格式返回：{{"approved": true/false, "confidence": 0.0-1.0}}
# The {{}} become literal {} when printed/displayed
```

## The Simplest Fix: Avoid f-string Interpolation Entirely

```python
json_example = '{"approved": true/false, "severity": "LOW/MID/HIGH", "issues": [...], "summary": "...", "confidence": 0.0-1.0}'
prompt = """请以JSON格式返回：
""" + json_example   # String concatenation — no re-parsing risk
```

## Rule Summary

| Goal | Method |
|------|--------|
| Literal `{` in output | Use `{{` in source |
| Literal `{{` in output | Use `{{{{` in source |
| Variable `{x}` in output | Use `{x}` in f-string |
| **Variable containing `{...}` in output** | **Pre-replace `{`→`{{` and `}`→`}}` before inserting, OR use string concat** |
| JSON example in f-string | Pre-escape braces in the JSON variable, then insert |

## Debugging This Error

**Symptom:** `ValueError: Invalid format specifier` on a line that looks like it has no format specifiers.

**Diagnosis:**
```python
# Check if the problem is in a substituted variable
print(f"Problem line has: {{ in source = {{{{ in source = literal brace")
# If the error still occurs, the brace is coming from a VARIABLE VALUE
```

**Fix order:**
1. Identify which variable contains the problematic `{...}`
2. Either pre-escape its braces (`replace('{', '{{')`)
3. Or use string concatenation instead of f-string interpolation

## Session Context

Discovered while fixing `upgrade_auditor.py`'s `build_audit_prompt()` function which embedded a JSON example in a multi-line f-string. The JSON contained `true/false`, `0.0-1.0` etc. which were being parsed as format specifiers after variable substitution.
