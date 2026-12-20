source env.sh
export PYTHONPATH=/content
cd pivon-evals
for name in LFM Qwen; do
 offset=0
 if [ "$name" = Qwen ]; then offset=200; fi
 for shard in 0 1 2; do
  python /content/parallel.py /content/$name*.gguf $((18200+shard+offset)) "$shard" >/content/$name-$shard.p 2>/content/$name-$shard.err &
 done
 wait
done
