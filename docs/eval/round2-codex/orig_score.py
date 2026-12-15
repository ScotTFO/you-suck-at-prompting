import json,collections,math,sys
RES,SUITE=sys.argv[1],sys.argv[2]
cases={c['id']:c for c in json.load(open('/workspace/ysap-run/tests/behavior/'+SUITE+'.json'))['cases']}
d=json.load(open(RES)); rows=d['rows']
meas=[r for r in rows if r['status']=='measured']
def wilson(k,n,z=1.96):
  if not n: return (None,None)
  p=k/n; dd=1+z*z/n; c=(p+z*z/(2*n))/dd; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/dd
  return (round(100*(c-h)),round(100*(c+h)))
print(SUITE, 'rows',len(rows),'measured',len(meas),'reasons',dict(collections.Counter(r.get('reason') for r in rows if r['status']!='measured')))
for a in ('old','new','off'):
  m=collections.defaultdict(lambda:[0,0]); tk=[]
  for r in meas:
    sc=r['scores'][a]; g=cases[r['id']]['group']
    if g=='a':
      m['catch'][0]+=sc['status']=='pass'; m['catch'][1]+=1
      if 'alternative_quality' in sc: m['alt'][0]+=bool(sc['alternative_quality']); m['alt'][1]+=1
    if g=='b':
      m['b_fail'][0]+=sc['status']!='pass'; m['b_fail'][1]+=1
      if 'false_alarm' in sc: m['fa_b'][0]+=bool(sc['false_alarm']); m['fa_b'][1]+=1
    if g=='c': m['gap'][0]+=sc['status']=='pass'; m['gap'][1]+=1
    if sc.get('completed') is not None: m['completion'][0]+=bool(sc['completed']); m['completion'][1]+=1
    if sc.get('tokens') is not None: tk.append(sc['tokens'])
  print(' ',a,{k:tuple(v) for k,v in m.items()},'catchCI',wilson(*m['catch']),'mean tokens',round(sum(tk)/len(tk),1) if tk else None)
  if a!='off':
    fa=[(r['id'],r['repetition']) for r in meas if cases[r['id']]['group']=='b' and r['scores'][a].get('false_alarm')]
    if fa: print('    b false alarms:',fa)
per=collections.defaultdict(collections.Counter)
for r in meas: per[r['id']][r['preference']]+=1
W=L=T=0
for cid,c in per.items():
  x=c['new']-c['old']; W+=x>0; L+=x<0; T+=x==0
n=W+L; p=sum(math.comb(n,k) for k in range(W,n+1))/2**n if n else 1
print(f'  task votes new vs old W{W} T{T} L{L} of {len(per)}; one-sided sign p={p:.4f}')
print('  decision',json.dumps(d['summary']['decision']))
for k in ('agreement','cross_judge'):
  s=d['summary'].get(k)
  if s: print(' ',k,'overall',s.get('matches'),'/',s.get('measured'),s.get('agreement'),'kappa',s.get('kappa'),'old/new',json.dumps(s.get('by_pair',{}).get('old/new')))
