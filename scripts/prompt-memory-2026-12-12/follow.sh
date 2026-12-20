source env.sh
export PYTHONPATH=/content
cd pivon-evals
for i in 0 1 2; do python /content/follow.py /content/Qwen*.gguf $i > /content/f$i.jsonl 2>/content/f$i.log & done
wait
