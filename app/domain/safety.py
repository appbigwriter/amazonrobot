"""Small domain policies shared by assistive specialists."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class AuthorizationDecision:
    allowed: bool
    reason: str
    authorization_ref: str | None = None


class EvidencePolicy:
    """Prevent unknown/missing evidence from being presented as fact."""

    def __init__(self, *, required: bool = True) -> None:
        self.required = required

    def review(self, evidence_refs: Iterable[str]) -> AuthorizationDecision:
        refs = tuple(ref for ref in evidence_refs if ref)
        if self.required and not refs:
            return AuthorizationDecision(False, "evidence_required")
        return AuthorizationDecision(True, "evidence_present")

    def action(self, *, evidence_refs: Iterable[str], authorization_ref: str | None = None) -> AuthorizationDecision:
        evidence = self.review(evidence_refs)
        if not evidence.allowed:
            return evidence
        if not authorization_ref:
            return AuthorizationDecision(False, "explicit_authorization_required")
        return AuthorizationDecision(True, "authorized", authorization_ref)

