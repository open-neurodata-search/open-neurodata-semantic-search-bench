"""One agent call: Claude Code in print mode with nothing loaded but the prompt.

Every call leaves <out>/calls/<name>.<prompt hash>.jsonl, the full transcript (stream-json). A finished call is
never repeated or overwritten: the same step run again reads it, so a stopped run goes on where it was.
Public logs get counts only: names of calls, prompts and answers stay in the output folder, which is sealed.

Environment: CLAUDE_BIN (default "claude"), MAXUSD (stop before a call once this much is spent in this process).
LOCAL_TEST=1 leaves out --bare, so a test on a developer's computer can use a Claude plan instead of an API key. The
workflows never set it.
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import threading
import time

LOCK = threading.Lock()
HERE = os.path.dirname(os.path.abspath(__file__))
LOOKUP_TOOLS = {f"mcp__dataset__{t}" for t in ("query_table", "list_files", "read_file")}


class Halt(Exception):
    """No more calls in this run. The message holds no names, so it may be printed."""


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
            with LOCK:
                self.reused += 1
            return read_transcript(path)["result"]
        with LOCK:
            stop = self.stop or (f"budget of ${self.max:.2f} reached" if self.spent >= self.max else None)
        if stop:
            self._halt(stop)
        bare = [] if os.environ.get("LOCAL_TEST") == "1" else ["--bare"]
        cmd = [self.bin, "-p", *bare, "--model", model, "--effort", self.effort, "--permission-mode", "dontAsk",
               "--no-session-persistence", "--strict-mcp-config", "--output-format", "stream-json", "--verbose",
               "--tools", ""]
        if lookup:
            server = {"command": sys.executable, "args": [f"{HERE}/lookup.py", lookup], "env": {"ROUND_DATA": os.path.abspath(data)}}
            cmd += ["--mcp-config", json.dumps({"mcpServers": {"dataset": server}}), "--allowedTools", ",".join(sorted(LOOKUP_TOOLS))]
        for attempt in range(3):
            with tempfile.TemporaryDirectory() as empty:
                try:
                    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=empty, timeout=2400)
                    out, err = r.stdout, r.stderr
                except subprocess.TimeoutExpired:
                    out, err = "", "timeout"
            tmp = f"{path}.try{attempt + 1}"
            open(tmp, "w").write(out)
            try:
                t = read_transcript(tmp)
            except ValueError as e:
                open(tmp + ".err", "w").write(f"{e}\n{err[-2000:]}")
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
        self._halt("a call failed three times")

    def summary(self):
        return f"{self.made} calls made, {self.reused} reused, {self.lookups} lookups, ${self.spent:.2f}" + (f"; stopped: {self.stop}" if self.stop else "")


def read_transcript(path):
    """{'result', 'cost', 'model', 'tools', 'tool_calls', 'refused'} of a finished call; ValueError if it didn't finish well."""
    init, end, used = None, None, 0
    for line in open(path):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "system" and e.get("subtype") == "init":
            init = init or e
        elif e.get("type") == "result":
            end = e
        elif e.get("type") == "assistant":
            used += sum(x.get("type") == "tool_use" for x in (e.get("message") or {}).get("content") or [] if isinstance(x, dict))
    if not init or not end or end.get("is_error") or not (end.get("result") or "").strip():
        raise ValueError("no finished answer")
    return {"result": end["result"], "cost": end.get("total_cost_usd") or 0.0,
            "model": init.get("model"), "tools": init.get("tools") or [],
            "tool_calls": used, "refused": len(end.get("permission_denials") or [])}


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
