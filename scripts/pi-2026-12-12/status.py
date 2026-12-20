import subprocess,os
os.chdir('/content')
print(subprocess.getoutput('date; tail -4 build.log; tail -8 pi.log; wc -l devPi*.jsonl; tail -2 devPi0.log; ls -l *.gguf; cat *gguf.log; pgrep -af "^bash run.sh"'))
