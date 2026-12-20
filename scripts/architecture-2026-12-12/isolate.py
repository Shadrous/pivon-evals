from pathlib import Path
p=Path("pivon/rust/crates/core/src/engine/turn_loop.rs")
s=p.read_text()
assert s.count('if arm=="P" {')==1 and s.count('let structured=matches!(arm.as_str(),"O"')==1
s=s.replace('let structured=matches!(arm.as_str(),"O"', 'let structured=matches!(arm.as_str(),"R"|"O"').replace('if arm=="P" {','if matches!(arm.as_str(),"P"|"R") {')
p.write_text(s)
