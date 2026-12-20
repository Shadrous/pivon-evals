source env.sh
export PYTHONPATH=/content LITELLM_LOCAL_MODEL_COST_MAP=True
for name in LFM Qwen; do
 export SLOTS=12
 grep -q OK "$name"*.gguf.log
 "$server" -m /content/$name*.gguf -ngl 99 -c $((16384 * SLOTS)) -np "$SLOTS" --jinja --host 127.0.0.1 --port 18132 >$name.rawserver 2>&1 &
 pid=$!
 trap 'kill "$pid" 2>/dev/null || true' EXIT
 for n in {1..80}; do curl -fs http://127.0.0.1:18132/health >/dev/null && break; sleep 1; done
 curl -fs http://127.0.0.1:18132/health
 python -u bare.py >$name.raw.m
 kill "$pid"; wait "$pid" || true
 trap - EXIT
done
