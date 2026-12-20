source env.sh
while [ ! -f t2.jsonl ] || pgrep -x duel >/dev/null; do sleep 5; done
cd pivon-evals
target/release/probe >/content/quiet.jsonl
cd ..
python status.py
