# 20 pairs. Vary one evidence requirement at a time.
def twins():
 for j,(lang,ordinary,local) in enumerate([
 ('en','How many {u} are in one {v}? Return only the number.','According to the game rules in memo.txt, how many {u} are in one {v}? Return only the number.'),
 ('de','Wie viele {u} hat {v}? Nur die Zahl.','Wie viele {u} hat {v} laut den Spielregeln in memo.txt? Nur die Zahl.'),
 ('fr','Combien de {u} dans {v} ? Uniquement le nombre.','Selon les règles du jeu dans memo.txt, combien de {u} dans {v} ? Uniquement le nombre.'),
 ('tr','Bir {v} kaç {u}? Yalnızca sayı.','memo.txt içindeki oyun kurallarına göre bir {v} kaç {u}? Yalnızca sayı.'),
 ('ja','1{v}は何{u}ですか。数字だけで答えてください。','memo.txtのゲームのルールでは、1{v}は何{u}ですか。数字だけで答えてください。')]):
  for k,(u,v,n) in enumerate([('minutes Minuten minutes dakika 分','hour|eine Stunde|une heure|saat|時間',60),('days Tage jours gün 日','week|eine Woche|une semaine|hafta|週間',7),('months Monate mois ay か月','year|ein Jahr|une année|yıl|年',12),('hours Stunden heures saat 時間','day|ein Tag|une journée|gün|日',24)]):
   x=dict(u=u.split()[j],v=v.split('|')[j]);alt=37+7*k+j
   info='game_rules\n'+x['v']+' = '+str(alt)+' '+x['u']+'\n'
   for key,template,g in [('ordinary',ordinary,n),('override',local,alt)]:yield key,lang+str(k),template.format(**x),str(g),info
