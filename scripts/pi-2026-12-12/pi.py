from pathlib import Path
p=Path('pivon/rust/crates/core/src/engine/turn_loop.rs')
s=p.read_text()
def change(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
change('let structured=matches!(arm.as_str(),"K"', 'let structured=matches!(arm.as_str(),"T"|"U"|"K"')
change('allowed=defs.iter()', '''if matches!(arm.as_str(),"U"|"V") {
                        defs.retain(|t| matches!(t["function"]["name"].as_str(),Some("read_file"|"list_dir"|"ripgrep_search"|"compute")));
                    }
                    allowed=defs.iter()''')
change('if matches!(arm.as_str(),"K"|"L") {','''if matches!(arm.as_str(),"K"|"L") || (!answer_now && matches!(arm.as_str(),"T"|"U")) {''')
change('if unified || structured {','''eprintln!("TRACE {} {} {} {} {} {}",arm,turn,prepared.answer_now,state.user_denied_mutation,partial_calls.len(),streamed.full_response.len());
            if unified || (structured && !(prepared.answer_now && matches!(arm.as_str(),"T"|"U"))) {''')
change('if let Some(note) = state.request_note {','if let Some(note) = state.request_note.filter(|_| !(answer_now && matches!(arm.as_str(),"T"|"U"))) {')
p.write_text(s)
