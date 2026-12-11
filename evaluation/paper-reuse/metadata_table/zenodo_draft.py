"""Uploads the files of a cards release to a new Zenodo draft. It never publishes:
a person checks the draft and presses Publish.

Usage: ZENODO_TOKEN=... zenodo_draft.py TITLE DESCRIPTION FILE...
Prints the draft's web address.
"""
import json, os, sys, urllib.request

API = "https://zenodo.org/api/deposit/depositions"
HEADERS = {"Authorization": "Bearer " + os.environ["ZENODO_TOKEN"],
           "User-Agent": "open-neurodata-semantic-search-bench/cards"}  # Zenodo refuses clients with no name


def call(method, url, body=None, headers=None, length=None):
    h = dict(HEADERS, **(headers or {}))
    if length is not None:
        h["Content-Length"] = str(length)
    req = urllib.request.Request(url, data=body, method=method, headers=h)
    with urllib.request.urlopen(req, timeout=3600) as r:
        return json.load(r)


title, description, files = sys.argv[1], sys.argv[2], sys.argv[3:]
dep = call("POST", API, b"{}", {"Content-Type": "application/json"})
call("PUT", f"{API}/{dep['id']}", json.dumps({"metadata": {
    "title": title,
    "upload_type": "dataset",
    "description": description,
    "creators": [{"name": "open-neurodata-search"}],
}}).encode(), {"Content-Type": "application/json"})
for path in files:
    with open(path, "rb") as fh:
        r = call("PUT", f"{dep['links']['bucket']}/{os.path.basename(path)}", fh,
                 {"Content-Type": "application/octet-stream"}, os.path.getsize(path))
    print("uploaded", os.path.basename(path), r.get("checksum"), file=sys.stderr)
print(dep["links"]["html"])
