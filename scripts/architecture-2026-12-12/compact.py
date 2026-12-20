from pathlib import Path
p=Path('pivon/rust/crates/core/src/engine/turn_loop.rs')
s=p.read_text()
assert 'let structured=matches!(arm.as_str(),"K"' in s
s=s.replace('let structured=matches!(arm.as_str(),"K"', 'let structured=matches!(arm.as_str(),"O"|"P"|"K"')
key='                    if arm=="L" {'
assert s.count(key)==1
s=s.replace(key,'''                    if matches!(arm.as_str(),"O"|"P") {
                        // Retain the native validation schema. Strip only advisory prose.
                        fn compact(v:&mut Value) {
                            if let Some(o)=v.as_object_mut() {
                                o.remove("description");
                                if let Some(props)=o.get_mut("properties").and_then(Value::as_object_mut) {
                                    for spec in props.values_mut(){compact(spec);}
                                }
                                if let Some(items)=o.get_mut("items"){compact(items);}
                            }
                        }
                        for tool in defs.iter_mut() {
                            if let Some(f)=tool.get_mut("function") {
                                compact(f);
                                if let Some(params)=f.get_mut("parameters"){compact(params);}
                            }
                        }
                    }
'''+key)
key='        if matches!(arm.as_str(),"K"|"L") {'
assert s.count(key)==1
s=s.replace(key,'''        if arm=="P" {
            append_to_latest_user_message(&mut prepared_messages,
                "Call submit_answer as soon as ready. Put only the requested answer in its answer field.");
        }
        if matches!(arm.as_str(),"O"|"K"|"L") {''')
p.write_text(s)
