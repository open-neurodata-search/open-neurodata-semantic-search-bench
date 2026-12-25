"""Neurobagel's public index of OpenNeuro as a local copy, so that no question of the round is sent out.

    python3 neurobagel/index.py build      runs/src/jsonld (neurobagel/openneuro-annotations at COMMIT, MIT licence) -> runs/index.json
    python3 neurobagel/index.py check      general filters, unrelated to any question: the counts here and on Neurobagel's OpenNeuro node on 25 Dec 2026 (LIVE)

search() follows Neurobagel's query code (neurobagel/api, app/api/utility.py and sparql_models.py, read 25 Dec 2026): age, sex, diagnosis and assessments have to hold in one
phenotypic session, types of scan and pipelines in one imaging session, the number of sessions counts the sessions that match, everything per participant. One such participant is enough.
The node's own list of participants is not used: on 25 Dec 2026 it stopped answering when asked for it.
"""
import json, re, sys
from pathlib import Path
O = Path(__file__).resolve().parent / "runs"; COMMIT = "116676db7114b68338c48df2d6bb804c99e8c354"
LIVE = [({"min_age": 0}, 952), ({"min_age": 60}, 123), ({"min_age": 150}, 0), ({"sex": "snomed:248152002"}, 757), ({"sex": "snomed:248153007"}, 774), ({"diagnosis": ["ncit:C94342"]}, 17), ({"image_modal": ["nidm:FlowWeighted"]}, 542),
        ({"image_modal": ["nidm:Electroencephalography"]}, 297), ({"image_modal": ["nidm:Electroencephalography", "nidm:FlowWeighted"]}, 16), ({"min_num_imaging_sessions": 2}, 305), ({"pipeline": [{"name": "np:fmriprep"}]}, 159)]
lst = lambda x: x if isinstance(x, list) else [] if x is None else [x]
idf = lambda x: x["identifier"] if isinstance(x, dict) else x


def build():
    out = {}
    for f in sorted((O / "src/jsonld").glob("*.jsonld")):
        x = json.loads(f.read_text()); S = out.setdefault(re.findall(r"ds\d{6}", f.name)[0], {})
        for s in x.get("hasSamples") or []:
            p, i = S.setdefault(s["hasLabel"], [[], []])
            for e in s.get("hasSession") or []:
                if e["schemaKey"] == "ImagingSession":
                    i.append([sorted({idf(a["hasContrastType"]) for a in lst(e.get("hasAcquisition"))}), sorted({idf(c["hasPipelineName"]) for c in lst(e.get("hasCompletedPipeline"))})])
                else: p.append([e.get("hasAge"), idf(e.get("hasSex")), sorted(map(idf, lst(e.get("hasDiagnosis")))), sorted(map(idf, lst(e.get("hasAssessment"))))])
    (O / "index.json").write_text(json.dumps({"commit": COMMIT, "datasets": out})); print(len(out), "datasets,", sum(map(len, out.values())), "participants")


def search(q, index):
    lo, hi, sex, dx, ass, mod = q.get("min_age") or None, q.get("max_age"), q.get("sex"), set(q.get("diagnosis") or []), set(q.get("assessment") or []), set(q.get("image_modal") or [])
    pipe = {p["name"] for p in q.get("pipeline") or []}; np, ni = q.get("min_num_phenotypic_sessions"), q.get("min_num_imaging_sessions")
    P, I = any(x is not None for x in (lo, hi, np)) or bool(sex or dx or ass), bool(mod or pipe) or ni is not None

    def fits(s):
        p = sum((lo is None or a is not None and a >= lo) and (hi is None or a is not None and a <= hi) and (not sex or x == sex) and dx <= set(d) and ass <= set(t) for a, x, d, t in s[0])
        i = sum(mod <= set(m) and pipe <= set(c) for m, c in s[1])
        return (not P or p >= (np or 1)) and (not I or i >= (ni or 1))
    return sorted(d for d, S in index.items() if any(map(fits, S.values())))


def check():
    X = json.loads((O / "index.json").read_text())["datasets"]
    for q, n in LIVE: print("same     " if (m := len(search(q, X))) == n else "DIFFERENT", "node", n, "here", m, json.dumps(q))


if __name__ == "__main__": {"build": build, "check": check}[sys.argv[1]]()
