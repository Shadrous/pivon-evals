from pathlib import Path
s=Path('long.rs').read_text().split('fn main()')[0]
s=s.replace('/content/scale.db','/content/big.db').replace('100, 1000, 10000, 50000','50000')
s=s.replace('s.index_episodic_turn(&m, vec.map(|v| (v, "minilm-l12-v2-int8")))','Ok(())')
s=s.replace('        let mut times', '''        let started=Instant::now();
        let first=s.rebuild_episodic_index(None, |_| None)?;
        println!("{}",json!({"first":first,"elapsed_ms":started.elapsed().as_millis()}));
        let mut times''')
Path('pivon-evals/src/bin/big.rs').write_text(s+'fn main()->Result<()>{scale()}')
