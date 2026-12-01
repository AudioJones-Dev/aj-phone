use serde::{Deserialize, Serialize};
use serde_json::json;
use std::env;
use std::fs;
use std::path::PathBuf;
use std::time::Duration;

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct GatewayBootstrap {
    pub endpoint: String,
    pub token: String,
}

fn pairing_file_path() -> PathBuf {
    if let Ok(dir) = env::var("PHONE_DATA_DIR") {
        return PathBuf::from(dir).join("local-pairing.json");
    }
    #[cfg(windows)]
    {
        if let Ok(appdata) = env::var("APPDATA") {
            return PathBuf::from(appdata).join("aj-phone").join("local-pairing.json");
        }
    }
    let home = env::var("HOME")
        .or_else(|_| env::var("USERPROFILE"))
        .unwrap_or_else(|_| ".".into());
    PathBuf::from(home)
        .join(".config")
        .join("aj-phone")
        .join("local-pairing.json")
}

pub fn load_gateway_bootstrap() -> GatewayBootstrap {
    let port = env::var("PHONE_PORT").unwrap_or_else(|_| "7865".into());
    let endpoint = format!("http://127.0.0.1:{port}");

    if let Ok(tok) = env::var("PHONE_TOKEN") {
        let trimmed = tok.trim().to_string();
        if !trimmed.is_empty() {
            return GatewayBootstrap {
                endpoint,
                token: trimmed,
            };
        }
    }

    let path = pairing_file_path();
    let token = fs::read_to_string(&path)
        .ok()
        .and_then(|raw| serde_json::from_str::<serde_json::Value>(&raw).ok())
        .and_then(|v| v.get("token").and_then(|t| t.as_str()).map(String::from))
        .unwrap_or_default();

    GatewayBootstrap { endpoint, token }
}

fn agent() -> ureq::Agent {
    ureq::AgentBuilder::new()
        .timeout_connect(Duration::from_millis(500))
        .timeout(Duration::from_secs(5))
        .build()
}

pub fn speak_selected_text(text: &str, source_app: Option<&str>) -> Result<(), String> {
    let cfg = load_gateway_bootstrap();
    if cfg.token.is_empty() {
        return Err("No local pairing token found; start 'ajphone serve' first.".into());
    }
    let payload = json!({
        "schema_version": "1.0",
        "source_id": "windows-selection",
        "agent_id": source_app,
        "event_type": "user.selected_text",
        "priority": "normal",
        "text": text,
        "reading_mode": "verbatim",
        "playback_mode": "manual",
        "interrupt_policy": "none",
        "metadata": {
            "foreground_app": source_app,
        }
    });
    agent()
        .post(&format!("{}/v1/speak", cfg.endpoint))
        .set("Authorization", &format!("Bearer {}", cfg.token))
        .send_json(payload)
        .map_err(|e| format!("speak request failed: {e}"))?;
    Ok(())
}

pub fn post_playback(action: &str) -> Result<(), String> {
    let cfg = load_gateway_bootstrap();
    if cfg.token.is_empty() {
        return Err("No local pairing token found".into());
    }
    agent()
        .post(&format!("{}/v1/playback/{action}", cfg.endpoint))
        .set("Authorization", &format!("Bearer {}", cfg.token))
        .call()
        .map_err(|e| format!("playback/{action} failed: {e}"))?;
    Ok(())
}

pub fn toggle_pause_or_resume() -> Result<(), String> {
    let cfg = load_gateway_bootstrap();
    if cfg.token.is_empty() {
        return Err("No local pairing token found".into());
    }
    let resp: serde_json::Value = agent()
        .get(&format!("{}/v1/status", cfg.endpoint))
        .set("Authorization", &format!("Bearer {}", cfg.token))
        .call()
        .map_err(|e| format!("status failed: {e}"))?
        .into_json()
        .map_err(|e| format!("invalid status JSON: {e}"))?;

    let state = resp
        .get("playback_state")
        .and_then(|s| s.as_str())
        .unwrap_or("idle");
    if state == "paused" {
        post_playback("resume")
    } else {
        post_playback("pause")
    }
}

pub fn toggle_mute() -> Result<(), String> {
    let cfg = load_gateway_bootstrap();
    if cfg.token.is_empty() {
        return Err("No local pairing token found".into());
    }
    let resp: serde_json::Value = agent()
        .get(&format!("{}/v1/status", cfg.endpoint))
        .set("Authorization", &format!("Bearer {}", cfg.token))
        .call()
        .map_err(|e| format!("status failed: {e}"))?
        .into_json()
        .map_err(|e| format!("invalid status JSON: {e}"))?;
    let muted = resp
        .get("muted")
        .and_then(|v| v.as_bool())
        .unwrap_or(false);
    agent()
        .post(&format!("{}/v1/playback/settings", cfg.endpoint))
        .set("Authorization", &format!("Bearer {}", cfg.token))
        .send_json(json!({ "muted": !muted }))
        .map_err(|e| format!("mute toggle failed: {e}"))?;
    Ok(())
}

pub fn disable_automatic_reading() -> Result<(), String> {
    let cfg = load_gateway_bootstrap();
    if cfg.token.is_empty() {
        return Err("No local pairing token found".into());
    }
    agent()
        .post(&format!("{}/v1/mode", cfg.endpoint))
        .set("Authorization", &format!("Bearer {}", cfg.token))
        .send_json(json!({ "listening_mode": "manual", "automatic_reading": false }))
        .map_err(|e| format!("mode manual failed: {e}"))?;
    Ok(())
}

pub fn shutdown_runtime() -> Result<(), String> {
    let cfg = load_gateway_bootstrap();
    if cfg.token.is_empty() {
        return Err("No local pairing token found".into());
    }
    agent()
        .post(&format!("{}/v1/runtime/shutdown", cfg.endpoint))
        .set("Authorization", &format!("Bearer {}", cfg.token))
        .call()
        .map_err(|e| format!("runtime shutdown failed: {e}"))?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn default_endpoint_targets_loopback() {
        let cfg = load_gateway_bootstrap();
        assert!(cfg.endpoint.starts_with("http://127.0.0.1:"));
    }
}
