from pathlib import Path
p=Path('pivon/rust/crates/core/src/engine/turn_loop.rs')
s=p.read_text().replace('let structured=matches!(arm.as_str(),"B"|','let structured=matches!(arm.as_str(),"K"|"L"|"B"|')
key='                    if structured && (!unified || arm=="H") {'
assert key in s
s=s.replace(key,'''                    if arm=="L" {
                        for tool in defs.iter_mut() {
                            if let Some(f)=tool.get_mut("function") {
                                if let Some(Value::String(desc))=f.get_mut("description") {
                                    *desc=desc.split(". ").next().unwrap_or("").chars().take(144).collect();
                                }
                                if let Some(props)=f.get_mut("parameters").and_then(|p|p.get_mut("properties")).and_then(Value::as_object_mut) {
                                    for value in props.values_mut() {
                                        if let Some(Value::String(desc))=value.get_mut("description") {
                                            *desc=desc.split(". ").next().unwrap_or("").chars().take(72).collect();
                                        }
                                    }
                                }
                            }
                        }
                    }
'''+key)
key='        if matches!(arm.as_str(),"B"|"D") {'
assert key in s
s=s.replace(key,'''        if matches!(arm.as_str(),"K"|"L") {
            append_to_latest_user_message(&mut prepared_messages,
                "Use only necessary operations. Work concisely, using short equations when useful. Finish by calling submit_answer with only the requested answer.");
        }
'''+key)
p.write_text(s)
