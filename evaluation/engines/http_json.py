"""An engine with an HTTP search API that answers in JSON.

    --opt url='https://engine.example/search?q={query}&n={k}'           GET
    --opt url=https://engine.example/search --opt 'body={"query": "{query}", "top_k": "{k}"}'     POST, JSON body
    [--opt path=results] [--opt id_field=accession] [--opt 'headers={"Authorization": "Bearer ..."}']
    [--opt timeout=60] [--opt engine_name=...] [--opt engine_version=...]

The question text leaves this machine, and the service may log it. For a set whose questions are
not public yet that publishes them: the runner refuses a remote engine without --allow-remote.
Headers are not written to the manifest (they may hold a key)."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from typing import List

from . import Engine, engine
from .command import dig, ids_from


def fill(value, query: str, k: int):
    """Replace {query} and {k} in every string of a JSON-like value; a string that is exactly "{k}" becomes the number."""
    if isinstance(value, str):
        return k if value == "{k}" else value.replace("{query}", query).replace("{k}", str(k))
    if isinstance(value, dict):
        return {key: fill(v, query, k) for key, v in value.items()}
    if isinstance(value, list):
        return [fill(v, query, k) for v in value]
    return value


@engine("http-json")
class HttpJson(Engine):
    remote = True

    def __init__(self, url: str, body=None, path: str = "", id_field: str = "id", headers=None,
                 timeout: int = 60, engine_name: str = "", engine_version: str = "", **config):
        super().__init__(url=url, body=body, path=path, id_field=id_field, **config)
        self.url, self.body, self.path, self.id_field = url, body, path, id_field
        self.headers, self.timeout = dict(headers or {}), int(timeout)
        if engine_name:
            self.name = engine_name
        self.version = engine_version or "unknown"

    def search(self, query: str, k: int) -> List[str]:
        url = self.url.replace("{query}", urllib.parse.quote(query, safe="")).replace("{k}", str(k))
        headers = {"User-Agent": "search-bench-runner", "Accept": "application/json", **self.headers}
        data = None
        if self.body is not None:
            data = json.dumps(fill(self.body, query, k)).encode()
            headers["Content-Type"] = "application/json"
        with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=self.timeout) as r:
            answer = json.loads(r.read().decode())
        return ids_from(dig(answer, self.path), self.id_field)[:k]
