from __future__ import annotations

import hmac
import time
from collections import defaultdict, deque
from dataclasses import dataclass

from phone_runtime.contracts import PRIORITY_RANK, Priority, SpeechEvent


@dataclass(frozen=True)
class TokenPolicy:
    token: str
    client_id: str
    scopes: frozenset[str]
    max_priority: Priority = "normal"
    allow_interrupt: bool = False
    allowed_sources: frozenset[str] | None = None  # None = any source


class PolicyError(Exception):
    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


class PolicyEngine:
    """Authenticates pairing tokens, enforces priority & interrupt bounds, and rate-limits."""

    def __init__(
        self,
        admin_token: str,
        rate_limit_per_minute: int = 120,
        extra_tokens: list[TokenPolicy] | None = None,
    ) -> None:
        self._rate_limit_per_minute = rate_limit_per_minute
        self._policies: list[TokenPolicy] = [
            TokenPolicy(
                token=admin_token,
                client_id="local-operator",
                scopes=frozenset({"read", "speak", "control", "admin"}),
                max_priority="critical",
                allow_interrupt=True,
                allowed_sources=None,
            )
        ]
        if extra_tokens:
            self._policies.extend(extra_tokens)
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def register_token(self, policy: TokenPolicy) -> None:
        self._policies.append(policy)

    def revoke_client(self, client_id: str) -> int:
        before = len(self._policies)
        self._policies = [p for p in self._policies if p.client_id != client_id]
        return before - len(self._policies)

    def authenticate(self, raw_token: str | None, required_scope: str) -> TokenPolicy:
        if not raw_token:
            raise PolicyError(401, "UNAUTHORIZED", "Missing Bearer pairing token.")
        matched: TokenPolicy | None = None
        for policy in self._policies:
            if hmac.compare_digest(policy.token, raw_token):
                matched = policy
                break
        if matched is None:
            raise PolicyError(401, "INVALID_TOKEN", "Invalid pairing token.")
        if required_scope not in matched.scopes and "admin" not in matched.scopes:
            raise PolicyError(
                403,
                "INSUFFICIENT_SCOPE",
                f"Token lacks required scope '{required_scope}'.",
            )
        return matched

    def authorize_event(self, policy: TokenPolicy, event: SpeechEvent) -> None:
        if policy.allowed_sources is not None and event.source_id not in policy.allowed_sources:
            raise PolicyError(
                403,
                "UNAUTHORIZED_SOURCE",
                f"Client '{policy.client_id}' is not authorized for source '{event.source_id}'.",
            )
        if PRIORITY_RANK[event.priority] > PRIORITY_RANK[policy.max_priority]:
            raise PolicyError(
                403,
                "PRIORITY_ESCALATION_DENIED",
                f"Token scope permits max priority '{policy.max_priority}', got '{event.priority}'.",
            )
        if event.interrupt_policy != "none" and not policy.allow_interrupt:
            raise PolicyError(
                403,
                "INTERRUPT_DENIED",
                "Token scope does not permit playback interruption.",
            )
        self._check_rate_limit(event.source_id)

    def _check_rate_limit(self, source_id: str) -> None:
        now = time.monotonic()
        window = self._hits[source_id]
        cutoff = now - 60.0
        while window and window[0] < cutoff:
            window.popleft()
        if len(window) >= self._rate_limit_per_minute:
            raise PolicyError(
                429,
                "RATE_LIMITED",
                f"Source '{source_id}' exceeded {self._rate_limit_per_minute} requests/minute.",
            )
        window.append(now)
