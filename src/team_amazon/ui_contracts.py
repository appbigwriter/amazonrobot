"""Contratos de shell e seletor de contexto (SPEC-09/SPEC-39)."""

from dataclasses import dataclass, field

from .context import AccessContext
from .contracts import AuthorizationError


@dataclass(frozen=True)
class NavigationItem:
    key: str
    label: str
    route: str
    required_action: str = "read"


@dataclass(frozen=True)
class ShellContract:
    items: tuple[NavigationItem, ...]
    focus_restore_key: str | None = None


@dataclass(frozen=True)
class IndicatorContract:
    key: str
    label: str
    value: object
    source: str
    state: str = "available"


@dataclass(frozen=True)
class TableContract:
    columns: tuple[str, ...]
    rows: tuple[dict, ...] = ()
    loading: bool = False
    error: str | None = None


@dataclass(frozen=True)
class ReviewAction:
    key: str
    label: str
    required_action: str
    enabled: bool


@dataclass(frozen=True)
class MetricCard:
    value: object
    quality_state: str
    unit: str
    source: str
    period: str
    refreshed_at: str | None = None


@dataclass(frozen=True)
class DiffViewer:
    before: dict
    after: dict
    revision: str
    evidence_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class ActionButton:
    capability: str
    pending: bool = False
    reason_disabled: str | None = None


@dataclass(frozen=True)
class RecoveryState:
    visible_blocks: tuple[str, ...]
    failed_blocks: tuple[str, ...] = ()
    retry_key: str | None = None


@dataclass
class ContextSelector:
    context: AccessContext
    generation: int = 1
    pending: bool = False
    selected_product_id: str | None = None

    def request(self, context: AccessContext) -> None:
        if context.user_id != self.context.user_id:
            raise AuthorizationError("different_subject")
        self.pending = True

    def confirm(self, context: AccessContext) -> AccessContext:
        if context.user_id != self.context.user_id:
            raise AuthorizationError("different_subject")
        self.context = context
        self.generation += 1
        self.pending = False
        self.selected_product_id = None
        return self.context

    def require_product(self) -> str:
        if not self.selected_product_id:
            raise ValueError("product_selection_required_after_context_change")
        return self.selected_product_id

