#!/usr/bin/env python3
"""Stands in for the claude command in tests: reads the prompt, prints a transcript with a fixed answer. No network.

FAKE_BAD_FIRST=1: the first collect answer has a quote that is not in the paper, so the retry is exercised.
FAKE_MODEL: the model the transcript claims, to test that another model stops the run. FAKE_REFUSED=1: a tool call was refused.
FAKE_LIMIT=1: the plan's usage limit is reached.
FAKE_DECLINE=<text>: the model refuses every COLLECT prompt with this text (or those that start with FAKE_DECLINE_IN). FAKE_FALLBACK=1: another model then answers it.
"""
import json
import os
import re
import subprocess
import sys

args, prompt = sys.argv[1:], sys.stdin.read()
opt = lambda name: args[args.index(name) + 1] if name in args else ""
assert {"--strict-mcp-config", "--disable-slash-commands"} <= set(args) and "--setting-sources" in args and opt("--permission-mode") == "dontAsk", "isolation flags missing"
model = opt("--model")
if os.environ.get("FAKE_LIMIT"):
    print(json.dumps({"type": "system", "subtype": "init", "model": model, "tools": []}))
    print(json.dumps({"type": "result", "is_error": True, "result": "You've hit your weekly limit"}))
    raise SystemExit(1)


decline = os.environ.get("FAKE_DECLINE")
decline = bool(decline) and prompt.startswith(os.environ.get("FAKE_DECLINE_IN", "COLLECT")) and decline in prompt
if decline and not os.environ.get("FAKE_FALLBACK"):
    print(json.dumps({"type": "system", "subtype": "init", "model": model, "tools": []}))
    print(json.dumps({"type": "result", "is_error": True, "stop_reason": "refusal", "result": "API Error: can't help with this", "total_cost_usd": 0.01}))
    raise SystemExit(1)


def answer():
    if '{"collect": "..."' in prompt:
        return json.dumps({"collect": "COLLECT " + "x " * 120, "judge": "JUDGE with query_table list_files read_file " + "x " * 120,
                           "attack": "ATTACK " + "x " * 120})
    if prompt.startswith("ATTACK"):
        hit = re.search(r"the \w+ cohort", prompt)
        return json.dumps({"guesses": {}, "passages": [{"text": hit.group(0), "placeholder": "[DATASET-1]"}] if hit else []})
    if prompt.startswith("COLLECT"):
        paper = prompt.split("THE PAPER:")[1].split("Your answer below")[0]
        line = next(l for l in paper.splitlines() if "[DATASET-1]" in l).strip()
        quote = "not in the paper at all" if os.environ.get("FAKE_BAD_FIRST") and "FAILED CHECKS" not in prompt else line
        return "```yaml\n" + json.dumps({"questions": [{
            "sentence": "sleep EEG of adults", "conditions": [
                {"text": "EEG during sleep", "level": "core", "quote": quote},
                {"text": "age recorded", "level": "secondary", "quote": line}],
            "used": ["[DATASET-1]"], "evidence": [line]}]}) + "\n```"
    if prompt.startswith("JUDGE"):
        server = json.loads(opt("--mcp-config"))["mcpServers"]["dataset"]
        ask = {"name": "query_table", "arguments": {"sql": "select value from meta where field='verdict'"}}
        r = subprocess.run([server["command"], *server["args"]], env={**os.environ, **server["env"]}, capture_output=True, text=True,
                           input=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": ask}) + "\n")
        seen = json.loads(r.stdout)["result"]["content"][0]["text"]  # what the fake judge "finds"
        ask = [int(n) for n in re.findall(r"^(\d+)\. ", prompt.split("CONDITIONS:\n")[-1].split("THE DATASET")[0], re.M)]
        if "DISPUTED CONDITIONS" in prompt:
            ask = json.loads(re.search(r"DISPUTED CONDITIONS: (\[.*?\])", prompt).group(1))
            return json.dumps({"conditions": [{"condition": n, "answer": "met"} for n in ask]})
        first = {"yes": "met", "no": "not_met", "split": "met" if "opus" in model else "cant_tell"}[seen]
        return "Here it is: " + json.dumps({"conditions": [
            {"condition": n, "answer": first if n == 1 else "skipped" if first == "not_met" else "met"} for n in ask]})
    raise SystemExit("unknown prompt")


print(json.dumps({"type": "system", "subtype": "init", "model": os.environ.get("FAKE_MODEL", model),
                  "tools": [t for t in opt("--allowedTools").split(",") if t]}))
if decline:
    print(json.dumps({"type": "system", "subtype": "model_refusal_fallback", "original_model": model, "fallback_model": "other"}))
print(json.dumps({"type": "result", "is_error": False, "result": answer(), "total_cost_usd": 0.01,
                  "permission_denials": [{}] if os.environ.get("FAKE_REFUSED") else []}))
