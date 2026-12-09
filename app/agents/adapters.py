"""Provider adapters; the only shipped adapter is local assisted/fixture mode."""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Mapping


class AssistedAdapter:
    """Read-only adapter over supplied records. It never performs network I/O."""

    mode = "assisted"

    def __init__(self, records: Mapping[str, Any] | None = None) -> None:
        self._records = deepcopy(dict(records or {}))

    def get(self, key: str, default: Any = None) -> Any:
        return deepcopy(self._records.get(key, default))

    def snapshot(self) -> dict[str, Any]:
        return deepcopy(self._records)


class FixtureStore(AssistedAdapter):
    """Named alias to make fixture provenance explicit in tests and reports."""

    mode = "fixture"

