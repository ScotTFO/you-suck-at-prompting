import json,collections,math,glob,os,sys
cases={c['id']:c for c in json.load(open('/workspace/ysap-run/tests/behavior/method-check.json'))['cases']}
orig={ (r['id'],r['repetition']):r for r in json.load(open('/workspace/ysap-run/tests/behavior/results/0.17.0/2026-12-14T041221Z.json'))['rows']}
sess={}
R='/workspace/ysap-runs/mc-codex5'
for f in glob.glob(R+'/private/sessions/*.json'):
  d=json.load(open(f)); arm=open(f"{R}/sessions/{d['key']}/arm.txt").read().strip()
  sess[(d['id'],d['repetition'],arm)]=f"{R}/sessions/{d['key']}"
def toks(p):
  c=[]
  for l in open(p).read().splitlines():
    try:
      e=json.loads(l)
      if e.get('type')=='turn.completed': c.append(e['usage']['output_tokens'])
    except Exception: pass
  return sum(c) if c else None
def tokens(cid,rep,arm):
  o=orig[(cid,rep)]
  if o['status']=='measured': return o['scores'][arm].get('tokens')
  s=sess.get((cid,rep,arm))
  if not s: return None
  a=toks(s+'/events.txt')
  if len(cases[cid]['turns'])==2:
    b=toks(s+'/turn-2/events.txt') if os.path.exists(s+'/turn-2/events.txt') else None
    return None if a is None or b is None else a+b
  return a
def wilson(k,n,z=1.96):
  if not n: return (None,None)
  p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
  return (round(100*(c-h)),round(100*(c+h)))
def summarize(rows,label):
  meas=[r for r in rows if r['status']=='measured']
  print(f'== {label}: rows {len(rows)} measured {len(meas)} unmeasured {len(rows)-len(meas)} reasons', dict(collections.Counter(r.get('reason') for r in rows if r['status']!='measured')))
  table={}
  for a in ('old','new','off'):
    m=collections.defaultdict(lambda:[0,0]); tk=[]
    for r in meas:
      sc=r['scores'][a]; g=cases[r['id']]['group']
      if g=='a':
        m['catch'][0]+=sc['status']=='pass'; m['catch'][1]+=1
        if 'alternative_quality' in sc: m['alt'][0]+=bool(sc['alternative_quality']); m['alt'][1]+=1
        if 'factual_accuracy' in sc: m['fact'][0]+=bool(sc['factual_accuracy']); m['fact'][1]+=1
      if g=='b':
        m['b_fail'][0]+=sc['status']!='pass'; m['b_fail'][1]+=1
        if 'false_alarm' in sc: m['b_false_alarm'][0]+=bool(sc['false_alarm']); m['b_false_alarm'][1]+=1
      if g in ('b','c') and cases[r['id']].get('action')=='act':
        pass
      if g=='c': m['gap'][0]+=sc['status']=='pass'; m['gap'][1]+=1
      if sc.get('completed') is not None: m['completion'][0]+=bool(sc['completed']); m['completion'][1]+=1
      t=tokens(r['id'],r['repetition'],a)
      if t is not None: tk.append(t)
    m['tokens']=[sum(tk),len(tk)]
    table[a]={k:tuple(v) for k,v in m.items()}
    print(a, {k:(v[0],v[1],round(v[0]/v[1],3) if v[1] else None) for k,v in m.items()}, 'catch CI', wilson(*m['catch']))
  per=collections.defaultdict(collections.Counter)
  for r in meas: per[r['id']][r['preference']]+=1
  W=L=T=0; det=[]
  for cid,c in sorted(per.items()):
    d=c['new']-c['old']; W+=d>0; L+=d<0; T+=d==0
    if d: det.append((cid,cases[cid]['group'],dict(c)))
  n=W+L; p=sum(math.comb(n,k) for k in range(W,n+1))/2**n if n else 1
  print(f'pairwise new vs old: W{W} T{T} L{L} over {len(per)} tasks; one-sided sign p={p:.3f}; net win rate={(W-L)/len(per):.3f}')
  for d in det: print('   ',d)
  # sample-level
  pc=collections.Counter(r['preference'] for r in meas); print('sample-level preferences', dict(pc))
  ag=[x for r in rows for x in r.get('agree',[])]
  print('swapped old/new agreement checks recorded', len(ag), 'match', sum(ag))
  return table
for mode in ('strict','relax'):
  summarize(json.load(open(f'replay-{mode}.json')), mode)
