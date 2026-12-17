"""An engine with a command-line search: one process per question.

    --opt 'argv=["my-engine", "search", "--top", "{k}", "{query}"]'
    [--opt output=json|lines] [--opt path=results] [--opt id_field=accession] [--opt timeout=120]
    [--opt engine_name=...] [--opt engine_version=...] [--opt version_argv='["my-engine", "--version"]']

`{query}` and `{k}` are replaced inside the arguments; no shell is involved, so the question text
cannot be read as shell syntax. With output=json, stdout is a JSON list (or `path` leads to one, as
a.b.c) of ids or of objects holding `id_field`. With output=lines, one id per line."""

from __future__ import annotations

import json
import subprocess
from typing import List

from . import Engine, engine


def dig(value, path: str):
    for part in [p for p in (path or "").split(".") if p]:
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


def ids_from(items, id_field: str) -> List[str]:
    return [str(x[id_field]) if isinstance(x, dict) else str(x) for x in items]


@engine("command")
class Command(Engine):
    def __init__(self, argv, output: str = "json", path: str = "", id_field: str = "id", timeout: int = 120,
                 engine_name: str = "", engine_version: str = "", version_argv=None, **config):
        super().__init__(argv=list(argv), output=output, path=path, id_field=id_field, **config)
        self.argv, self.output, self.path, self.id_field = list(argv), output, path, id_field
        self.timeout = int(timeout)
        if engine_name:
            self.name = engine_name
        self.version = engine_version or "unknown"
        if version_argv:
            self.version = subprocess.run(list(version_argv), capture_output=True, text=True, check=True,
                                          timeout=self.timeout).stdout.strip()

    def search(self, query: str, k: int) -> List[str]:
        argv = [a.replace("{query}", query).replace("{k}", str(k)) for a in self.argv]
        out = subprocess.run(argv, capture_output=True, text=True, check=True, timeout=self.timeout).stdout
        if self.output == "lines":
            return [l.strip() for l in out.splitlines() if l.strip()][:k]
        return ids_from(dig(json.loads(out), self.path), self.id_field)[:k]
