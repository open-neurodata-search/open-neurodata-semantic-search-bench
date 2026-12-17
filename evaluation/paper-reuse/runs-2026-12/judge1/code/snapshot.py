import json, sys, time, urllib.request
URL="https://openneuro.org/crn/graphql"
Q="""query($after:String){ datasets(first:100, after:$after){ edges{ node{ id publishDate
  latestSnapshot{ tag created hexsha size summary{ modalities totalFiles } } } }
  pageInfo{ hasNextPage endCursor count } } }"""
def post(after):
    body=json.dumps({"query":Q,"variables":{"after":after}}).encode()
    for i in range(4):
        try:
            r=urllib.request.Request(URL,body,{"content-type":"application/json"})
            return json.load(urllib.request.urlopen(r,timeout=120))
        except Exception as e:
            print("retry",i,e,file=sys.stderr); time.sleep(5)
    raise SystemExit("failed")
broken=[]; t=time.time(); rows=[]; after=None; pages=0
while True:
    d=post(after); pages+=1
    for er in d.get("errors") or []: broken.append(er["message"])
    ds=d["data"]["datasets"]
    for e in ds["edges"]:
        n=(e or {}).get("node")
        if not n: continue
        s=n.get("latestSnapshot") or {}
        rows.append((n["id"],s.get("tag"),s.get("hexsha"),s.get("created"),s.get("size"),
                     ",".join((s.get("summary") or {}).get("modalities") or [])))
    if not ds["pageInfo"]["hasNextPage"]: break
    after=ds["pageInfo"]["endCursor"]
out=sys.argv[1]
with open(out,"w") as f:
    f.write("# id\ttag\thexsha\tsnapshot_created\tsize_bytes\tmodalities\n")
    for r in sorted(rows): f.write("\t".join("" if x is None else str(x) for x in r)+"\n")
open(out+".broken","w").write("\n".join(broken)+"\n")
print(f"{len(broken)} errors;", f"{len(rows)} datasets, {pages} pages, {time.time()-t:.0f}s, reported count {ds['pageInfo']['count']}")
