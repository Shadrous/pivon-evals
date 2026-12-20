from pathlib import Path
p=Path('pivon/rust/crates/memory/src/metadata/episodic.rs')
s=p.read_text()
a=s.index('        let branch_messages=if thin')
b=s.index('        if branch_messages.is_empty()',a)
s=s[:a]+'''        let branch_messages=if thin {
            let conn=self.conn()?;
            let mut stmt=conn.prepare("SELECT id,parent_message_id,role,content,created_at,name,tool_outcome,COALESCE(scrubbed,0) FROM messages WHERE session_id=?1")?;
            let mut rows=stmt.query(params![session_id])?;
            let mut records=Vec::new();
            while let Some(r)=rows.next()? {
                let outcome:Option<String>=r.get(6)?;
                records.push(MessageRecord {
                    id:r.get(0)?,parent_message_id:r.get(1)?,role:r.get(2)?,content:r.get(3)?,created_at:r.get::<_,i64>(4)? as u64,
                    name:r.get(5)?,tool_outcome:ToolOutcomeStatus::from_db_str(outcome.as_deref()),scrubbed:r.get::<_,i64>(7)?!=0,
                    session_id:String::new(),tool_calls_json:None,tool_call_id:None,attachments_json:None,sources_json:None,token_count:0
                });
            }
            let positions:HashMap<&str,usize>=records.iter().enumerate().map(|(i,r)|(r.id.as_str(),i)).collect();
            let mut next=leaf_message_id;
            let mut mark=vec![0usize;records.len()];
            let mut depth=0;
            while let Some(key)=next {
                let Some(&i)=positions.get(key) else {break};
                if mark[i]!=0 {anyhow::bail!("Cycle detected in session message lineage at '{key}'");}
                depth+=1;
                mark[i]=depth;
                next=records[i].parent_message_id.as_deref();
            }
            drop(positions);
            let mut result:Vec<_>=records.into_iter().zip(mark).filter(|(_,n)|*n>0).collect();
            result.sort_unstable_by_key(|(_,n)|std::cmp::Reverse(*n));
            result.into_iter().map(|(r,_)|r).collect()
        } else {self.get_strict_branch_messages(session_id,leaf_message_id)?};
'''+s[b:]
a=s.index('        let mut lineage_index:',a)
b=s.index('        hits.sort_by(',a)
v=s[a:b].replace('HashMap<String, usize> = HashMap::new()', 'HashMap<&str, usize> = HashMap::with_capacity(branch_messages.len())').replace('HashMap<String, &MessageRecord> = HashMap::new()','HashMap<&str, &MessageRecord> = HashMap::with_capacity(branch_messages.len())').replace('insert(msg.id.clone(),','insert(msg.id.as_str(),').replace('lineage_index.contains_key(&mid)','lineage_index.contains_key(mid.as_str())').replace('lineage_index.get(&mid)','lineage_index.get(mid.as_str())').replace('msg_lookup.get(&mid)','msg_lookup.get(mid.as_str())').replace('msg_lookup.get(mid)','msg_lookup.get(mid.as_str())').replace('existing_lex.contains(mid)','existing_lex.contains(*mid)').replace('lexical_ranked.push((mid.clone(), 5.0))','lexical_ranked.push(((*mid).to_owned(), 5.0))').replace('session_id: msg.session_id.clone()', 'session_id: session_id.to_owned()')
s=s[:a]+v+s[b:]
p.write_text(s)
