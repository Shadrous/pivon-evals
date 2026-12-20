source env.sh
export PYTHONPATH=/content
cd pivon-evals
for i in 0 1 2; do python /content/thinking.py /content/Qwen*.gguf $i > /content/t$i.jsonl 2>/content/t$i.log & done
wait
