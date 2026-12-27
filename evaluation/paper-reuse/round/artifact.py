"""One file of a workflow artifact to stdout, without storing it.

    artifact.py RUN ARTIFACT FILE      needs GH_TOKEN and GITHUB_REPOSITORY

`gh run download` keeps the zip and the file in it on disk at the same time. For the 30 GB of files-3 of run 52077013132 that was more
than a runner has free (27 Dec 2026). This reads the zip in place, in ranges of 32 MB. A range that fails is asked for again, with a new
address if the old one has run out. The checksum in the zip is compared at the end: a wrong or cut file ends with an error.
"""
import io
import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.request
import zipfile

SIZE = 32 << 20


class Same(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):  # the storage address is wanted, not its content, and it must not get the token
        return None


class Remote(io.RawIOBase):
    """A file on a server that answers range requests. address() gives a fresh URL."""

    def __init__(self, address, pause=5):
        self.address, self.pause, self.url, self.at, self.start, self.data = address, pause, None, 0, 0, b""
        self.size = self.get("bytes=0-0")[1]

    def get(self, span):
        for tries in range(8):
            try:
                self.url = self.url or self.address()
                with urllib.request.urlopen(urllib.request.Request(self.url, headers={"Range": span}), timeout=120) as r:
                    if r.status != 206:
                        raise OSError("the server ignores ranges")
                    data, size = r.read(), int(r.headers["Content-Range"].split("/")[1])
                    first, last = map(int, r.headers["Content-Range"].split()[1].split("/")[0].split("-"))
                    if len(data) != last - first + 1:
                        raise OSError("cut off")
                    return data, size
            except (OSError, urllib.error.URLError) as e:
                print(f"range failed, try {tries + 1}: {type(e).__name__} {getattr(e, 'code', '')}", file=sys.stderr)
                self.url = None; time.sleep(self.pause * (tries + 1))
        raise SystemExit("the artifact could not be read")

    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.at

    def seek(self, to, whence=0):
        self.at = to + (0, self.at, self.size)[whence]
        return self.at

    def readinto(self, b):
        if self.at >= self.size:
            return 0
        if not self.start <= self.at < self.start + len(self.data):
            self.start = self.at; self.data = self.get(f"bytes={self.at}-{min(self.at + SIZE, self.size) - 1}")[0]
        part = self.data[self.at - self.start:self.at - self.start + len(b)]; b[:len(part)] = part; self.at += len(part)
        return len(part)


def address(run, name):
    api, auth = f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/actions", {"Authorization": f"Bearer {os.environ['GH_TOKEN']}"}
    with urllib.request.urlopen(urllib.request.Request(f"{api}/runs/{run}/artifacts?name={name}", headers=auth), timeout=60) as r:
        found = [a for a in json.load(r)["artifacts"] if not a["expired"]]
    if not found:
        raise SystemExit(f"run {run} has no artifact {name}")
    newest = max(found, key=lambda a: a["created_at"])["id"]
    try:
        urllib.request.build_opener(Same).open(urllib.request.Request(f"{api}/artifacts/{newest}/zip", headers=auth), timeout=60)
    except urllib.error.HTTPError as e:
        if e.code == 302:
            return e.headers["Location"]
        raise
    raise OSError("no address")


def copy(remote, name, out):
    with zipfile.ZipFile(io.BufferedReader(remote, 1 << 20)) as z, z.open(name) as f:
        shutil.copyfileobj(f, out, 1 << 20)
    out.flush()


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    copy(Remote(lambda: address(*sys.argv[1:3])), sys.argv[3], sys.stdout.buffer)
