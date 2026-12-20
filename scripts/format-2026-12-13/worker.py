from fileset import files
from pathlib import Path
import tempfile,hashlib,random,json
def digest(t):return hashlib.sha256(t.encode()).hexdigest()
import os,subprocess,sys,time,requests,contextlib
w=int(sys.argv[2]);model=sys.argv[1];phase=sys.argv[3];arms=sys.argv[4];nw=int(sys.argv[5]);skip=int(sys.argv[6])
path=next(Path('/content').glob(model+'*.gguf'))
server=os.environ['server']
cli=Path('/content/rust/target/debug/pivon-cli')
port=19300+6*w
out=Path(f'{phase}{model}{w}.jsonl')
def record(o):
 with out.open('a') as f:print(json.dumps(o),file=f,flush=True)
@contextlib.contextmanager
def agents():
 with tempfile.TemporaryDirectory() as root,contextlib.ExitStack() as stack:
  ps={};root=Path(root); work=root/'work';work.mkdir()
  for j,a in enumerate(arms.replace('M','').replace('N','')):
   config=root/(a+'.toml')
   s=Path('rust/config/default.toml').read_text()
   for k,v in dict(model_file=path.name,model_path=str(path.parent),server_port=port+j,data_dir=str(root/a),disable_thinking=False,internet_enabled=False,embedding_model_file='/content/emb').items():
    s='\n'.join((k+' = '+json.dumps(v)) if l.startswith(k+' = ') else l for l in s.splitlines())
   s+='\nthinking_budgets = [512,2048,3072]\nconversation_memory_learning_enabled = '+json.dumps(a!='C')+'\n'
   config.write_text(s+'\nserver_path = '+json.dumps(server)+'\nproject_folder = '+json.dumps(str(work))+'\nprogressive_tools = '+json.dumps(a=='P')+'\ndefer_tools = '+json.dumps(a in 'DH')+'\nstructured_answers = '+json.dumps(a in 'THP')+'\n')
   cli=Path('/content/before-cli' if a=='B' else '/content/source-cli')
   ps[a]=subprocess.Popen([cli,'--config',config,'--jsonl'],text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE,env={**os.environ,'RUST_LOG':'warn','HOME':str(root/a)})
  try:
   def send(a,q,memo):
    p=ps[a];print(json.dumps(dict(prompt=q,answer_only=a=='A')),file=p.stdin,flush=True)
    d=dict(usage=[],tools=[],denials=[],finished=[],recorded=False)
    for l in p.stdout:
     if not l.startswith('{'):continue
     e=json.loads(l)
     if 'request' in e:e['request']['start_ms']=e['request_start_ms']
     for key,target in [('request','usage'),('tool','tools'),('denied','denials'),('finished','finished')]:
      if key in e:d[target].append(e[key] if key!='finished' else e)
     if 'recorded' in e:d['recorded']=True
     if e.get('done'):
      d.update(answer=e.get('answer',''),status=e.get('error','Answered'),requests=len(d['usage']))
      return d
    raise RuntimeError(f'CLI {a} ended unexpectedly')
   yield send,work
  finally:

   for p in ps.values():p.stdin.close()
   for a,p in ps.items():print('CLOSE',a,p.wait(timeout=60),flush=True)

items=[]
with tempfile.TemporaryDirectory() as root:
 for i,(k,q,g) in enumerate(files(Path(root))):
  if i in [24,34,44,54,28] or 60<=i<80:
   items.append(('repeat' if i<60 else 'fresh',k,q,g,(Path(root)/'memo.txt').read_text()))
  if i in [80,81]:
   text=(Path(root)/'memo.txt').read_text()
   items.append(('prose',str(i),'Read memo.txt. Explain in two sentences how the old and current codes differ for T10. Include both values.',text.splitlines()[1].split(',')[1:3],text))
  if i==82:
   items.append(('missing',str(i),'Read memo.txt. Give only the current code for T99 if listed. Otherwise explain what is missing.',None,(Path(root)/'memo.txt').read_text()))
random.Random(1213).shuffle(items)
items=items[w::nw]
if skip>=len(items)*len(arms):sys.exit(0)
with agents() as (send,work):
 for a in arms:
  d=send(a,'Say hello.','')
  print('READY',a,d['status'],len(d['usage']),flush=True)
  assert d['usage']
 for index,(suite,i,q,g,memo) in enumerate(items):
  order=random.Random(f'order-{suite}-{i}').sample(arms,len(arms))
  for pos,a in enumerate(order):
   if a=='A' and memo:continue
   if skip:skip-=1;continue
   if memo:(work/'memo.txt').write_text(memo)
   else:(work/'memo.txt').unlink(missing_ok=True)
   t=time.monotonic()
   d=send(a,q,memo)
   d.update(phase=phase,ms=round((time.monotonic()-t)*1000),model=model,worker=w,sequence=index,arm=a,order=order,suite=suite,id=i,sha=digest(q),memo=digest(memo),gold=g,strict=int(d['answer'].strip()==g) if isinstance(g,str) else None)
   record(d)
   if not d['usage']:raise RuntimeError(d['status'])
