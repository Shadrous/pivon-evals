from suite import *
import mini,os,subprocess,sys,time,requests,contextlib
w=int(sys.argv[2]);model=sys.argv[1]
path=next(Path('/content').glob(model+'*.gguf'))
server=os.environ['server']
cli=Path('/content/rust/target/debug/pivon-cli')
port=19300+3*w
out=Path(f'{model}{w}.jsonl')
def record(o):
 with out.open('a') as f:print(json.dumps(o),file=f,flush=True)
@contextlib.contextmanager
def agents():
 with tempfile.TemporaryDirectory() as root,contextlib.ExitStack() as stack:
  ps={};root=Path(root); work=root/'work';work.mkdir()
  for j,a in enumerate('BP'):
   config=root/(a+'.toml')
   s=Path('rust/config/default.toml').read_text()
   for k,v in dict(model_file=path.name,model_path=str(path.parent),server_port=port+j,data_dir=str(root/a),disable_thinking=True,internet_enabled=False,embedding_model_file='/content/emb').items():
    s='\n'.join((k+' = '+json.dumps(v)) if l.startswith(k+' = ') else l for l in s.splitlines())
   config.write_text(s+'\nserver_path = '+json.dumps(server)+'\nproject_folder = '+json.dumps(str(work))+'\nprogressive_tools = '+json.dumps(a=='P')+'\n')
   ps[a]=subprocess.Popen([cli,'--config',config,'--jsonl'],text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE,env={**os.environ,'RUST_LOG':'warn','HOME':str(root/a)})
  m=subprocess.Popen([server,'-m',path,'-ngl','99','-c','16384','-np','1','--jinja','--host','127.0.0.1','--port',str(port+2)],stdout=subprocess.DEVNULL,stderr=open(f'{model}{w}.server','w'))
  try:
   for i in range(240):
    try:
     if requests.get(f'http://127.0.0.1:{port+2}/health',timeout=2).ok:break
    except Exception:pass
    if m.poll() is not None:raise RuntimeError('mini server stopped')
    time.sleep(1)
   else:raise RuntimeError('mini not ready')
   def send(a,q,memo):
    if a=='M':
     return mini.run(('case',q,None),port+2,False,memo,model=='LFM')
    p=ps[a];print(json.dumps(dict(prompt=q)),file=p.stdin,flush=True)
    d=dict(usage=[],tools=[],denials=[],finished=[],recorded=False)
    for l in p.stdout:
     if not l.startswith('{'):continue
     e=json.loads(l)
     for key,target in [('request','usage'),('tool','tools'),('denied','denials'),('finished','finished')]:
      if key in e:d[target].append(e[key] if key!='finished' else e)
     if 'recorded' in e:d['recorded']=True
     if e.get('done'):
      d.update(answer=e.get('answer',''),status=e.get('error','Answered'),requests=len(d['usage']))
      return d
    raise RuntimeError(f'CLI {a} ended unexpectedly')
   yield send,work
  finally:
   m.terminate()
   for p in ps.values():p.stdin.close()
   for a,p in ps.items():print('CLOSE',a,p.wait(timeout=60),flush=True)
   m.wait(timeout=30)
items=questions()[w::2]
with agents() as (send,work):
 for a in 'BPM':
  d=send(a,'Say hello.','')
  print('READY',a,d['status'],len(d['usage']),flush=True)
  assert d['usage']
 for index,(suite,i,q,g,memo) in enumerate(items):
  order=random.Random(f'order-{suite}-{i}').sample('BPM',3)
  for a in order:
   if memo:(work/'memo.txt').write_text(memo)
   else:(work/'memo.txt').unlink(missing_ok=True)
   t=time.monotonic()
   d=send(a,q,memo)
   d.update(ms=round((time.monotonic()-t)*1000),model=model,worker=w,sequence=index,arm=a,order=order,suite=suite,id=i,sha=digest(q),memo=digest(memo),gold=g,strict=int(d['answer'].strip()==g))
   record(d)
   if not d['usage']:raise RuntimeError(d['status'])
