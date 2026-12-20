import os,subprocess,tarfile
os.chdir('/content')
tarfile.open('/scripts.tgz').extractall(filter='data')
for cmd,name in [('python snap.py','snap.log'),('bash run.sh','run.log')]:
 subprocess.Popen(['bash','-ec',cmd],stdout=open(name,'w'),stderr=subprocess.STDOUT,start_new_session=True)
print(subprocess.getoutput('tail -5 build.log; cat data.log; tail -3 tests.log'))
