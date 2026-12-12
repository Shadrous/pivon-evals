set -e
for i in {1..15};do
 python3 resume.py
 [ -s schedule.sh ] || exit 0
 echo "Starting runtime $(date)"
 bash build.sh
 bash launch.sh
 errors=0
 for t in {1..450}; do
  sleep 38
  if colab download -s pivon-next /records.tgz next.tgz >download.log 2>&1 && tar tf next.tgz >/dev/null;then
   mv next.tgz records.tgz
   errors=0
   date
   tar xOf records.tgz run.log|tail -2
   if tar xOf records.tgz run.log|grep -q '^done';then
    python3 resume.py
    [ ! -s schedule.sh ] || exit 2
    colab stop -s pivon-next
    exit 0
   fi
   if tar xOf records.tgz run.log|grep -Eq 'Traceback|FAILED';then exit 3;fi
  else
   errors=$((errors+1))
   echo "download issue $errors $(date)"
   if [ "$errors" -ge 2 ];then
    colab sessions >status.log 2>&1 || continue
    if grep -q 'No active sessions found on server' status.log;then
     if [ -s records.tgz ];then mv records.tgz "records-$(date +%s).tgz";fi
     break
    fi
   fi
  fi
 done
 [ ! -e records.tgz ] || exit 4
done
