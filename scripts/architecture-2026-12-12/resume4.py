from pathlib import Path
p=Path('worker.py')
s=p.read_text().replace('for id,q,g,memo in items:', '''for index,(id,q,g,memo) in enumerate(items):''').replace('  if (id,arm) in done:continue','''  if phase=="confirmL" and index < ((39 if arm=="K" else 38),60,60)[w]:continue
  if (id,arm) in done:continue''')
p.write_text(s.replace("phase+str(w)+'.jsonl'","phase+'c'+str(w)+'.jsonl'"))
