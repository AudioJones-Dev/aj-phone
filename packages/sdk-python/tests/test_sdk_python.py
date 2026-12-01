from __future__ import annotations

import json

import httpx
import pytest

from ajphone import PhoneApiError, PhoneClient, assert_safe_endpoint


def test_python_sdk_endpoint_security():
    assert assert_safe_endpoint("http://127.0.0.1:7865") == "http://127.0.0.1:7865"
    assert assert_safe_endpoint("https://phone.ajdigital.ts.net") == "https://phone.ajdigital.ts.net"
    with pytest.raises(ValueError, match="insecure"):
        assert_safe_endpoint("http://203.0.113.42:7865")
    assert (
        assert_safe_endpoint("http://100.80.12.5:7865", allow_insecure_lan=True) == "http://100.80.12.5:7865"
    )


def test_python_sdk_speak_and_error_handling():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers.get("Authorization") == "Bearer test_tok_123"
        body = json.loads(request.content.decode("utf-8"))
        if body.get("priority") == "critical":
            return httpx.Response(
                403,
                json={
                    "error": {
                        "code": "PRIORITY_ESCALATION_DENIED",
                        "message": "Denied",
                        "request_id": "req_1",
                    }
                },
            )
        return httpx.Response(
            200,
            json={"request_id": "req_ok", "event_id": "evt_1", "status": "queued", "queue_position": 0},
        )

    transport = httpx.MockTransport(handler)
    with PhoneClient(endpoint="http://127.0.0.1:7865", token="test_tok_123", transport=transport) as phone:
        res = phone.speak("Your task has completed.", source_id="codex", priority="normal")
        assert res["status"] == "queued"

        with pytest.raises(PhoneApiError) as exc_info:
            phone.speak("Escalate", source_id="codex", priority="critical")
        assert exc_info.value.code == "PRIORITY_ESCALATION_DENIED"
        assert exc_info.value.status_code == 403
