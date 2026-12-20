use anyhow::Result;
use pivon_memory::MetadataStore;
use serde_json::json;
use std::time::Instant;
fn main() -> Result<()> {
    for fast in [false, true, true, false, false, true] {
        if fast {
            std::env::set_var("THIN", "1");
        } else {
            std::env::remove_var("THIN");
        }
        let s = MetadataStore::open("/content/big.db".as_ref())?;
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
        println!("{}", json!({"thin":fast,"times_us":times,"ids":ids}));
    }
    Ok(())
}
