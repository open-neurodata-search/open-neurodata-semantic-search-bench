"""One call to the outside judge: a model behind OpenAI's Responses API, with the same prompt and lookup tools as the round's judges.

Outside.call() stands in for agent.py's Agent.call(). lookup.py's three tools run here, in this process, for one dataset; the model
can ask for nothing else. Each finished call leaves <out>/calls/<name>.<hash>.jsonl: the prompt's hash, then every response and tool
result. A finished call is never paid for again. Nothing is stored at OpenAI beyond its own rules (store: false).

Environment: OPENAI_API_KEY; MAXUSD (no new request once this much is spent in this process); OUTSIDE_URL (tests).
"""
import hashlib
import json
import os
import threading
import time
import urllib.error
import urllib.request

import yaml

import lookup
from agent import Halt, Refused

HERE = os.path.dirname(os.path.abspath(__file__))
TURNS = 60


def config():
    return yaml.safe_load(open(f"{HERE}/outside.yaml"))


def tools():
    """lookup.TOOLS in the API's strict form: every argument is required, one that may be left out may be null."""
    out = []
    for t in lookup.TOOLS:
        need, props = t["inputSchema"].get("required", []), t["inputSchema"]["properties"]
        out.append({"type": "function", "name": t["name"], "description": t["description"], "strict": True, "parameters": {
            "type": "object", "properties": {k: v if k in need else {"type": ["string", "null"]} for k, v in props.items()},
            "required": list(props), "additionalProperties": False}})
    return out


def answer_tool(data, item):
    try:
        if item["name"] not in {t["name"] for t in lookup.TOOLS}:
            return "error: unknown tool"
        args = {k: v for k, v in json.loads(item["arguments"]).items() if v is not None}
        return lookup.cut(getattr(data, item["name"])(**args))
    except (TypeError, ValueError, AttributeError, OSError, EOFError) as e:
        return f"error: {type(e).__name__}"


class Outside:
    def __init__(self, out, cfg):
        self.calls, self.cfg = os.path.join(out, "calls"), cfg
        os.makedirs(self.calls, exist_ok=True)
        self.url = os.environ.get("OUTSIDE_URL") or cfg["url"]
        self.max = float(os.environ.get("MAXUSD", "inf"))
        self.lock, self.spent, self.made, self.reused, self.lookups, self.stop = threading.Lock(), 0.0, 0, 0, 0, None

    def _halt(self, why):
        with self.lock:
            self.stop = self.stop or why
        raise Halt(why)

    def cost(self, usage):
        c = self.cfg
        try:
            new, old, out = usage["input_tokens"], usage["input_tokens_details"]["cached_tokens"], usage["output_tokens"]
            wrote = usage["input_tokens_details"].get("cache_write_tokens") or 0
        except (KeyError, TypeError):
            self._halt("an answer without its token counts: the cost can't be tracked")
        usd = c["usd_per_million"]
        long = new > c["long"]["above"]
        return (((new - old - wrote) * usd["input"] + old * usd["cached"] + wrote * usd["written"]) * (c["long"]["input"] if long else 1)
                + out * usd["output"] * (c["long"]["output"] if long else 1)) / 1e6

    def _post(self, body):
        """One request. Tried again on a busy server; stops the run on a refused key or an empty account."""
        with self.lock:
            stop = self.stop or (f"budget of ${self.max:.2f} reached" if self.spent >= self.max else None)
        if stop:
            self._halt(stop)
        why = ""
        for attempt in range(6):
            req = urllib.request.Request(self.url, json.dumps(body).encode(), {
                "Content-Type": "application/json", "Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY', '')}"})
            try:
                with urllib.request.urlopen(req, timeout=900) as r:
                    return json.loads(r.read())
            except urllib.error.HTTPError as e:
                text = e.read().decode(errors="replace")
                why = f"HTTP {e.code}"
                if "insufficient_quota" in text:
                    self._halt("the OpenAI account has no credit left: run the same step again after adding some")
                if e.code not in (408, 409, 429) and e.code < 500:
                    self._halt(f"the API refused a request ({why})")
            except (OSError, ValueError) as e:
                why = type(e).__name__
            time.sleep(float(os.environ.get("RETRY_WAIT", "10")) * 2 ** attempt)
        self._halt(f"a request failed six times ({why})")

    def call(self, name, model, prompt, lookup_ds, data):
        key = hashlib.sha256("\0".join([model, self.cfg["effort"], lookup_ds, prompt]).encode()).hexdigest()[:12]
        path = os.path.join(self.calls, f"{name}.{key}.jsonl")
        if os.path.exists(path):
            end = json.loads(open(path).read().splitlines()[-1])
            with self.lock:
                self.reused += 1
                self.spent += end["cost"]
            return end["result"]
        ds, log, spent = lookup.Dataset(data, lookup_ds), [{"prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "model": model}], 0.0
        items = [{"role": "user", "content": prompt}]
        body = {"model": model, "reasoning": {"effort": self.cfg["effort"]}, "tools": tools(), "store": False,
                "include": ["reasoning.encrypted_content"]}
        for _ in range(TURNS):
            r = self._post({**body, "input": items})
            usd = self.cost(r.get("usage"))
            spent += usd
            with self.lock:
                self.spent += usd
            log.append(r)
            if r.get("status") != "completed":
                self._halt("an answer was not finished")
            out = r["output"]
            parts = [p for x in out if x["type"] == "message" for p in x["content"]]
            if any(p["type"] == "refusal" for p in parts):
                raise Refused(spent)
            asked = [x for x in out if x["type"] == "function_call"]
            if not asked:
                text = "".join(p.get("text", "") for p in parts)
                with open(path + ".tmp", "w") as f:
                    f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in [*log, {"result": text, "cost": spent}])
                os.replace(path + ".tmp", path)
                with self.lock:
                    self.made += 1
                return text
            items = items + out
            for x in asked:
                items.append({"type": "function_call_output", "call_id": x["call_id"], "output": answer_tool(ds, x)})
                log.append(items[-1])
            with self.lock:
                self.lookups += len(asked)
        self._halt(f"a judge asked for files {TURNS} times without an answer")

    def summary(self):
        return f"{self.made} calls made, {self.reused} reused, {self.lookups} lookups, ${self.spent:.2f}" + (f"; stopped: {self.stop}" if self.stop else "")
