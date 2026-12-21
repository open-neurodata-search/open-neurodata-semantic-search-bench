"""One agent call: Claude Code in print mode with nothing loaded but the prompt.

Every call leaves <out>/calls/<name>.<prompt hash>.jsonl, the full transcript (stream-json). A finished call is
never repeated or overwritten: the same step run again reads it, so a stopped run goes on where it was.
Public logs get counts only: names of calls, prompts and answers stay in the output folder, which is sealed.

Environment: CLAUDE_BIN (default "claude"), MAXUSD (stop before a call once this much is spent in this process).
Claude Code logs in with CLAUDE_CODE_OAUTH_TOKEN (a Claude subscription) or, if set, ANTHROPIC_API_KEY. --bare would shut out the
subscription, so the flags below and the clean container do its work: no settings, plugins, hooks, skills, memory or CLAUDE.md.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time

LOCK = threading.Lock()
HERE = os.path.dirname(os.path.abspath(__file__))
ISOLATION = ["--setting-sources", "", "--disable-slash-commands", "--strict-mcp-config"]
LIMIT = re.compile(r"(usage|session|weekly|rate|5-hour|opus|sonnet) limit|hit your .*limit|out of .*usage", re.I)
LOOKUP_TOOLS = {f"mcp__dataset__{t}" for t in ("query_table", "list_files", "read_file")}
# Claude Code writes every prompt to the 1-hour cache, at twice the input price. Most calls are read once (a judge that
# answers from the card), so the 5-minute cache, at 1.25 times, costs less and still serves the turns of a call that
# uses the lookup tools. What the model is sent is the same.
CACHE = {"FORCE_PROMPT_CACHING_5M": "1"}


class Halt(Exception):
    """No more calls in this run. The message holds no names, so it may be printed."""


class Refused(Halt):
    """The model declined this one prompt three times. Other calls may go on."""
    def __init__(self, cost=0.0):
        super().__init__("the model refused a prompt")
        self.cost = cost


class Agent:
    def __init__(self, out, effort="medium", log=print):
        self.calls = os.path.join(out, "calls")
        os.makedirs(self.calls, exist_ok=True)
        self.effort, self.log = effort, log
        self.bin = os.environ.get("CLAUDE_BIN", "claude")
        self.max = float(os.environ.get("MAXUSD", "inf"))
        self.spent, self.made, self.reused, self.stop = 0.0, 0, 0, None
        self.lookups, self.refused = 0, 0

    def _halt(self, why):
        with LOCK:
            self.stop = self.stop or why
        raise Halt(why)

    def call(self, name, model, prompt, lookup=None, data=None):
        """The agent's final answer as text. lookup: a dataset id; the agent then has lookup.py's three tools for this
        dataset in the folder `data`. Without it the agent has no tools."""
        key = hashlib.sha256("\0".join([model, self.effort, lookup or "", prompt]).encode()).hexdigest()[:12]
        path = os.path.join(self.calls, f"{name}.{key}.jsonl")
        if os.path.exists(path):
            t = read_transcript(path)
            with LOCK:  # a call kept from an earlier attempt counts against the budget too, so a resumed run stays within it
                self.reused += 1
                self.spent += t["cost"]
            return t["result"]
        if all(declined(f"{path}.try{n}") for n in (1, 2, 3)):  # settled in an earlier attempt: not asked, or paid for, again
            raise Refused()
        with LOCK:
            stop = self.stop or (f"budget of ${self.max:.2f} reached" if self.spent >= self.max else None)
        if stop:
            self._halt(stop)
        cmd = [self.bin, "-p", *ISOLATION, "--model", model, "--effort", self.effort, "--permission-mode", "dontAsk",
               "--no-session-persistence", "--output-format", "stream-json", "--verbose",
               "--tools", ""]
        if lookup:
            server = {"command": sys.executable, "args": [f"{HERE}/lookup.py", lookup], "env": {"ROUND_DATA": os.path.abspath(data)}}
            cmd += ["--mcp-config", json.dumps({"mcpServers": {"dataset": server}}), "--allowedTools", ",".join(sorted(LOOKUP_TOOLS))]
        refusals = 0
        for attempt in range(3):
            with tempfile.TemporaryDirectory() as empty:
                try:
                    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=empty, timeout=2400,
                                       env={**os.environ, "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1", **CACHE})
                    out, err = r.stdout, r.stderr
                except subprocess.TimeoutExpired:
                    out, err = "", "timeout"
            tmp = f"{path}.try{attempt + 1}"
            open(tmp, "w").write(out)
            try:
                t = read_transcript(tmp)
            except Refused as e:
                open(tmp + ".err", "w").write(str(e))
                refusals += 1
                with LOCK:
                    self.spent += e.cost
                continue
            except ValueError as e:
                open(tmp + ".err", "w").write(f"{e}\n{err[-2000:]}")
                if LIMIT.search(str(e)):
                    self._halt("the plan's usage limit is reached: run the same step again after it resets")
                time.sleep(float(os.environ.get("RETRY_WAIT", "20")) * (attempt + 1))
                continue
            with LOCK:
                self.spent += t["cost"]
                self.made += 1
                self.lookups += t["tool_calls"]
                self.refused += t["refused"]
            if t["model"] != model or set(t["tools"]) != (LOOKUP_TOOLS if lookup else set()):
                self._halt("an agent started with another model, or not with exactly the tools it should have")
            if t["refused"]:
                self._halt("a tool call was refused: the agent could not look where it wanted to")
            os.replace(tmp, path)
            return t["result"]
        if refusals == 3:
            raise Refused()
        self._halt("a call failed three times")

    def summary(self):
        return f"{self.made} calls made, {self.reused} reused, {self.lookups} lookups, ${self.spent:.2f}" + (f"; stopped: {self.stop}" if self.stop else "")


def read_transcript(path):
    """{'result', 'cost', 'model', 'tools', 'tool_calls', 'refused'} of a finished call; ValueError if it didn't finish well.
    Refused if the model declined. Claude Code then asks another model by itself; an answer from that one is not used."""
    init, end, used, declined_by_model = None, None, 0, False
    for line in open(path):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "system" and e.get("subtype") == "init":
            init = init or e
        elif e.get("type") == "system" and str(e.get("subtype")).startswith("model_refusal"):
            declined_by_model = True
        elif e.get("type") == "result":
            end = e
        elif e.get("type") == "assistant":
            used += sum(x.get("type") == "tool_use" for x in (e.get("message") or {}).get("content") or [] if isinstance(x, dict))
    if end and (declined_by_model or end.get("stop_reason") == "refusal"):
        raise Refused(end.get("total_cost_usd") or 0.0)
    if not init or not end or end.get("is_error") or not (end.get("result") or "").strip():
        raise ValueError("no finished answer" + (f": {end.get('result')}" if end and end.get("is_error") else ""))
    return {"result": end["result"], "cost": end.get("total_cost_usd") or 0.0,
            "model": init.get("model"), "tools": init.get("tools") or [],
            "tool_calls": used, "refused": len(end.get("permission_denials") or [])}


def declined(path):
    """Whether a kept try ended in the model's refusal."""
    try:
        read_transcript(path)
    except Refused:
        return True
    except (OSError, ValueError):
        pass
    return False


def last_json(text, key):
    """The last complete JSON object in an answer that has `key`, or None."""
    dec, found, i = json.JSONDecoder(), None, text.find("{")
    while i >= 0:
        try:
            d, end = dec.raw_decode(text, i)
            if isinstance(d, dict) and key in d:
                found = d
            i = text.find("{", end)
        except ValueError:
            i = text.find("{", i + 1)
    return found
