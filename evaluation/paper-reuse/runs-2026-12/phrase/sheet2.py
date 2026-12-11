"""Human sheet v2: the same 30 items as sheet.md (key.json), under the v2 definition of equivalent. Writes
sheet_v2.md (verdicts hidden). score_sheet.py reads the answers back."""
import json, os, yaml
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H)
RES = json.load(open(f"{H}/result.json"))["results"]; KEY = json.load(open(f"{H}/key.json"))
out = ["# Is this search the same need? (local, v2)", "",
       "For each item: answer yes if the search asks for every REQUIRED item, with the same meaning (not looser, not stricter), "
       "and asks for nothing outside both lists. OPTIONAL items may appear or not. Otherwise answer no and say which item differs.", ""]
for it in KEY:
    p, k = it["paper"], it["cell"]
    q = yaml.safe_load(open(f"{R}/rulestest3/{p}/final.yaml"))["questions"][0]
    out += [f"## {it['n']}", "", "REQUIRED:"] + [f"- {c['text']}" for c in q["conditions"] if c["level"] == "core"]
    sec = [c["text"] for c in q["conditions"] if c["level"] != "core"]
    out += (["", "OPTIONAL:"] + [f"- {s}" for s in sec] if sec else []) + ["", f"Search: {RES[p][k]['text']}", "", "Same need (yes/no): ", "Which item differs: ", ""]
open(f"{H}/sheet_v2.md", "w").write("\n".join(out))
print(len(KEY), "items")
