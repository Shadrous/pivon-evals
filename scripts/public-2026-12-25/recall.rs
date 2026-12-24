//! Whether recall shows the answer: recall <longmemeval_s_cleaned.json> <shard> <shards>
//!
//! Copy to `src/bin/recall.rs` to build. For each LongMemEval-S question whose
//! answer stands word for word in a turn, this searches the whole history as
//! `recall_history` does and prints: question id, type, whether a turn with
//! the evidence was returned, whether the returned text contains the answer.
use anyhow::Result;
use pivon_memory::{MessageRecord, MetadataStore};
use serde_json::Value;
use std::collections::HashSet;

fn main() -> Result<()> {
    let args: Vec<String> = std::env::args().collect();
    let data: Vec<Value> =
        serde_json::from_reader(std::io::BufReader::new(std::fs::File::open(&args[1])?))?;
    let (shard, shards): (usize, usize) = (args[2].parse()?, args[3].parse()?);
    for (index, item) in data.iter().enumerate() {
        let answer = match &item["answer"] {
            Value::String(text) => text.trim().trim_end_matches('.').to_lowercase(),
            other => other.to_string(),
        };
        if index % shards != shard || answer.is_empty() {
            continue;
        }
        let turns: Vec<&Value> = item["haystack_sessions"]
            .as_array()
            .unwrap()
            .iter()
            .flat_map(|session| session.as_array().unwrap())
            .collect();
        let text = |turn: &Value| turn["content"].as_str().unwrap_or_default().to_string();
        let literal = turns.iter().any(|turn| {
            turn["has_answer"] == true && text(turn).to_lowercase().contains(&answer)
        });
        if !literal {
            continue;
        }
        let store = MetadataStore::open_in_memory()?;
        store.create_session("s", None, "s", None)?;
        let mut support = HashSet::new();
        for (i, turn) in turns.iter().enumerate() {
            if turn["has_answer"] == true {
                support.insert(i.to_string());
            }
            let message = MessageRecord {
                id: i.to_string(),
                session_id: "s".into(),
                parent_message_id: i.checked_sub(1).map(|v| v.to_string()),
                role: turn["role"].as_str().unwrap().into(),
                content: Some(text(turn)),
                name: None,
                tool_call_id: None,
                tool_calls_json: None,
                sources_json: None,
                attachments_json: None,
                tool_outcome: None,
                scrubbed: false,
                token_count: text(turn).len() / 4,
                created_at: 1000 + i as u64,
            };
            store.add_session_message(&message)?;
            store.index_episodic_turn(&message, None)?;
        }
        let last = (turns.len() - 1).to_string();
        let hits = store.search_episodic_history_excluding(
            "s",
            Some(&last),
            item["question"].as_str().unwrap(),
            None,
            6,
            None,
        )?;
        let found = hits.iter().any(|hit| support.contains(&hit.message_id));
        let shown = hits
            .iter()
            .any(|hit| hit.excerpt.to_lowercase().contains(&answer));
        println!(
            "{},{},{found},{shown}",
            item["question_id"].as_str().unwrap(),
            item["question_type"].as_str().unwrap()
        );
    }
    Ok(())
}
