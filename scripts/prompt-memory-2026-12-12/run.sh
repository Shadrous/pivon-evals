source env.sh
export PYTHONPATH=/content
cd pivon-evals
for i in 0 1 2; do python /content/run.py /content/Qwen*.gguf $i > /content/q$i.jsonl 2>/content/q$i.log & done
wait
