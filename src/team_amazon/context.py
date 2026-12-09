"""Sessão, contexto operacional e autorização server-side (SPEC-01)."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Iterable
from uuid import uuid4

from .contracts import AuthorizationError


@dataclass(frozen=True)
class AccessContext:
    operation_id: str
    account_id: str
    marketplace_id: str
    user_id: str
    permissions_version: int
    currency: str
    timezone: str


@dataclass
class Principal:
    user_id: str
    roles: set[str] = field(default_factory=set)
    active: bool = True
    operation_ids: set[str] = field(default_factory=set)
    account_ids: set[str] = field(default_factory=set)
    marketplace_ids: set[str] = field(default_factory=set)


@dataclass
class Session:
    id: str
    principal_id: str
    context: AccessContext
    status: str = "authenticated"
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime | None = None


class AuthorizationService:
    """Resolve context from persisted grants and enforce role/action scope."""

    ROLE_ACTIONS = {
        "reader": {"read"},
        "viewer": {"read"},
        "operator": {"read", "import", "prepare"},
        "reviewer": {"read", "prepare", "approve"},
        "publisher": {"read", "prepare", "approve", "execute"},
        "approver": {"read", "approve"},
        "admin": {"read", "import", "prepare", "approve", "execute", "manage_access"},
        "agent": {"read", "prepare"},
    }

    def __init__(self) -> None:
        self.principals: dict[str, Principal] = {}
        self._permission_versions: dict[str, int] = {}
        self.audit_events: list[dict] = []

    def register(self, principal: Principal) -> None:
        self.principals[principal.user_id] = principal
        self._permission_versions.setdefault(principal.user_id, 1)

    def authenticate(self, user_id: str, context: AccessContext) -> Session:
        p = self.principals.get(user_id)
        if not p or not p.active or not self._context_allowed(p, context):
            self.audit_events.append({"actor": user_id, "action": "authenticate", "result": "denied"})
            raise AuthorizationError("no_valid_grant")
        current = self._permission_versions[user_id]
        if context.permissions_version != current:
            context = AccessContext(**{**context.__dict__, "permissions_version": current})
        session = Session(str(uuid4()), user_id, context)
        self.audit_events.append({"actor": user_id, "action": "authenticate", "result": "allowed", "session_id": session.id})
        return session

    def authorize(self, subject: str, action: str, resource_context: AccessContext) -> tuple[bool, str]:
        p = self.principals.get(subject)
        if not p or not p.active or not self._context_allowed(p, resource_context):
            return False, "context_or_subject_denied"
        if resource_context.permissions_version != self._permission_versions.get(subject):
            return False, "permissions_version_stale"
        allowed = set().union(*(self.ROLE_ACTIONS.get(role, set()) for role in p.roles))
        if action not in allowed:
            return False, "role_not_allowed"
        return True, "allowed"

    def require(self, subject: str, action: str, context: AccessContext) -> None:
        allowed, reason = self.authorize(subject, action, context)
        self.audit_events.append({"actor": subject, "action": action, "result": "allowed" if allowed else "denied", "reason": reason})
        if not allowed:
            raise AuthorizationError(reason)

    def revoke(self, user_id: str) -> None:
        p = self.principals.get(user_id)
        if p:
            p.active = False
            self._permission_versions[user_id] = self._permission_versions.get(user_id, 1) + 1

    def revalidate(self, session: Session) -> bool:
        p = self.principals.get(session.principal_id)
        now = datetime.now(timezone.utc)
        return bool(p and p.active and session.status == "authenticated" and (session.expires_at is None or now < session.expires_at) and session.context.permissions_version == self._permission_versions.get(session.principal_id))

    def expire(self, session: Session) -> None:
        session.status = "expired"

    def _context_allowed(self, p: Principal, context: AccessContext) -> bool:
        return all((not values or value in values) for values, value in ((p.operation_ids, context.operation_id), (p.account_ids, context.account_id), (p.marketplace_ids, context.marketplace_id)))

