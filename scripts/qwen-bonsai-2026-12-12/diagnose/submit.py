exec(open('paired.py').read().split("with open('discordance")[0])
for model in ['LFM','Qwen']:
 c=collections.Counter();shown=0
 for (m,s,i),g in db.items():
  if m!=model:continue
  d=g['N'];p=g['I'];empty=not d['answer'].strip()
  c['empty' if empty else 'nonempty',d['status'],p['strict'],d['strict']]+=1
  if empty:
   if shown<7:print(s,i,repr(d['tools'][-2:])[:170],repr(d['gold']))
   shown+=1
 print(model,c)
