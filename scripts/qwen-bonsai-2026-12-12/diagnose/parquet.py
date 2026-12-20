import os,requests
os.chdir('/content')
import pandas as pd
u='https://huggingface.co/datasets/cais/mmlu/resolve/main/all/test-00000-of-00001.parquet'
r=requests.get(u,timeout=90)
print(r.status_code,len(r.content),r.headers.get('X-Repo-Commit'))
r.raise_for_status()
assert __import__('hashlib').sha256(r.content).hexdigest()=='74a41822ce7d3def56e1682f958469c04642a5336a5ce912fa375fdb90fb25d7'
import io,hashlib,json
df=pd.read_parquet(io.BytesIO(r.content))
print(df.shape,hashlib.sha256(r.content).hexdigest())
rows=[json.loads(group.iloc[61:63].to_json(orient='records')) for _,group in df.groupby('subject')]
assert len(rows)==57 and all(len(x)==2 for x in rows)
json.dump(rows,open('subjects.json','w'))
print('ready')
