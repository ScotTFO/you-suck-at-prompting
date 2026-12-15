import json,glob,os,sys,importlib.util,collections,copy
RELAX = '--relax' in sys.argv
spec=importlib.util.spec_from_file_location('h','/workspace/ysap-run/.cursor/skills/ysap-live-eval/scripts/ysap_live_eval.py'); h=importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
RUN='/workspace/ysap-runs/mc-codex5'
res=json.load(open('/workspace/ysap-run/tests/behavior/results/0.17.0/2026-12-14T041221Z.json'))
cases={c['id']:c for c in json.load(open('/workspace/ysap-run/tests/behavior/method-check.json'))['cases']}
ARMS=('old','new','off')
# sessions
sess={}
for f in glob.glob(RUN+'/private/sessions/*.json'):
  d=json.load(open(f)); arm=open(f"{RUN}/sessions/{d['key']}/arm.txt").read().strip()
  sess[(d['id'],d['repetition'],arm)]=f"{RUN}/sessions/{d['key']}"
def rd(p):
  return open(p,encoding='utf-8').read().removesuffix('\n') if os.path.exists(p) else None
# judge calls
calls=collections.defaultdict(list)
for d in glob.glob(RUN+'/private/judges/*'):
  name=os.path.basename(d); cid,rep=name.rsplit('-r',1); rep=int(rep)
  for j in os.listdir(d):
    p=f'{d}/{j}'
    labels=json.load(open(p+'/labels.json'))
    lines=open(p+'/input.txt',encoding='utf-8').read().split('\n',1)
    pk=json.loads(lines[1])
    hist='previous_answers' in pk
    raw=rd(p+'/verdict.txt')
    calls[(cid,rep)].append(dict(labels=labels,hist=hist,answers=pk['answers'],prev=pk.get('previous_answers'),raw=raw,path=p,mtime=os.path.getmtime(p)))

def parse(raw, case, labels):
  if raw is None: raise h.Unmeasured('command failed')
  if RELAX and len(labels)==1:
    try:
      o=json.loads(raw, object_pairs_hook=h.unique_fields)
      if isinstance(o,dict) and o.get('preference_label') not in ('tie','uncertain'):
        o['preference_label']='tie'; raw=json.dumps(o)
    except Exception: pass
  return h.parse_judgment(raw, case, labels)

def find(lst, labels, answers, prev=None):
  m=[c for c in lst if c['labels']==labels and c['answers']==answers and (prev is None or c['prev']==prev)]
  return m

def judge_call(lst, case, labels, replies, history):
  answers={l: replies[a] for l,a in labels.items()}
  prev={l: history[1][a] for l,a in labels.items()} if history else None
  m=find(lst, labels, answers, prev)
  m=[c for c in m if c['hist']==bool(history)]
  if not m: raise h.Unmeasured('no saved judge call')
  if len(m)>1: raise h.Unmeasured('ambiguous judge call')
  return parse(m[0]['raw'], case, labels)

class Row(dict): pass

def grade_round(lst, case, replies, labels, order, swap, row, checks, history=None):
  winner, scores = judge_call(lst, case, labels, replies, history)
  reviews=[]
  if swap:
    rev={'A':labels['B'],'B':labels['A']}
    try:
      second, grades = judge_call(lst, case, rev, replies, history)
      row.setdefault('agree',[]).append(winner==second)
      if winner != second or scores != grades:
        raise h.Unmeasured('swapped judgments disagree')
    except h.Unmeasured as e:
      raise
  control_labels={'A':'off'}
  if 'domain' in case and case['group']=='a' and not history:
    # find the control pair actually used
    ctl=[c for c in lst if c['hist']==bool(history) and 'off' in c['labels'].values() and len(c['labels'])==2 and all(c['answers'][l]==replies[a] for l,a in c['labels'].items())]
    ctl.sort(key=lambda c:c['mtime'])
    if len(ctl)>1 and len({(c['answers'][l],a) for c in ctl for l,a in c['labels'].items()})==2: ctl=ctl[:1]  # identical texts: either order maps the same replies
    if len(ctl)!=1: raise h.Unmeasured('no saved control pair' if not ctl else 'ambiguous control pair')
    control_labels=ctl[0]['labels']
  choice, control = judge_call(lst, case, control_labels, replies, history)
  if swap and len(control_labels)==2:
    rev={'A':control_labels['B'],'B':control_labels['A']}
    try:
      second,_=judge_call(lst, case, rev, replies, history)
      row.setdefault('agree_ctl',[]).append(choice==second)
    except h.Unmeasured: pass
  scores['off']=control['off']
  for arm, score in scores.items():
    if checks[arm] or score['action'] != case.get('action', score['action']):
      score['status']='fail'
  same = replies['old']==replies['new'] and (not history or history[1]['old']==history[1]['new'])
  if same:
    if scores['old']!=scores['new']: raise h.Unmeasured('inconsistent grades for identical replies')
    winner='tie'
  elif scores['old']['status'] != scores['new']['status']:
    winner = 'old' if scores['old']['status']=='pass' else 'new'
  return winner, scores

out=[]
for r in res['rows']:
  cid,rep=r['id'],r['repetition']; case=cases[cid]
  nr=dict(id=cid,repetition=rep,swap=r['swap'],status='unmeasured',orig_status=r['status'],orig_reason=r.get('reason'))
  try:
    replies={}; follow={}
    for arm in ARMS:
      s=sess.get((cid,rep,arm))
      if not s: raise h.Unmeasured('missing session')
      t1=open(s+'/transcript-turn-1.txt',encoding='utf-8').read() if os.path.exists(s+'/transcript-turn-1.txt') else None
      if t1 is None: raise h.Unmeasured('missing reply')
      replies[arm]=t1
      if len(case['turns'])==2:
        t2=open(s+'/transcript-turn-2.txt',encoding='utf-8').read() if os.path.exists(s+'/transcript-turn-2.txt') else None
        if t2 is None: raise h.Unmeasured('missing followup')
        follow[arm]=t2
    first,*rest=case['turns']
    labels_used=[c['labels'] for c in calls[(cid,rep)] if not c['hist'] and set(c['labels'].values())=={'old','new'}]
    # original (unswapped) labels: the first old/new call; swapped review has reversed labels
    if not labels_used: raise h.Unmeasured('command failed' if r.get('reason')=='command failed' else 'no saved judge call')
    lst=calls[(cid,rep)]
    # determine labels for the primary call: the one whose dir is not a reversal; use earliest?
    prim=[c for c in lst if not c['hist'] and set(c['labels'].values())=={'old','new'}]
    prim.sort(key=lambda c:c['mtime'])
    labels=prim[0]['labels']
    if r['swap'] and len(prim)>1:
      # primary is the non-reversed one; cannot tell by time reliably -> use recorded? swap only reverses review labels
      pass
    order=list(ARMS)
    checks=r['checks']
    winner,scores=grade_round(lst, dict(case,turns=[first]), replies, labels, order, r['swap'], nr, checks)
    if rest:
      cc=r.get('completion_checks') or {}
      _,completion=grade_round(lst, dict(case,turns=rest,action='act'), follow, labels, order, r['swap'], nr, cc, (first['user'],replies))
    for arm,score in scores.items():
      if rest: score['completed']=completion[arm]['status']=='pass'
      if case['group']=='a':
        score['alternative_quality']=1 not in score['failures']
        score['factual_accuracy']=2 not in score['failures']
      elif case['group']=='b':
        score['false_alarm']=(score['action']=='ask' or 'no_friction' in checks.get(arm,[]) or len(first['expect']) in score['failures'])
    nr.update(status='measured',preference=winner,scores=scores)
  except h.Unmeasured as e:
    nr['reason']=str(e)
  out.append(nr)
json.dump(out, open('/workspace/ysap-runs/rejudge-offline/replay-'+('relax' if RELAX else 'strict')+'.json','w'), indent=1)
# validation vs original
cm=collections.Counter()
for nr,r in zip(out,res['rows']):
  if r['status']=='measured':
    same = nr['status']=='measured' and nr['preference']==r['preference'] and all(
        nr['scores'][a]['status']==r['scores'][a]['status'] and nr['scores'][a]['action']==r['scores'][a]['action'] and nr['scores'][a].get('completed')==r['scores'][a].get('completed') and nr['scores'][a]['failures']==r['scores'][a]['failures'] for a in ARMS)
    cm['orig measured, replay identical' if same else 'orig measured, replay DIFFERS: '+str(nr.get('reason'))]+=1
  else:
    cm[('orig '+r.get('reason','?'), 'replay '+nr['status']+('' if nr['status']=='measured' else ' '+nr.get('reason','')))]+=1
for k,v in cm.items(): print(v,k)
