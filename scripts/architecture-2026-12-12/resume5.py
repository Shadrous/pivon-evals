from pathlib import Path
p=Path('worker.py')
s=p.read_text().replace('for id,q,g,memo in items:', '''for index,(id,q,g,memo) in enumerate(items):''').replace('  if (id,arm) in done:continue','''  if index < 5 or (index==5 and arm in ('OR','KOR','JP')[w]):continue
  if (id,arm) in done:continue''')
p.write_text(s.replace("phase+str(w)+'.jsonl'","phase+'d'+str(w)+'.jsonl'"))
