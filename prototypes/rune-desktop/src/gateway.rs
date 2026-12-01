#![forbid(unsafe_code)]

use serde::{Deserialize, Serialize};
use std::path::PathBuf;
use std::time::Duration;

pub const DEFAULT_ENDPOINT: &str = "http://127.0.0.1:7865";

#[derive(Debug, Clone, Deserialize)]
pub struct PairingBootstrap {
    #[serde(default = "default_endpoint")]
    pub endpoint: String,
    #[serde(default)]
    pub token: String,
}

fn default_endpoint() -> String {
    DEFAULT_ENDPOINT.to_string()
}

#[derive(Debug, Clone, Deserialize, Serialize)]
pub struct RuntimeSnapshot {
    pub state: String,
    pub engine_name: String,
    pub active_model: String,
    pub active_voice_profile: String,
    pub active_audio_device: String,
    pub queue_depth: usize,
    pub muted: bool,
    pub hex_recording: bool,
    pub last_synth_ms: Option<f64>,
}

#[derive(Debug, Clone, Deserialize)]
#[allow(dead_code)]
pub struct QueueSummary {
    pub event_id: String,
    pub source_id: String,
    pub priority: String,
    pub state: String,
    pub char_count: usize,
}

#[derive(Debug, Clone, Deserialize)]
#[allow(dead_code)]
pub struct QueueResponse {
    pub active: Option<QueueSummary>,
    pub pending: Vec<QueueSummary>,
    pub count: usize,
}

#[derive(Debug, Clone)]
pub struct GatewayClient {
    pub endpoint: String,
    token: String,
    agent: ureq::Agent,
}

impl GatewayClient {
    pub fn from_local_pairing() -> Self {
        let mut endpoint = DEFAULT_ENDPOINT.to_string();
        let mut token = String::new();
        if let Some(path) = pairing_file_path()
            && let Ok(raw) = std::fs::read_to_string(path)
            && let Ok(parsed) = serde_json::from_str::<PairingBootstrap>(&raw)
        {
            if is_loopback(&parsed.endpoint) {
                endpoint = parsed.endpoint;
            }
            token = parsed.token;
        }
        let agent = ureq::AgentBuilder::new()
            .timeout_connect(Duration::from_millis(600))
            .timeout(Duration::from_millis(2500))
            .build();
        Self {
            endpoint,
            token,
            agent,
        }
    }

    pub fn has_token(&self) -> bool {
        !self.token.is_empty()
    }

    fn auth_header(&self) -> String {
        format!("Bearer {}", self.token)
    }

    pub fn fetch_status(&self) -> Result<RuntimeSnapshot, String> {
        let url = format!("{}/v1/status", self.endpoint);
        let resp = self
            .agent
            .get(&url)
            .set("Authorization", &self.auth_header())
            .call()
            .map_err(|e| format!("gateway unreachable: {e}"))?;
        let val: serde_json::Value = resp
            .into_json()
            .map_err(|e| format!("invalid status json: {e}"))?;
        Ok(RuntimeSnapshot {
            state: val
                .get("state")
                .and_then(|v| v.as_str())
                .unwrap_or("idle")
                .to_string(),
            engine_name: val
                .get("engine_name")
                .and_then(|v| v.as_str())
                .unwrap_or("kokoro-onnx")
                .to_string(),
            active_model: val
                .get("active_model")
                .and_then(|v| v.as_str())
                .unwrap_or("kokoro-v1.0-int8")
                .to_string(),
            active_voice_profile: val
                .get("active_voice_profile")
                .and_then(|v| v.as_str())
                .unwrap_or("default")
                .to_string(),
            active_audio_device: val
                .get("active_audio_device")
                .and_then(|v| v.as_str())
                .unwrap_or("System Default")
                .to_string(),
            queue_depth: val
                .get("queue_depth")
                .and_then(|v| v.as_u64())
                .unwrap_or(0) as usize,
            muted: val.get("muted").and_then(|v| v.as_bool()).unwrap_or(false),
            hex_recording: val
                .get("hex_recording")
                .and_then(|v| v.as_bool())
                .unwrap_or(false),
            last_synth_ms: val.get("last_synth_ms").and_then(|v| v.as_f64()),
        })
    }

    pub fn fetch_queue(&self) -> Result<QueueResponse, String> {
        let url = format!("{}/v1/queue", self.endpoint);
        let resp = self
            .agent
            .get(&url)
            .set("Authorization", &self.auth_header())
            .call()
            .map_err(|e| format!("queue error: {e}"))?;
        resp.into_json::<QueueResponse>()
            .map_err(|e| format!("invalid queue json: {e}"))
    }

    pub fn speak(&self, text: &str, voice_profile_id: &str) -> Result<(), String> {
        let url = format!("{}/v1/speak", self.endpoint);
        self.agent
            .post(&url)
            .set("Authorization", &self.auth_header())
            .send_json(serde_json::json!({
                "schema_version": "1.0",
                "source_id": "phone-rune-desktop",
                "event_type": "speech.test",
                "priority": "normal",
                "text": text,
                "voice_profile_id": voice_profile_id,
                "playback_mode": "manual"
            }))
            .map_err(|e| format!("speak failed: {e}"))?;
        Ok(())
    }

    pub fn control(&self, action: &str) -> Result<(), String> {
        let url = format!("{}/v1/playback/{action}", self.endpoint);
        self.agent
            .post(&url)
            .set("Authorization", &self.auth_header())
            .call()
            .map_err(|e| format!("control {action} failed: {e}"))?;
        Ok(())
    }

    pub fn set_voice_profile(&self, voice_profile_id: &str) -> Result<(), String> {
        let url = format!("{}/v1/playback/settings", self.endpoint);
        self.agent
            .post(&url)
            .set("Authorization", &self.auth_header())
            .send_json(serde_json::json!({ "voice_profile_id": voice_profile_id }))
            .map_err(|e| format!("voice update failed: {e}"))?;
        Ok(())
    }

    pub fn set_muted(&self, muted: bool) -> Result<(), String> {
        let url = format!("{}/v1/playback/settings", self.endpoint);
        self.agent
            .post(&url)
            .set("Authorization", &self.auth_header())
            .send_json(serde_json::json!({ "muted": muted }))
            .map_err(|e| format!("mute update failed: {e}"))?;
        Ok(())
    }
}

pub fn is_loopback(url: &str) -> bool {
    url.starts_with("http://127.0.0.1:") || url.starts_with("http://localhost:")
}

fn pairing_file_path() -> Option<PathBuf> {
    if let Ok(appdata) = std::env::var("APPDATA") {
        return Some(PathBuf::from(appdata).join("aj-phone").join("local-pairing.json"));
    }
    std::env::var("HOME")
        .ok()
        .map(|h| PathBuf::from(h).join(".config").join("aj-phone").join("local-pairing.json"))
}
