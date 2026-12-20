use anyhow::Result;
use pivon_memory::MetadataStore;
use serde_json::json;
use std::time::Instant;
fn main() -> Result<()> {
    let s = MetadataStore::open("/content/big.db".as_ref())?;
    for fast in [true,false,true] {
        if fast {std::env::set_var("FAST_FTS","1");} else {std::env::remove_var("FAST_FTS");}
        let t=Instant::now();
        let rebuilt=s.rebuild_episodic_index(None, |_| None)?;
        let elapsed=t.elapsed().as_millis();
        assert_eq!(rebuilt,49999);
        for i in 0usize..20 {
            let idx=1+i*49998/19;
            let hits=s.search_episodic_history_excluding("s",Some("49999"),&format!("ZX{:08}",idx),None,6,None)?;
            assert_eq!(hits[0].message_id,idx.to_string());
        }
        assert!(s.search_episodic_history_excluding("s",Some("49999"),"ZX00000000",None,6,None)?.is_empty());
        println!("{}",json!({"paired_fast":fast,"rebuilt":rebuilt,"ms":elapsed,"top1":20,"deleted_absent":true}));
    }
    Ok(())
}
