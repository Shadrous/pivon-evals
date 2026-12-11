//! Check the structural tool inventory and schema order across language fixtures.

use anyhow::{ensure, Result};
use pivon_core::engine::ChatMessage;
use pivon_core::routing::route_tools;
use serde::Deserialize;
use std::collections::BTreeMap;

#[derive(Deserialize)]
struct File {
    row: Vec<Row>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Row {
    lang: String,
    text: String,
    previous: Option<String>,
    #[serde(default)]
    read_result: bool,
}

fn main() -> Result<()> {
    let file: File = toml::from_str(include_str!("../../suites/decisions.toml"))?;
    // Production inventory: build RuntimeServices on a throwaway temp
    // profile and take its native_tools() names (the exact set the app
    // offers). No external MCP stub is added: suites/decisions.toml
    // declares no MCP tools (rows carry only text / previous /
    // read_result), so a stub would invent inventory the app may not have.
    let temp_root =
        std::env::temp_dir().join(format!("pivon-decision-report-{}", uuid::Uuid::new_v4()));
    let available: Vec<String> = {
        std::fs::create_dir_all(temp_root.join("db"))?;
        let mut config = pivon_core::config::PivonConfig::default();
        config.data_dir = temp_root.clone();
        let store = pivon_memory::MetadataStore::open(&temp_root.join("db").join("pivon.db"))?;
        let runtime = pivon_core::RuntimeServices::new(
            &config,
            store,
            pivon_core::RuntimePolicy {
                trust_weight: config.trust_weight,
            },
        )?;
        let names: Vec<String> = runtime
            .native_tools()
            .iter()
            .map(|tool| tool.name().to_owned())
            .collect();
        runtime.shutdown_now();
        drop(runtime);
        let _ = std::fs::remove_dir_all(&temp_root);
        names
    };
    // read_result is part of the production inventory but structurally
    // gated: the baseline (no handle in messages) must offer every other
    // native tool and not read_result.
    let mut expected: Vec<String> = available
        .iter()
        .filter(|name| name.as_str() != "read_result")
        .cloned()
        .collect();
    expected.sort();
    expected.dedup();
    ensure!(
        available.contains(&"read_result".to_string()),
        "production native_tools() must include read_result"
    );
    let mut available = available.clone();
    available.sort();
    available.dedup();
    let baseline = route_tools(&[], &available);
    ensure!(
        baseline.tools.iter().eq(expected.iter()),
        "incorrect initial tool inventory"
    );

    available.reverse();
    let mut counts = BTreeMap::new();
    for row in file.row {
        let mut messages = Vec::new();
        if let Some(previous) = row.previous {
            messages.push(ChatMessage::assistant(previous));
        }
        messages.push(ChatMessage::user(&row.text));
        let route = route_tools(&messages, &available);
        let mut expected_order = baseline.ordered_tools.clone();
        if row.read_result {
            expected_order.push("read_result".into());
        }
        ensure!(
            route.ordered_tools == expected_order,
            "{}: unexpected tool schemas for {:?}",
            row.lang,
            row.text
        );
        *counts.entry(row.lang).or_insert(0) += 1;
    }
    for (language, count) in counts {
        println!("{language}: {count} routing checks passed");
    }
    Ok(())
}
