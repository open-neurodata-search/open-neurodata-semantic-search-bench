"""Step 4, before the agent starts: download the published guidelines and turn them into plain text.

Usage: inputs.py LIST.tsv OUT_DIR
LIST.tsv: name <tab> https address, one per line. Writes OUT_DIR/<name without ending>.txt and prints, for each file, the hash of
what was downloaded and of the text. Stops if a download fails or leaves hardly any text, so that the agent never starts
with an input missing. PDF needs pdftotext (poppler-utils). The downloads are read as data only.
"""
import hashlib
import html
import io
import os
import re
import subprocess
import sys
import time
import urllib.request
import zipfile

MIN = 300  # characters; a shorter text is an error page or a failed conversion


def fetch(url):
    for wait in (5, 20, None):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "round-inputs"}), timeout=90) as r:
                return r.read()
        except OSError as e:
            if wait is None:
                sys.exit(f"{url}: {e}")
            time.sleep(wait)


def untag(s, block):
    """The text between tags, with a line break after each closing tag in `block`."""
    s = re.sub(r"(?is)<(script|style|nav|head)\b.*?</\1\s*>|<!--.*?-->", " ", s)
    s = re.sub(r"\s+", " ", s)
    s = re.sub(rf"(?i)</(?:{block})\s*>|<br\s*/?>", "\n", s)
    s = html.unescape(re.sub(r"<[^>]+>", "", s))
    return "\n".join(x for x in (re.sub(r"[ \t\xa0]+", " ", l).strip() for l in s.split("\n")) if x) + "\n"


def to_text(name, data):
    kind = name.rsplit(".", 1)[-1]
    if kind in ("md", "txt"):
        return data.decode("utf-8")
    if kind == "html":
        return untag(data.decode("utf-8", "replace"), "p|h[1-6]|li|dt|dd|td|th|tr|pre|div|ul|ol")
    if kind == "xml":
        return untag(re.sub(r"(?s)<(ref-list|front)\b.*?</\1>", " ", data.decode("utf-8")), "p|title|label|tr|td|th|caption")
    if kind == "docx":
        return untag(zipfile.ZipFile(io.BytesIO(data)).read("word/document.xml").decode("utf-8"), "w:p")
    if kind == "pdf":
        return subprocess.run(["pdftotext", "-layout", "-", "-"], input=data, capture_output=True, check=True).stdout.decode("utf-8")
    sys.exit(f"{name}: no way to turn .{kind} into text")


def main(listing, out):
    rows = [l.rstrip("\n").split("\t") for l in open(listing) if l.strip() and not l.startswith("#")]
    if not rows or any(len(r) != 2 or not re.fullmatch(r"[a-z0-9-]+\.[a-z]+", r[0]) or not r[1].startswith("https://") for r in rows):
        sys.exit(f"{listing}: every line needs a plain file name, a tab and an https address, and there must be one")
    names = [r[0].rsplit(".", 1)[0] for r in rows]
    if len(set(names)) < len(names):
        sys.exit(f"{listing}: a name appears twice")
    os.makedirs(out, exist_ok=True)
    total = 0
    for stem, (name, url) in zip(names, rows):
        data = fetch(url)
        text = to_text(name, data)
        if len(text) < MIN:
            sys.exit(f"{name}: only {len(text)} characters of text")
        with open(f"{out}/{stem}.txt", "w", encoding="utf-8") as f:
            f.write(text)
        total += len(text)
        print(f"{name}  downloaded {hashlib.sha256(data).hexdigest()}  text {hashlib.sha256(text.encode()).hexdigest()}  {url}")
    print(f"{len(rows)} files, {total} characters")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
