source env.sh
export PYTHONPATH=/content
cd pivon-evals
for i in 0 1 2; do python /content/held.py /content/Qwen*.gguf $i > /content/h$i.jsonl 2>/content/h$i.log & done
wait
