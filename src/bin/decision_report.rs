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
    let mut available: Vec<_> = pivon_tools::default_native_tools()
        .iter()
        .map(|tool| tool.name().to_owned())
        .chain(["memory", "recall_history", "file_batch", "mcp_calendar"].map(String::from))
        .collect();
    available.sort();
    available.dedup();
    let expected = available.clone();
    available.push("read_result".into());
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
