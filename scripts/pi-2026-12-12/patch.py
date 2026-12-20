from pathlib import Path
p=Path('pivon-evals/src/bin/duel.rs')
s=Path('duel.rs').read_text().replace('let session = chat::create_session','std::env::set_var("MATCH_ARM", task["arm"].as_str().unwrap());\n        let session = chat::create_session')
p.write_text(s)
p=Path('pivon/rust/crates/core/src/engine/turn_loop.rs')
if not Path("original.rs").exists():Path("original.rs").write_text(p.read_text())
s=Path("original.rs").read_text()
def replace(key,v):
 global s
 assert s.count(key)==1,key
 s=s.replace(key,v)
replace('        let dispatcher = request.dispatcher;', '''        let dispatcher = request.dispatcher;
        let arm=std::env::var("MATCH_ARM").unwrap_or_default();
        let unified=matches!(arm.as_str(),"C"|"D");
        let structured=matches!(arm.as_str(),"B"|"D");
        let mut invalid=0;
        let mut allowed=Vec::<String>::new();''')
replace('                state.offers_search = offers_tool(state.tools_schema.as_ref(), "search");','''                state.offers_search = offers_tool(state.tools_schema.as_ref(), "search");
                if let Some(Value::Array(defs))=&mut state.tools_schema {
                    allowed=defs.iter().filter_map(|t|t["function"]["name"].as_str().map(str::to_owned)).collect();
                    if unified {
                        let mut names=allowed.clone();let signatures=defs.iter().map(|t|format!("{}({})",t["function"]["name"].as_str().unwrap_or(""),t["function"]["parameters"]["properties"].as_object().map(|o|o.keys().cloned().collect::<Vec<_>>().join(",")).unwrap_or_default())).collect::<Vec<_>>().join(" ");
                        if structured {names.push("submit_answer".into());}
                        *defs=vec![json!({"type":"function","function":{"name":"act","description":format!("Select one action. Pass its fields as a JSON string. {}",signatures),"parameters":{"type":"object","properties":{"action":{"type":"string","enum":names},"arguments":{"type":"string"}},"required":["action","arguments"],"additionalProperties":false}}})];
                    } else if structured {
                        defs.push(json!({"type":"function","function":{"name":"submit_answer","description":"Submit your final answer and finish.","parameters":{"type":"object","properties":{"answer":{"type":"string"}},"required":["answer"],"additionalProperties":false}}}));
                    }
                }''')
replace('        if state.latest_user_has_attachments {','''        let arm=std::env::var("MATCH_ARM").unwrap_or_default();
        if matches!(arm.as_str(),"C"|"D") {
            append_to_latest_user_message(&mut prepared_messages, "Use act for tools. Its arguments field is a JSON-encoded object.");
        }
        if matches!(arm.as_str(),"B"|"D") {
            append_to_latest_user_message(&mut prepared_messages, "Work out the task before submitting. Finish with one submit_answer action. Its answer field must contain only the requested final answer.");
        }
        if state.latest_user_has_attachments {''')
replace('            let partial_calls = std::mem::take(&mut streamed.partial_tool_calls);','''            let mut partial_calls = std::mem::take(&mut streamed.partial_tool_calls);
            if unified || structured {
                let mut malformed=false;
                for call in &mut partial_calls {
                    if unified {
                        let obj=serde_json::from_str::<Value>(&call.arguments).unwrap_or_default();
                        if call.name!="act" {malformed=true;break;}
                        call.name=obj["action"].as_str().unwrap_or("").to_owned();
                        call.arguments=obj["arguments"].as_str().unwrap_or("").to_owned();
                    }
                    if !(allowed.contains(&call.name) || (structured && call.name=="submit_answer")) {
                        malformed=true;
                    }
                }
                if structured && partial_calls.iter().any(|c| c.name=="submit_answer") {
                    if !malformed && partial_calls.len()==1 {
                        if let Ok(obj)=serde_json::from_str::<Value>(&partial_calls[0].arguments) {
                            if let Some(answer)=obj["answer"].as_str().filter(|x|!x.trim().is_empty()) {
                                eprintln!("TERMINAL {} {}",arm,turn);
                                return Ok(answer.to_owned());
                            }
                        }
                    }
                    malformed=true;
                }
                if malformed || (structured && partial_calls.is_empty()) {
                    invalid+=1;
                    eprintln!("FORMAT {} {}",arm,turn);
                    if invalid>=3 || prepared.answer_now {anyhow::bail!("No valid action submitted");}
                    state.request_note=Some("Previous response lacked a valid action. Call an offered tool using its required fields.");
                    continue;
                }
                invalid=0;
                state.request_note=None;
            }''')
replace('        attach_media_parts(&mut prepared_messages, &state.attachment_store);','''        attach_media_parts(&mut prepared_messages, &state.attachment_store);
        if matches!(arm.as_str(),"C"|"D") {
            for m in &mut prepared_messages {
                if let Some(calls)=&mut m.tool_calls {
                    for call in calls {
                        call.function.arguments=json!({"action":call.function.name,"arguments":call.function.arguments}).to_string();
                        call.function.name="act".into();
                    }
                }
                if m.role==MessageRole::Tool && m.name.is_some(){m.name=Some("act".into());}
            }
        }''')
p.write_text(s)
