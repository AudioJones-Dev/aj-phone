from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from phone_runtime.api import create_app
from phone_runtime.audio import NullAudioPlayer
from phone_runtime.config import RuntimeConfig
from phone_runtime.engine import SyntheticTestEngine
from phone_runtime.policy import PolicyEngine, TokenPolicy


def _build_client(tmp_path: Path, rate_limit: int = 120) -> tuple[TestClient, str, str]:
    admin_token = "phone_admin_test_token_1234567890"
    limited_token = "phone_browser_limited_1234567890"
    cfg = RuntimeConfig(
        data_dir=tmp_path / "data",
        model_dir=tmp_path / "models",
        admin_token=admin_token,
        rate_limit_per_minute=rate_limit,
        max_body_bytes=4096,
        allow_queue_text_preview=False,
    )
    policy = PolicyEngine(
        admin_token=admin_token,
        rate_limit_per_minute=rate_limit,
        extra_tokens=[
            TokenPolicy(
                token=limited_token,
                client_id="chatgpt-extension",
                scopes=frozenset({"speak", "read"}),
                max_priority="normal",
                allow_interrupt=False,
                allowed_sources=frozenset({"chatgpt-web"}),
            )
        ],
    )
    app = create_app(
        cfg,
        engine=SyntheticTestEngine(),
        audio=NullAudioPlayer(),
        policy=policy,
    )
    return TestClient(app), admin_token, limited_token


def test_security_auth_origin_host_size_priority_and_privacy(tmp_path: Path):
    client, admin_token, limited_token = _build_client(tmp_path)
    with client:
        # 1. Health endpoint is unauthenticated and leaks no secrets
        h = client.get("/health")
        assert h.status_code == 200
        assert h.json()["status"] == "ok"

        # 2. Unauthenticated request rejected (401)
        assert client.get("/v1/status").status_code == 401

        # 3. Invalid pairing token rejected (401)
        assert client.get("/v1/status", headers={"Authorization": "Bearer wrong_token"}).status_code == 401

        # 4. Unauthorized browser Origin rejected (403)
        bad_origin = client.get(
            "/v1/status",
            headers={
                "Authorization": f"Bearer {admin_token}",
                "Origin": "https://evil.example.com",
            },
        )
        assert bad_origin.status_code == 403
        assert bad_origin.json()["error"]["code"] == "UNAUTHORIZED_ORIGIN"

        # 5. DNS rebinding Host header rejected (403)
        bad_host = client.get(
            "/v1/status",
            headers={"Authorization": f"Bearer {admin_token}", "Host": "attacker.evil.com"},
        )
        assert bad_host.status_code == 403
        assert bad_host.json()["error"]["code"] == "INVALID_HOST"

        # 6. Oversized payload rejected (413)
        huge = client.post(
            "/v1/speak",
            headers={"Authorization": f"Bearer {admin_token}"},
            content=b"{" + b"a" * 5000 + b"}",
        )
        assert huge.status_code == 413

        # 7. Priority escalation by limited token rejected (403)
        esc = client.post(
            "/v1/speak",
            headers={"Authorization": f"Bearer {limited_token}"},
            json={
                "schema_version": "1.0",
                "source_id": "chatgpt-web",
                "event_type": "assistant.response",
                "priority": "critical",
                "text": "Trying to escalate priority.",
            },
        )
        assert esc.status_code == 403
        assert esc.json()["error"]["code"] == "PRIORITY_ESCALATION_DENIED"

        # 8. Unauthorized source by limited token rejected (403)
        bad_src = client.post(
            "/v1/speak",
            headers={"Authorization": f"Bearer {limited_token}"},
            json={
                "schema_version": "1.0",
                "source_id": "codex",
                "event_type": "assistant.response",
                "text": "Spoofing codex.",
            },
        )
        assert bad_src.status_code == 403
        assert bad_src.json()["error"]["code"] == "UNAUTHORIZED_SOURCE"

        # 9. Interrupt denied for limited token (403)
        bad_int = client.post(
            "/v1/speak",
            headers={"Authorization": f"Bearer {limited_token}"},
            json={
                "schema_version": "1.0",
                "source_id": "chatgpt-web",
                "event_type": "assistant.response",
                "interrupt_policy": "stop_current",
                "text": "Trying to interrupt.",
            },
        )
        assert bad_int.status_code == 403
        assert bad_int.json()["error"]["code"] == "INTERRUPT_DENIED"

        # 10. Malformed schema rejected (422)
        bad_schema = client.post(
            "/v1/speak",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"schema_version": "9.9", "source_id": "codex", "event_type": "speech.test", "text": "x"},
        )
        assert bad_schema.status_code == 422

        # 11. Master mute suppresses events without accumulating a hidden backlog (INCIDENT-001)
        client.post(
            "/v1/playback/settings",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"muted": True},
        )
        ev = {
            "schema_version": "1.0",
            "source_id": "chatgpt-web",
            "event_type": "assistant.response",
            "text": "Confidential quarterly revenue numbers.",
        }
        muted_r = client.post("/v1/speak", headers={"Authorization": f"Bearer {limited_token}"}, json=ev)
        assert muted_r.status_code == 200 and muted_r.json()["status"] == "filtered"
        assert muted_r.json()["reason"] == "master_muted"
        assert (
            client.get("/v1/queue", headers={"Authorization": f"Bearer {limited_token}"}).json()["count"] == 0
        )

        # 12. When unmuted, duplicate replay is deduplicated + queue text preview omitted by default
        client.post(
            "/v1/playback/settings",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"muted": False},
        )
        r1 = client.post("/v1/speak", headers={"Authorization": f"Bearer {limited_token}"}, json=ev)
        r2 = client.post("/v1/speak", headers={"Authorization": f"Bearer {limited_token}"}, json=ev)
        assert r1.status_code == 200 and r1.json()["status"] == "queued"
        assert r2.status_code == 200 and r2.json()["status"] == "deduplicated"

        q_resp = client.get("/v1/queue", headers={"Authorization": f"Bearer {limited_token}"})
        assert q_resp.status_code == 200
        q_data = q_resp.json()
        all_items = ([q_data["active"]] if q_data["active"] else []) + q_data["pending"]
        assert all(item["text_preview"] is None for item in all_items)
        assert "Confidential" not in str(q_data)


def test_rate_limiting_enforced(tmp_path: Path):
    client, admin_token, _ = _build_client(tmp_path, rate_limit=2)
    with client:
        for i in range(2):
            r = client.post(
                "/v1/speak",
                headers={"Authorization": f"Bearer {admin_token}"},
                json={
                    "schema_version": "1.0",
                    "source_id": "codex",
                    "event_type": "speech.test",
                    "text": f"Message {i}",
                },
            )
            assert r.status_code == 200
        r3 = client.post(
            "/v1/speak",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "schema_version": "1.0",
                "source_id": "codex",
                "event_type": "speech.test",
                "text": "Message 3",
            },
        )
        assert r3.status_code == 429
        assert r3.json()["error"]["code"] == "RATE_LIMITED"
