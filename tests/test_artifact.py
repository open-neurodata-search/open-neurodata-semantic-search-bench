import http.server
import io
import sys
import threading
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "evaluation/paper-reuse/round"))
import artifact  # noqa: E402


@pytest.fixture
def served(monkeypatch):
    monkeypatch.setattr(artifact, "SIZE", 1000)
    text = bytes(i * 7 % 251 for i in range(20000)); b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("a.age", text)
    state = {"zip": b.getvalue(), "asked": 0, "fail": set()}

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            state["asked"] += 1
            if state["asked"] in state["fail"]:
                self.send_response(403); self.end_headers(); return
            a, z = map(int, self.headers["Range"][6:].split("-")); part = state["zip"][a:z + 1]
            self.send_response(206); self.send_header("Content-Range", f"bytes {a}-{a + len(part) - 1}/{len(state['zip'])}"); self.send_header("Content-Length", str(len(part))); self.end_headers(); self.wfile.write(part)

        def log_message(self, *a): pass
    s = http.server.HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=s.serve_forever, daemon=True).start()
    yield text, state, lambda: f"http://127.0.0.1:{s.server_port}/"
    s.shutdown()


def test_a_file_is_read_in_ranges_and_asked_for_again(served):
    text, state, url = served; new = []; state["fail"] = {3, 4, 9}; out = io.BytesIO()
    artifact.copy(artifact.Remote(lambda: new.append(1) or url(), pause=0), "a.age", out)
    assert out.getvalue() == text and len(new) == 4 and state["asked"] > 20


def test_a_damaged_file_is_an_error(served):
    text, state, url = served; z = bytearray(state["zip"]); z[5000] ^= 1; state["zip"] = bytes(z)
    with pytest.raises(zipfile.BadZipFile):
        artifact.copy(artifact.Remote(url, pause=0), "a.age", io.BytesIO())
