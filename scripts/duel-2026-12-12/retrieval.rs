use anyhow::Result;
use pivon_memory::{MessageRecord, MetadataStore};
use serde_json::{json, Value};
use std::{
    collections::{HashMap, HashSet},
    fs::File,
    time::Instant,
};
fn add(s: &MetadataStore, i: usize, role: &str, text: &str, vec: Option<&[f32]>) -> Result<()> {
    let m = MessageRecord {
        id: i.to_string(),
        session_id: "s".into(),
        parent_message_id: i.checked_sub(1).map(|v| v.to_string()),
        role: role.into(),
        content: Some(text.into()),
        name: None,
        tool_call_id: None,
        tool_calls_json: None,
        sources_json: None,
        attachments_json: None,
        tool_outcome: None,
        scrubbed: false,
        token_count: text.len() / 4,
        created_at: 1000 + i as u64,
    };
    s.add_session_message(&m)?;
    s.index_episodic_turn(&m, vec.map(|v| (v, "minilm-l12-v2-int8")))
}
fn scale() -> Result<()> {
    let path = "/content/scale.db";
    let mut s = MetadataStore::open(path.as_ref())?;
    s.create_session("s", None, "s", None)?;
    let mut prev = 0;
    for n in [100, 1000, 10000, 50000] {
        let start = Instant::now();
        for i in prev..n {
            add(
                &s,
                i,
                "user",
                &format!(
                    "Warehouse dispatch number ZX{:08} has a pending inventory check.",
                    i
                ),
                None,
            )?;
        }
        prev = n;
        let insert = start.elapsed().as_millis();
        drop(s);
        s = MetadataStore::open(path.as_ref())?;
        let mut times = vec![];
        let mut found = 0;
        for i in 0..20 {
            let idx = i * (n - 1) / 19;
            let t = Instant::now();
            let hits = s.search_episodic_history_excluding(
                "s",
                Some(&(n - 1).to_string()),
                &format!("ZX{:08}", idx),
                None,
                6,
                None,
            )?;
            times.push(t.elapsed().as_micros());
            if hits
                .first()
                .is_some_and(|h| h.message_id == idx.to_string())
            {
                found += 1;
            }
        }
        println!(
            "{}",
            json!({"n":n,"insert_ms":insert,"times_us":times,"top1":found,"db_bytes":std::fs::metadata(path)?.len()})
        );
    }
    s.forget_message("0")?;
    let check = || -> Result<bool> {
        Ok(
            s.search_episodic_history_excluding("s", Some("49999"), "ZX00000000", None, 6, None)?
                .is_empty(),
        )
    };
    let before = check()?;
    let t = Instant::now();
    let rebuilt = s.rebuild_episodic_index(None, |_| None)?;
    println!(
        "{}",
        json!({"before":before,"after":check()?,"rebuilt":rebuilt,"ms":t.elapsed().as_millis()})
    );
    Ok(())
}
fn main() -> Result<()> {
    let mode = std::env::args().nth(1).unwrap();
    if mode == "scale" {
        return scale();
    }
    let embed = if mode == "hybrid" {
        Some(pivon_core::minilm::shared_embedder_at(
            "/content/emb".as_ref(),
        )?)
    } else {
        None
    };
    let mut cache: HashMap<String, Vec<f32>> = HashMap::new();
    let data: Vec<Value> = serde_json::from_reader(std::io::BufReader::new(File::open(
        "/content/long.data.json",
    )?))?;
    let shard: usize = std::env::args().nth(2).unwrap().parse()?;
    for (i, d) in data.into_iter().enumerate() {
        if i % 4 != shard {
            continue;
        }
        let start = Instant::now();
        let s = MetadataStore::open_in_memory()?;
        s.create_session("s", None, "s", None)?;
        let mut sessions = vec![];
        let mut support = HashSet::new();
        for (j, turns) in d["haystack_sessions"]
            .as_array()
            .unwrap()
            .iter()
            .enumerate()
        {
            for turn in turns.as_array().unwrap() {
                let text = turn["content"].as_str().unwrap();
                let i = sessions.len();
                if turn["has_answer"].as_bool() == Some(true) {
                    support.insert(i);
                }
                if let Some(e) = &embed {
                    if !cache.contains_key(text) {
                        cache.insert(text.to_string(), e.embed_text_sync(text)?);
                    }
                }
                add(
                    &s,
                    i,
                    turn["role"].as_str().unwrap(),
                    text,
                    cache.get(text).map(Vec::as_slice),
                )?;
                sessions.push(d["haystack_session_ids"][j].as_str().unwrap());
            }
        }
        let index = start.elapsed().as_millis();
        let query = d["question"].as_str().unwrap();
        let t = Instant::now();
        let qv = embed
            .as_ref()
            .map(|e| e.embed_text_sync(query))
            .transpose()?;
        let hits = s.search_episodic_history_excluding(
            "s",
            Some(&(sessions.len() - 1).to_string()),
            query,
            qv.as_deref(),
            6,
            None,
        )?;
        let us = t.elapsed().as_micros();
        let gold: HashSet<_> = d["answer_session_ids"]
            .as_array()
            .unwrap()
            .iter()
            .map(|v| v.as_str().unwrap())
            .collect();
        let ids: Vec<_> = hits
            .iter()
            .map(|h| h.message_id.parse::<usize>().unwrap())
            .collect();
        let ranked: Vec<_> = ids.iter().map(|i| sessions[*i]).collect();
        let got: HashSet<_> = ranked.iter().copied().collect();
        println!(
            "{}",
            json!({"id":d["question_id"],"kind":d["question_type"],"mode":mode,"messages":sessions.len(),"sessions":d["haystack_sessions"].as_array().unwrap().len(),"support":support.len(),"rank":ids.iter().position(|i|support.contains(i)).map(|i|i+1),"gold":gold.len(),"present":gold.iter().all(|x|sessions.contains(x)),"matched":gold.intersection(&got).count(),"session_rank":ranked.iter().position(|x|gold.contains(x)).map(|i|i+1),"hits":ids.len(),"index_ms":index,"search_us":us,"cache":cache.len()})
        );
    }
    Ok(())
}
