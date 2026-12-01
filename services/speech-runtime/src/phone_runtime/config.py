from __future__ import annotations

import json
import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path


def default_data_dir() -> Path:
    if override := os.environ.get("PHONE_DATA_DIR"):
        return Path(override)
    if os.name == "nt":
        appdata = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(appdata) / "aj-phone"
    return Path.home() / ".config" / "aj-phone"


def default_model_dir() -> Path:
    if override := os.environ.get("PHONE_MODEL_DIR"):
        return Path(override)
    if os.name == "nt":
        local = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return Path(local) / "aj-phone" / "models"
    return Path.home() / ".local" / "share" / "aj-phone" / "models"


def _parse_bool(env_key: str, default: bool) -> bool:
    raw = os.environ.get(env_key)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass
class RuntimeConfig:
    host: str = "127.0.0.1"
    port: int = 7865
    data_dir: Path = field(default_factory=default_data_dir)
    model_dir: Path = field(default_factory=default_model_dir)
    admin_token: str = ""
    retain_transcripts: bool = False
    redact_secrets: bool = True
    allow_queue_text_preview: bool = False
    max_body_bytes: int = 64 * 1024
    max_queue_size: int = 10
    max_auto_text_chars: int = 900
    max_queued_text_bytes: int = 32 * 1024
    max_queued_duration_seconds: float = 120.0
    per_session_rate_limit_per_minute: int = 12
    onnx_intra_threads: int = 4
    onnx_inter_threads: int = 1
    dedup_window_seconds: float = 30.0
    rate_limit_per_minute: int = 120
    allowed_origins: tuple[str, ...] = (
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "http://127.0.0.1:1420",
        "http://localhost:1420",
        "tauri://localhost",
        "http://tauri.localhost",
    )

    @classmethod
    def from_env(cls) -> RuntimeConfig:
        host = os.environ.get("PHONE_HOST", "127.0.0.1").strip()
        if host not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError(f"Refusing non-loopback bind host '{host}'. Loopback binding is mandatory.")
        port = int(os.environ.get("PHONE_PORT", "7865"))
        data_dir = default_data_dir()
        model_dir = default_model_dir()
        token = os.environ.get("PHONE_TOKEN", "").strip()
        if not token:
            token = load_or_create_local_token(data_dir)
        return cls(
            host=host,
            port=port,
            data_dir=data_dir,
            model_dir=model_dir,
            admin_token=token,
            retain_transcripts=_parse_bool("PHONE_RETAIN_TRANSCRIPTS", False),
            redact_secrets=_parse_bool("PHONE_REDACT_SECRETS", True),
            allow_queue_text_preview=_parse_bool("PHONE_ALLOW_QUEUE_TEXT_PREVIEW", False),
        )


def load_or_create_local_token(data_dir: Path) -> str:
    data_dir.mkdir(parents=True, exist_ok=True)
    token_file = data_dir / "local-pairing.json"
    if token_file.exists():
        try:
            payload = json.loads(token_file.read_text(encoding="utf-8"))
            token = str(payload.get("token", "")).strip()
            if len(token) >= 16:
                return token
        except (OSError, json.JSONDecodeError):
            pass
    token = f"phone_{secrets.token_urlsafe(24)}"
    token_file.write_text(
        json.dumps({"token": token, "schema_version": "1.0"}, indent=2),
        encoding="utf-8",
    )
    return token
