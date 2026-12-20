set -e
cd /content
export PYTHONPATH=/content/ms:/content LITELLM_LOCAL_MODEL_COST_MAP=True
until [ -s balanced.json ]; do sleep 3; done
python suite.py > manifest.log
echo "0f5403e609aa831d9269937380b8562cae8734d5c9a5e2488e3ffef84fad8e1c  manifest.log" | sha256sum -c -
until [ -s binary.log ] && [ -d ms/minisweagent ] && [ -s emb/model_quantized.onnx ]; do sleep 3; done
for log in lib.log cudart-lib.log *.gguf.log; do grep -q OK "$log"; done
source env.sh
"$server" --list-devices 2>&1 | grep CUDA0
for model in LFM Qwen; do
 pids=""
 for w in 0 1; do
  python worker.py "$model" "$w" > "$model$w.log" 2>&1 &
  pids="$pids $!"
 done
 rc=0
 for p in $pids;do wait "$p" || rc=1;done
 [ "$rc" = 0 ] || exit 1
 echo "$model done"
done
echo done
