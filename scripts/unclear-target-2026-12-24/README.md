# Asking which item to delete

Compares two Pivon versions on Colab with LFM3 1.7B and Qwen3.5 4B. It needs a signed-in `colab` CLI and rents paid machines.

```sh
export OUT=<new empty directory>
bash pack.sh <before commit>   # run from the pivon-evals root; "after" is the ../pivon working tree
bash colab.sh build            # compiles both versions on a CPU machine
bash colab.sh run              # runs hard, harness_v2 and cases on a GPU machine
tar xzf $OUT/done.tgz -C $OUT && python3 compare.py $OUT/out/<model>
```

`colab.sh run` saves each finished report locally. If the machine is lost, it rents another and continues. [Results](../../reports/evals/README.md#december-24-evidence-asking-which-item-to-delete)
