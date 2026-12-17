import json,re,glob,sys,os
out=[]
for base in sys.argv[1:]:
  for f in sorted(glob.glob(base+'/PMC*/review.raw')):
    t=open(f).read(); m=re.search(r'\{.*\}',t,re.S)
    try: r=json.loads(m.group(0))
    except Exception as e: print('PARSE',f,e); continue
    for run in ('run1','run2'):
      for q in r.get(run,[]):
        for k in ('invented','identifying','rule_break'):
          for x in q.get(k,[]): out.append((os.path.basename(base),f.split('/')[-2],run,k,q['sentence'],x))
for o in out: print(' | '.join(o)); print()
print(len(out))
