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
    Ok(())
}
fn scale() -> Result<()> {
    let path = "/content/product.db";
    let mut s = MetadataStore::open(path.as_ref())?;
    s.create_session("s", None, "s", None)?;
    let mut prev = 0;
    for n in [50000] {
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
        let started=Instant::now();
        let first=s.rebuild_episodic_index(None, |_| None)?;
        println!("{}",json!({"first":first,"elapsed_ms":started.elapsed().as_millis()}));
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
fn main()->Result<()>{scale()?;for _ in 0..3 {
        let s = MetadataStore::open("/content/product.db".as_ref())?;
        let mut times = vec![];
        let mut ids = vec![];
        for i in 0usize..20 {
            let idx = 1 + i * 49998 / 19;
            let t = Instant::now();
            let hits = s.search_episodic_history_excluding(
                "s",
                Some("49999"),
                &format!("ZX{:08}", idx),
                None,
                6,
                None,
            )?;
            times.push(t.elapsed().as_micros());
            assert_eq!(hits[0].message_id, idx.to_string());
            ids.push(hits[0].message_id.clone());
        }
        assert!(s
            .search_episodic_history_excluding("s", Some("49999"), "ZX00000000", None, 6, None)?
            .is_empty());
        println!("{}", json!({"times_us":times,"ids":ids}));
}
Ok(())}