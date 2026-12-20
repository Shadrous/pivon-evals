set -e
cd /content
export PYTHONPATH=/content/ms:/content LITELLM_LOCAL_MODEL_COST_MAP=True
until [ -s balanced.json ] && [ -s binary.log ] && [ -d ms/minisweagent ] && [ -s emb/model_quantized.onnx ]; do sleep 3; done
python suite.py > manifest.log
echo "0f5403e609aa831d9269937380b8562cae8734d5c9a5e2488e3ffef84fad8e1c  manifest.log" |sha256sum -c -
python parquet.py > parquet.log
for log in lib.log cudart-lib.log *.gguf.log; do grep -q OK "$log"; done
source env.sh
"$server" --list-devices 2>&1 | grep CUDA0
batch() {
 local model=$1 phase=$2 arms=$3 n=$4 left=$5 right=$6
 local pids="" rc=0
 echo "$model $phase $arms $(date)"
 for ((w=0; w<n; w++)); do
  offset=$left
  if [ $w = 1 ];then offset=$right;fi
  python worker.py "$model" "$w" "$phase" "$arms" "$n" "$offset" > "$phase$model$w.log" 2>&1 &
  pids="$pids $!"
 done
 for p in $pids;do wait "$p" || rc=1;done
 [ "$rc" = 0 ] || exit 1
 echo "$model $phase done"
}
source schedule.sh
echo done
