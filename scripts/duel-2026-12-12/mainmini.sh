source env.sh
export PYTHONPATH=/content/ms:/content LITELLM_LOCAL_MODEL_COST_MAP=True
for name in LFM Qwen; do
 export SLOTS=24
 grep -q OK "$name"*.gguf.log
 "$server" -m /content/$name*.gguf -ngl 99 -c $((16384 * SLOTS)) -np "$SLOTS" --jinja --host 127.0.0.1 --port 18102 >$name.server 2>&1 &
 pid=$!
 trap 'kill "$pid" 2>/dev/null || true' EXIT
 for n in {1..80}; do curl -fs http://127.0.0.1:18102/health >/dev/null && break; sleep 1; done
 curl -fs http://127.0.0.1:18102/health
 python -u mainmini.py >$name.m
 kill "$pid"; wait "$pid" || true
 trap - EXIT
done
