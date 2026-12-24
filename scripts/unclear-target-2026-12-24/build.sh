# On any Colab machine: build the eval harness against both Pivon versions.
set -e
cd /content && tar xzf /bundle.tgz
[ -x ~/.cargo/bin/cargo ] || curl -fsSL https://sh.rustup.rs | sh -s -- -y --profile minimal 2>/dev/null
source ~/.cargo/env
for arm in before after; do
  (cd $arm/pivon-evals && cargo build --release --bin eval_harness 2>&1 && cp target/release/eval_harness /content/harness-$arm) >build-$arm.log &
done
wait
tail -qn 1 build-*.log
sha256sum harness-before harness-after
tar czf /harness.tgz harness-before harness-after
