source env.sh
sed -i 's/session_id:String::new(),tool_calls_json/session_id:session_id.to_owned(),tool_calls_json/' pivon/rust/crates/memory/src/metadata/episodic.rs
cd pivon/rust
THIN=1 FAST_FTS=1 cargo test -p pivon-memory --lib > /content/correctedtests.log 2>&1
cd ../../pivon-evals
cargo build --locked --release -j 4 --bin probe
target/release/probe >/content/corrected.jsonl
