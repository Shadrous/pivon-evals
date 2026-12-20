use anyhow::Result;
use pivon_api::chat::{self, StreamEvent};
use pivon_core::engines::EngineKind;
use serde_json::{json, Value};
use std::{io::BufRead, path::PathBuf, time::Instant};
#[tokio::main]
async fn main() -> Result<()> {
    let args: Vec<_> = std::env::args().collect();
    let root = PathBuf::from(&args[3]);
    let work = root.join("work");
    std::fs::create_dir_all(&work)?;
    let mut cfg = pivon_evals::common::build_disposable_config(
        EngineKind::LlamaCpp,
        args[1].as_ref(),
        Some(args[2].as_ref()),
        args[4].parse()?,
        &root.join("data"),
        &work,
        false,
    );
    cfg.usage_journal_enabled = true;
    cfg.conversation_memory_learning_enabled = true;
    cfg.disable_thinking = args[5] == "off";
    pivon_api::settings::seed_config(cfg.clone());
    eprintln!(
        "embedder={}",
        pivon_core::minilm::ensure_active_embedder(&cfg).is_some()
    );
    for line in std::io::stdin().lock().lines() {
        let task: Value = serde_json::from_str(&line?)?;
        let session = chat::create_session(None, None)?;
        chat::switch_session(session.id)?;
        let start = Instant::now();
        let result =
            chat::send_message_stream(task["prompt"].as_str().unwrap().into(), None, move |e| {
                match &e {
                    StreamEvent::ToolApprovalRequired { request_id, .. } => {
                        let _ = chat::approve_tool(request_id.clone(), false);
                    }
                    StreamEvent::Token { .. }
                    | StreamEvent::ThoughtDelta { .. }
                    | StreamEvent::Completed { .. } => return,
                    _ => (),
                }
                println!(
                    "EVENT {}",
                    json!({"ms":start.elapsed().as_millis(),"event":e})
                );
            })
            .await;
        println!(
            "RESULT {}",
            json!({"answer":result.as_ref().ok(),"error":result.as_ref().err().map(|e|e.to_string()),"ms":start.elapsed().as_millis()})
        );
    }
    pivon_api::desktop::shutdown_for_quit().await?;
    Ok(())
}
