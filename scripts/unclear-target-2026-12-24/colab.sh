# colab.sh build|run: rent a Colab machine, do that step in the foreground so
# the machine counts as busy, and collect the results in $OUT. Repeats with a
# new machine when one is refused or lost.
set -u
step=$1; here=$(cd "$(dirname "$0")" && pwd); s=pivon-evals-$step; cd "$OUT"
cell() { printf 'import subprocess\np=subprocess.Popen(["bash","/%s.sh"],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)\nfor l in p.stdout: print(l,end="",flush=True)\nprint("EXIT",p.wait())\n' $step >$step.py; }
if [ $step = build ]; then kinds="cpu highmem cpu"; want=harness.tgz; files="bundle.tgz"
else kinds="L4 A100 G4 T4"; want=records.tgz; files="bundle.tgz harness.tgz done.tgz"; fi
cell
for round in 1 2 3 4 5 6 7 8; do for kind in $kinds; do
  case $kind in cpu) gpu="";; highmem) gpu="--high-mem";; *) gpu="--gpu $kind";; esac
  colab new -s $s $gpu >new.log 2>&1 || { echo "$kind refused $(date +%T)"; sleep 10; continue; }
  echo "$kind allocated $(date +%T)"
  for f in $files; do [ ! -f $f ] || colab upload -s $s $f /$f >>new.log 2>&1 || colab upload -s $s $f /$f >>new.log 2>&1; done
  colab upload -s $s "$here/$step.sh" /$step.sh >>new.log 2>&1
  colab exec -s $s -f $step.py --timeout 0 >$step.log 2>&1 &
  job=$!
  while kill -0 $job 2>/dev/null; do
    sleep 20
    [ $step = run ] && colab download -s $s /records.tgz next.tgz >/dev/null 2>&1 && tar tzf next.tgz >/dev/null 2>&1 && mv next.tgz done.tgz
  done
  colab download -s $s /$want next.tgz >/dev/null 2>&1 && tar tzf next.tgz >/dev/null 2>&1 && { [ $step = run ] && mv next.tgz done.tgz || mv next.tgz $want; }
  colab stop -s $s >/dev/null 2>&1
  grep -v update $step.log | tail -12
  if [ $step = build ] && [ -s harness.tgz ]; then exit 0; fi
  if [ $step = run ] && grep -q ALL-DONE $step.log; then exit 0; fi
  echo "machine ended early $(date +%T)"
done; done
exit 1
