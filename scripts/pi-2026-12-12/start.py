import os,subprocess,tarfile
os.chdir('/content')
tarfile.open('/pi.tgz').extractall(filter='data')
for cmd,log in [('bash monitor.sh','monitor.log'),('python reap.py','reap.log'),('bash run.sh','pi.log')]:
 subprocess.Popen(['bash','-ec',cmd],stdout=open(log,'w'),stderr=subprocess.STDOUT,start_new_session=True)
print(subprocess.getoutput("tail -3 build.log; wc -l data.log; ls *gguf; grep offset fresh.py"))
