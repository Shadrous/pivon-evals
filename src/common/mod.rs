use pivon_core::config::PivonConfig;
use pivon_core::engines::EngineKind;
use std::path::{Path, PathBuf};

/// Build a disposable `PivonConfig` for bench/eval examples, discovering any
/// locally installed ONNX MiniLM embedder directory automatically.
pub fn build_disposable_config(
    engine: EngineKind,
    model: &Path,
    server: Option<&Path>,
    port: u16,
    data_dir: &Path,
    workspace_dir: &Path,
    internet_enabled: bool,
) -> PivonConfig {
    let default_toml = if Path::new("rust/config/default.toml").exists() {
        PathBuf::from("rust/config/default.toml")
    } else if Path::new("../pivon/rust/config/default.toml").exists() {
        PathBuf::from("../pivon/rust/config/default.toml")
    } else {
        PathBuf::from("config/default.toml")
    };
    let mut cfg = PivonConfig::load_or_default(&default_toml).expect("eval config must load");
    cfg.engine.kind = engine;
    cfg.server_host = "127.0.0.1".to_string();
    cfg.server_port = port;
    if let (Some(parent), Some(file_name)) = (model.parent(), model.file_name()) {
        cfg.model_path = parent.to_path_buf();
        cfg.model_file = file_name.to_string_lossy().to_string();
    }
    if let Some(srv) = server {
        if engine == EngineKind::BonsaiLlama {
            cfg.engine.bonsai_server_path = Some(srv.to_path_buf());
        } else {
            cfg.server_path = srv.to_path_buf();
        }
    }
    cfg.data_dir = data_dir.to_path_buf();
    cfg.project_folder = Some(workspace_dir.to_path_buf());
    cfg.confine_tools = true;
    cfg.internet_enabled = internet_enabled;
    cfg.safe_mode = false;
    cfg.usage_journal_enabled = false;
    cfg.conversation_memory_learning_enabled = false;
    cfg.disable_thinking = false;
    // MiniLM discovery is production's job: resolve_onnx_minilm_dir(&cfg)
    // probes the configured embedding path, env override, and model-dir
    // candidates. (The old dirs::data_local_dir()/pivon/models/... guess
    // pointed at a folder nothing installs to.)
    if let Some(dir) = pivon_core::minilm::resolve_onnx_minilm_dir(&cfg) {
        cfg.embedding_model_file = dir.to_string_lossy().to_string();
    }
    cfg
}
