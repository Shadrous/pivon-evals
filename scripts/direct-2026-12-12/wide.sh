for i in {0..9}; do
 for model in Qwen LFM;do
  batch "$model" wide$i FITMN 1 0 0
 done
done
