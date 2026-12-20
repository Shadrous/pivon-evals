import os,subprocess,tarfile
os.chdir('/content')
if os.path.exists("run.log"): print("Already launched"); raise SystemExit(0)
tarfile.open('/scripts.tgz').extractall(filter='data')
for cmd,name in [('python snap.py','snap.log'),('bash run.sh','run.log')]:
 if cmd=='python snap.py' and os.path.exists('snap.log'):continue
 subprocess.Popen(['bash','-ec',cmd],stdout=open(name,'w'),stderr=subprocess.STDOUT,start_new_session=True)
print(subprocess.getoutput('tail -5 build.log; cat data.log; tail -3 tests.log'))
