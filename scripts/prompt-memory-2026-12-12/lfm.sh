source env.sh
export PYTHONPATH=/content
cd pivon-evals
for i in 0 1 2; do python /content/lfm.py /content/LFM*.gguf $i > /content/l$i.jsonl 2>/content/l$i.log & done
wait
