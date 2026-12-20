from pathlib import Path
import random
templates=[
["Read memo.txt. What is the current code for {k}? Return just the code.","Read memo.txt. What is the sum of both counts for {k}? Return only the number."],
["Lies memo.txt. Wie lautet der aktuelle Code für {k}? Antworte nur mit dem Code.","Lies memo.txt. Wie groß ist die Summe beider Anzahlen für {k}? Antworte nur mit der Zahl."],
["Lis memo.txt. Quel est le code actuel pour {k} ? Réponds uniquement par le code.","Lis memo.txt. Quelle est la somme des deux quantités pour {k} ? Réponds uniquement par le nombre."],
["memo.txt dosyasını oku. {k} için güncel kod nedir? Sadece kodu ver.","memo.txt dosyasını oku. {k} için iki sayının toplamı nedir? Yalnızca sayıyı ver."],
["memo.txt を読んで、{k} の現在のコードだけを答えてください。","memo.txt を読んで、{k} の2つの個数の合計を数字だけで答えてください。"]]
def files(root):
 for i in range(100):
  rng=random.Random(184612+i)
  j=i%5; kind=(i//5)%2
  t=rng.randrange(8)
  rows=['id,old_code,current_code,count1,count2']
  for n in range(8):
   k='T'+str(n+10)
   old,code=rng.sample(range(10000,99999),2)
   a,b=rng.sample(range(100,999),2)
   rows.append(f'{k},{old},{code},{a},{b}')
   if n==t:ans=str(a+b if kind else code);q=templates[j][kind].format(k=k)
  Path(root,'memo.txt').write_text('\n'.join(rows)+'\n')
  yield f'file{kind}-{"en de fr tr ja".split()[j]}-{i}',q,ans
