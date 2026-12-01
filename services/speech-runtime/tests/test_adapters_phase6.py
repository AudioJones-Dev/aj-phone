from __future__ import annotations

from phone_runtime.adapters import (
    adapt_claude_stop_hook,
    adapt_codex_app_server_message,
    adapt_ecosystem_event,
)


def test_claude_stop_hook_adapter():
    ev = adapt_claude_stop_hook(
        {
            "session_id": "ses_abc",
            "cwd": r"C:\Users\AJDigital\Documents\GitHub\aj-phone",
            "last_assistant_message": "All 18 tests are passing.",
        }
    )
    assert ev is not None
    assert ev.source_id == "claude"
    assert ev.voice_profile_id == "claude"
    assert ev.reading_mode == "conversational"
    assert ev.text == "All 18 tests are passing."

    assert adapt_claude_stop_hook({"session_id": "ses_abc", "last_assistant_message": "   "}) is None


def test_codex_app_server_adapter_completed_and_approval_and_ignores_deltas():
    # Partial streaming delta is ignored
    delta = adapt_codex_app_server_message({"method": "item/agentMessage/delta", "params": {"delta": "part"}})
    assert delta is None

    # Completed assistant item maps cleanly
    done = adapt_codex_app_server_message(
        {
            "method": "item/completed",
            "params": {
                "threadId": "thr_1",
                "item": {
                    "id": "itm_42",
                    "role": "assistant",
                    "text": "Refactored the queue scheduler cleanly.",
                },
            },
        }
    )
    assert done is not None
    assert done.source_id == "codex"
    assert done.voice_profile_id == "engineering"
    assert done.routing is not None and done.routing.dedup_key == "codex:item:itm_42"

    # Approval request is verbatim + high priority + alerts voice (never executes approval)
    appr = adapt_codex_app_server_message(
        {
            "method": "item/commandExecution/requestApproval",
            "params": {
                "threadId": "thr_1",
                "approvalId": "apr_7",
                "command": "pnpm run deploy:prod",
            },
        }
    )
    assert appr is not None
    assert appr.event_type == "agent.approval_required"
    assert appr.priority == "high"
    assert appr.reading_mode == "verbatim"
    assert appr.voice_profile_id == "alerts"
    assert "pnpm run deploy:prod" in appr.text


def test_antigravity_and_atlas_ecosystem_adapter():
    ev = adapt_ecosystem_event(
        {
            "ontos_event_id": "ontos_88",
            "source": "atlas",
            "agent": "atlas-orchestrator",
            "kind": "task_completed",
            "summary": "Daily market research brief is ready.",
            "delivery_policy": "mobile_only",
        }
    )
    assert ev is not None
    assert ev.source_id == "atlas"
    assert ev.voice_profile_id == "atlas"
    assert ev.event_type == "agent.task_completed"
    assert ev.routing is not None
    assert ev.routing.delivery_policy == "mobile_only"
    assert ev.routing.dedup_key == "ontos:ontos_88"
