"""Contratos comuns de comandos e respostas.

Todos os comandos carregam correlação e contexto; IDs fornecidos pelo cliente
não substituem a autorização no servidor.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Generic, TypeVar
from uuid import uuid4

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .context import AccessContext

T = TypeVar("T")


class DomainError(Exception):
    """Erro esperado, seguro para retornar ao cliente."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


class AuthorizationError(DomainError):
    def __init__(self, reason: str = "not_allowed"):
        super().__init__(reason, "Ação não autorizada para o contexto atual.")


class ConflictError(DomainError):
    def __init__(self, message: str = "Recurso foi alterado por outra operação."):
        super().__init__("conflict", message)


@dataclass(frozen=True)
class CommandEnvelope(Generic[T]):
    payload: T
    context: AccessContext
    correlation_id: str = field(default_factory=lambda: str(uuid4()))
    expected_version: int | None = None


@dataclass(frozen=True)
class ServiceResponse(Generic[T]):
    result: T | None
    warnings: tuple[str, ...] = ()
    impediments: tuple[str, ...] = ()
    correlation_id: str | None = None

