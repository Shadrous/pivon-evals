from pathlib import Path
p=Path('pivon/rust/crates/memory/src/metadata/episodic.rs')
s=p.read_text()
start=s.index('fn upsert_episodic_turn_tx(')
end=s.index('\nimpl MetadataStore',start)
fn=s[start:end]
a=fn.index('    tx.execute(\n        "DELETE FROM episodic_turns_fts')
b=fn.index('    tx.execute(',a+5)
fn=fn[:a]+'    if !fresh {\n'+fn[a:b]+'    }\n'+fn[b:]
fn=fn.replace('fn upsert_episodic_turn_tx(','''fn upsert_episodic_turn_tx(tx: &rusqlite::Transaction<'_>,turn:EpisodicTurnRow<'_>)->Result<()> {
    write_turn(false,tx,turn)
}
fn write_turn(fresh: bool,''')
s=s[:start]+fn+s[end:]
pos=s.index('upsert_episodic_turn_tx(',s.index('let mut inserted_count'))
s=s[:pos]+s[pos:].replace('upsert_episodic_turn_tx(', 'write_turn(std::env::var_os("FAST_FTS").is_some(),',1)
p.write_text(s)
s=Path('long.rs').read_text().split('fn main()')[0].replace('10000, 50000','10000').replace('49999','9999')
s=s.replace('    let t = Instant::now();\n    let rebuilt', '''    for fast in [false,true,true,false,false,true] {
    if fast {std::env::set_var("FAST_FTS","1");} else {std::env::remove_var("FAST_FTS");}
    let t = Instant::now();
    let rebuilt''').replace('json!({"before":before', 'json!({"fast":fast,"before":before').replace('    Ok(())\n}', '    }\n    Ok(())\n}')
Path('pivon-evals/src/bin/scale.rs').write_text(s+'fn main()->Result<()>{scale()}')
