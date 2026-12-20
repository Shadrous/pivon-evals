from pathlib import Path
p=Path('pivon/rust/crates/memory/src/metadata/episodic.rs')
s=p.read_text()
a=s.index('        let branch_messages = self',s.index('pub fn search_episodic_history_excluding_with_model'))
b=s.index('        if branch_messages.is_empty()',a)
s=s[:a]+'''        let thin=std::env::var_os("THIN").is_some() && leaf_message_id.is_some();
        let branch_messages=if thin {
            let conn=self.conn()?;
            let mut stmt=conn.prepare("SELECT id, session_id, parent_message_id, role, content, name, NULL,NULL,NULL,0,created_at,NULL,tool_outcome,COALESCE(scrubbed,0) FROM messages WHERE session_id=?1")?;
            let mut records=HashMap::new();
            for item in stmt.query_map(params![session_id],super::message_from_row)? {
                let msg=item?;
                records.insert(msg.id.clone(),msg);
            }
            let mut chain=Vec::new();
            let mut next=leaf_message_id.map(str::to_owned);
            let mut seen=HashSet::new();
            while let Some(key)=next {
                if !seen.insert(key.clone()) {anyhow::bail!("Cycle detected in session message lineage at '{key}'");}
                let Some(m)=records.remove(&key) else {break};
                next=m.parent_message_id.clone();
                chain.push(m);
            }
            chain.reverse();
            chain
        } else {self.get_strict_branch_messages(session_id,leaf_message_id)?};
'''+s[b:]
a=s.index('        let live_ids: HashSet<String> = {',s.index('// 5b.'))
s=s[:a]+'''        let live_ids: HashSet<String> = if thin && fused.len()<=256 {
            let conn=self.conn()?;
            let mut stmt=conn.prepare("SELECT id FROM messages WHERE session_id=?1 AND id IN (SELECT value FROM json_each(?2)) AND COALESCE(scrubbed,0)=0 AND content IS NOT NULL AND TRIM(content) != ''")?;
            let ids=serde_json::to_string(&fused.keys().collect::<Vec<_>>())?;
            let rows=stmt.query_map(params![session_id,ids],|r|r.get::<_,String>(0))?.collect::<rusqlite::Result<HashSet<_>>>()?;
            rows
        } else '''+s[a:].split(' = ',1)[1]
p.write_text(s)
