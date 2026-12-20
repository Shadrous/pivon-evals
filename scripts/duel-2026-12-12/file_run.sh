source env.sh
export PYTHONPATH=/content/ms:/content LITELLM_LOCAL_MODEL_COST_MAP=True
cd pivon-evals
for name in LFM Qwen; do
 python /content/file_runner.py /content/$name*.gguf > /content/$name.files.p
 "$server" -m /content/$name*.gguf -ngl 99 -c 16384 -np 1 --jinja --host 127.0.0.1 --port 18301 >/content/$name.file_server 2>&1 &
 pid=$!
 trap 'kill "$pid" 2>/dev/null || true' EXIT
 for n in {1..80}; do curl -fs http://127.0.0.1:18301/health >/dev/null && break; sleep 1; done
 curl -fs http://127.0.0.1:18301/health
 python -u /content/file_runner.py mini >/content/$name.files.m
 kill "$pid"; wait "$pid" || true
 trap - EXIT
done
