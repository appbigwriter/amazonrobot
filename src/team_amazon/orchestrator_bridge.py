"""Thin bridge to the assistive orchestrator without exposing runtime internals."""

from typing import Any, Mapping

from app.orchestrator import Orchestrator


class OrchestratorBridge:
    def __init__(self) -> None:
        self._orchestrator = Orchestrator()

    def receive(self, command: Mapping[str, Any]) -> dict[str, Any]:
        return self._orchestrator.receive(command)

