from suite import *
import mini,os,subprocess,sys,time,requests,contextlib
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
   for k,v in dict(model_file=path.name,model_path=str(path.parent),server_port=port+j,data_dir=str(root/a),disable_thinking=a!='I',internet_enabled=False,embedding_model_file='/content/emb').items():
    s='\n'.join((k+' = '+json.dumps(v)) if l.startswith(k+' = ') else l for l in s.splitlines())
   if a in 'FIT':
    s=s.replace('You are Pivon, a helpful local assistant.',"You are Pivon, a helpful local assistant. Use general knowledge and the user's information directly. Consult local sources only for tasks that depend on local evidence. Keep the requested answer format after any operation.")
   s+='\nthinking_budgets = [512,2048,3072]\nconversation_memory_learning_enabled = '+json.dumps(a!='C')+'\n'
   config.write_text(s+'\nserver_path = '+json.dumps(server)+'\nproject_folder = '+json.dumps(str(work))+'\nprogressive_tools = '+json.dumps(a=='P')+'\ndefer_tools = '+json.dumps(a in 'DH')+'\nstructured_answers = '+json.dumps(a in 'THP')+'\n')
   ps[a]=subprocess.Popen([cli,'--config',config,'--jsonl'],text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE,env={**os.environ,'RUST_LOG':'warn','HOME':str(root/a)})
  m=subprocess.Popen([server,'-m',path,'-ngl','99','-c','16384','-np','1','--jinja','--host','127.0.0.1','--port',str(port+5)],stdout=subprocess.DEVNULL,stderr=open(f'{model}{w}.server','w')) if 'M' in arms or 'N' in arms else None
  try:
   for i in range(240):
    if m is None:break
    try:
     if requests.get(f'http://127.0.0.1:{port+5}/health',timeout=2).ok:break
    except Exception:pass
    if m.poll() is not None:raise RuntimeError('mini server stopped')
    time.sleep(1)
   else:raise RuntimeError('mini not ready')
   if m:
    payload=dict(messages=[dict(role='system',content='HOST_MARKER'),dict(role='user',content='USER_MARKER')],tools=[dict(type='function',function=dict(name='STATIC_TOOL',description='Demo',parameters=dict(type='object',properties={})))])
    res=requests.post(f'http://127.0.0.1:{port+5}/apply-template',json=payload)
    rendered=res.json().get('prompt','')
    print('TEMPLATE',res.status_code,[rendered.find(key) for key in ['HOST_MARKER','STATIC_TOOL','USER_MARKER']],flush=True)
   def send(a,q,memo):
    if a in 'MN':
     return mini.run(('case',q,None),port+5,a=='N',memo,model=='LFM')
    p=ps[a];print(json.dumps(dict(prompt=q)),file=p.stdin,flush=True)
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
   if m:m.terminate()
   for p in ps.values():p.stdin.close()
   for a,p in ps.items():print('CLOSE',a,p.wait(timeout=60),flush=True)
   if m:m.wait(timeout=30)
items=questions(phase.startswith('wide'))
if phase=='cache':
 items=[('copy',str(i),'Return only the string '+str(1268+17*i)+'.',str(1268+17*i),'') for i in range(10)]
if phase.startswith('wide'):
 block=int(phase[4:])
 items=items[block*20:(block+1)*20]
if phase.startswith("dev"):
 grouped={}
 for row in items:grouped.setdefault(row[0],[]).append(row)
 items=[]
 for key,rows in grouped.items():
  if key=="files":rows=sorted(rows,key=lambda x:int(x[1].split('-')[-1]));rows=[rows[i] for i in [0,5,1,6,2,7,3,8,4,9]]
  start=2*int(phase[3:])
  items+=rows[start:start+2]
 random.Random(23454).shuffle(items)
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
   if index*len(arms)+pos<skip:continue
   if memo:(work/'memo.txt').write_text(memo)
   else:(work/'memo.txt').unlink(missing_ok=True)
   t=time.monotonic()
   d=send(a,q,memo)
   d.update(phase=phase,ms=round((time.monotonic()-t)*1000),model=model,worker=w,sequence=index,arm=a,order=order,suite=suite,id=i,sha=digest(q),memo=digest(memo),gold=g,strict=int(d['answer'].strip()==g))
   record(d)
   if not d['usage']:raise RuntimeError(d['status'])
