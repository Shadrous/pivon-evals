set -e
cd /content
source env.sh
export PYTHONPATH=/content/ms:/content LITELLM_LOCAL_MODEL_COST_MAP=True
model=$1; phase=$2; mode=$3; arms=$4;lo=$5;hi=$6; suites=$7
if [[ "$phase" == iter* ]]; then arms=ABEFGHJ; fi
file=$(echo /content/$model*.gguf)
grep -q OK "$file.log"
cd pivon-evals
pids=""
workers=""
trap 'for pid in $pids; do kill "$pid" 2>/dev/null || true; done' EXIT
for w in 0 1 2; do
 if [[ "$w" = 0 ]] && [[ "$arms" == *E* || "$arms" == *J* ]]; then
 "$server" -m "$file" -ngl 99 -c 49152 -np 3 --jinja --host 127.0.0.1 --port $((19400+w)) > /content/$phase$w.server 2>&1 &
 pids="$pids $!"
 fi
 python /content/worker.py "$model" "$file" "$phase" "$mode" "$arms" "$w" "$lo" "$hi" "$suites" > /content/$phase$w.log 2>&1 &
 workers="$workers $!"
done
rc=0
for pid in $workers; do wait "$pid" || rc=1; done
exit $rc
