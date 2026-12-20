from pathlib import Path
p=Path('worker.py')
s=p.read_text().replace('for id,q,g,memo in items:', '''for index,(id,q,g,memo) in enumerate(items):''').replace(' order=rng.sample(arms,len(arms))',''' order=rng.sample(arms,len(arms))
 if phase=="confirmL" and index < (16,14,19)[w]:continue''')
p.write_text(s.replace("phase+str(w)+'.jsonl'","phase+'b'+str(w)+'.jsonl'"))
