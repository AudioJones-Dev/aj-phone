from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from phone_runtime.api import create_app
from phone_runtime.audio import NullAudioPlayer
from phone_runtime.config import RuntimeConfig
from phone_runtime.contracts import SpeechEvent
from phone_runtime.devices import build_minimal_push_payload
from phone_runtime.engine import SyntheticTestEngine


def _make_client(tmp_path: Path) -> tuple[TestClient, str]:
    admin_token = "phone_cross_device_admin_token_1234"
    cfg = RuntimeConfig(
        data_dir=tmp_path / "data",
        model_dir=tmp_path / "models",
        admin_token=admin_token,
    )
    app = create_app(cfg, engine=SyntheticTestEngine(), audio=NullAudioPlayer())
    return TestClient(app), admin_token


def test_device_registration_scoping_revocation_and_routing_policies(tmp_path: Path):
    client, admin_token = _make_client(tmp_path)
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    with client:
        # 1. Local desktop device exists by default
        devs = client.get("/v1/devices", headers=admin_headers).json()["devices"]
        assert len(devs) == 1
        assert devs[0]["device_id"] == "local-desktop"

        # 2. Register an Android companion device and receive a scoped revocable token
        reg = client.post(
            "/v1/devices/register",
            headers=admin_headers,
            json={
                "schema_version": "1.0",
                "device_id": "android-pixel-9",
                "display_name": "AJ Pixel 9",
                "platform": "android",
                "form_factor": "mobile",
                "push_provider": "fcm",
                "capabilities": {
                    "local_tts": True,
                    "sherpa_onnx": True,
                    "background_audio": True,
                    "bluetooth_audio": True,
                    "lock_screen_controls": True,
                    "push_notifications": True,
                },
            },
        )
        assert reg.status_code == 200
        mobile_token = reg.json()["token"]
        mobile_headers = {"Authorization": f"Bearer {mobile_token}"}

        # 3. Mobile scoped token can read status, but cannot register/revoke devices (admin only)
        assert client.get("/v1/status", headers=mobile_headers).status_code == 200
        assert client.delete("/v1/devices/android-pixel-9", headers=mobile_headers).status_code == 403

        # 4. Delivery policy: mobile_only routes remotely and does NOT play locally on desktop
        mob_resp = client.post(
            "/v1/speak",
            headers=admin_headers,
            json={
                "schema_version": "1.0",
                "source_id": "atlas",
                "event_type": "agent.task_completed",
                "text": "Research batch finished.",
                "routing": {"delivery_policy": "mobile_only"},
            },
        )
        assert mob_resp.status_code == 200
        assert mob_resp.json()["status"] == "routed_remote"
        assert mob_resp.json()["routed_devices"] == ["android-pixel-9"]

        # 5. Delivery policy: do_not_disturb suppresses speech
        dnd_resp = client.post(
            "/v1/speak",
            headers=admin_headers,
            json={
                "schema_version": "1.0",
                "source_id": "codex",
                "event_type": "assistant.response",
                "text": "Routine status update.",
                "routing": {"delivery_policy": "do_not_disturb"},
            },
        )
        assert dnd_resp.status_code == 200
        assert dnd_resp.json()["status"] == "filtered"
        assert dnd_resp.json()["reason"] == "suppressed_by_do_not_disturb"

        # 6. Delivery policy: critical_only blocks normal prose, allows approvals
        norm_crit = client.post(
            "/v1/speak",
            headers=admin_headers,
            json={
                "schema_version": "1.0",
                "source_id": "codex",
                "event_type": "assistant.response",
                "text": "Non-critical response.",
                "routing": {"delivery_policy": "critical_only"},
            },
        )
        assert norm_crit.json()["status"] == "filtered"
        assert norm_crit.json()["reason"] == "suppressed_by_critical_only"

        appr_crit = client.post(
            "/v1/speak",
            headers=admin_headers,
            json={
                "schema_version": "1.0",
                "source_id": "agentops",
                "event_type": "agent.approval_required",
                "priority": "high",
                "text": "Approve production deploy?",
                "routing": {"delivery_policy": "critical_only"},
            },
        )
        assert appr_crit.json()["status"] == "queued"

        # 7. Cross-device duplicate prevention: mobile claims dedup_key -> desktop suppresses duplicate
        claim1 = client.post(
            "/v1/devices/android-pixel-9/claim",
            headers=mobile_headers,
            json={"dedup_key": "ontos_evt_999"},
        )
        assert claim1.status_code == 200
        assert claim1.json()["acquired"] is True

        dup_on_desktop = client.post(
            "/v1/speak",
            headers=admin_headers,
            json={
                "schema_version": "1.0",
                "source_id": "atlas",
                "event_type": "assistant.response",
                "text": "Already spoken on Pixel 9.",
                "routing": {
                    "delivery_policy": "desktop_only",
                    "dedup_key": "ontos_evt_999",
                },
            },
        )
        assert dup_on_desktop.json()["status"] == "filtered"
        assert dup_on_desktop.json()["reason"] == "already_claimed_by_peer_device"

        # 8. Revoking mobile device immediately invalidates its scoped token
        rev = client.delete("/v1/devices/android-pixel-9", headers=admin_headers)
        assert rev.status_code == 200
        assert client.get("/v1/status", headers=mobile_headers).status_code == 401


def test_minimal_push_payload_never_leaks_confidential_text():
    secret_prose = "Confidential client acquisition price is $4.2M for Project Horizon."
    ev = SpeechEvent(
        source_id="atlas",
        agent_id="atlas-exec",
        event_type="agent.approval_required",
        priority="high",
        text=secret_prose,
    )
    push = build_minimal_push_payload(ev)
    serialized = push.model_dump_json()
    assert "$4.2M" not in serialized
    assert "Horizon" not in serialized
    assert push.requires_fetch is True
    assert "Approval required" in push.title
