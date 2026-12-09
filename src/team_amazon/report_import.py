"""Strict import of operational business reports (offline, no DB writes)."""

from __future__ import annotations

import csv
import io
import re
from datetime import date
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from typing import Any


MAX_REPORT_BYTES = 5_000_000
MAX_REPORT_ROWS = 50_000
MAX_SKU_LENGTH = 200
MAX_ABS_NUMBER = Decimal("1e15")
REQUIRED_COLUMNS = {"sku", "date"}
METRIC_COLUMNS = {"sessions", "page_views", "orders", "units_ordered", "revenue"}
ALLOWED_COLUMNS = REQUIRED_COLUMNS | METRIC_COLUMNS | {"currency"}
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class ReportImportError(ValueError):
    """A report is rejected before it can become evidence or metrics."""

    def __init__(self, code: str, message: str, *, line: int | None = None):
        super().__init__(message)
        self.code = code
        self.line = line


def _header(value: str) -> str:
    normalized = value.strip().lower().replace("-", "_").replace(" ", "_")
    normalized = re.sub(r"_+", "_", normalized)
    return normalized


def _number(value: str, *, line: int, column: str, max_abs_number: Decimal) -> Decimal | int:
    try:
        number = Decimal(value.strip())
    except (InvalidOperation, ValueError):
        raise ReportImportError("invalid_number", f"Número inválido em {column}.", line=line) from None
    if not number.is_finite():
        raise ReportImportError("non_finite_number", f"Número não finito em {column}.", line=line)
    if number < 0:
        raise ReportImportError("negative_number", f"Número negativo em {column}.", line=line)
    if number > max_abs_number:
        raise ReportImportError("number_too_large", f"Número excede o limite permitido em {column}.", line=line)
    if column in {"sessions", "page_views", "orders", "units_ordered"}:
        if number != number.to_integral_value():
            raise ReportImportError("fractional_count", f"Contagem fracionária em {column}.", line=line)
        return int(number)
    return number


def parse_business_report(text: str, *, max_rows: int = MAX_REPORT_ROWS, max_bytes: int = MAX_REPORT_BYTES, max_sku_length: int = MAX_SKU_LENGTH, max_abs_number: Decimal | int | str = MAX_ABS_NUMBER) -> dict[str, Any]:
    """Parse a strict CSV report while preserving missing metrics.

    ``rows`` contains ISO date strings and ``Decimal`` metric values. Empty
    metric cells are omitted; an explicit ``0`` remains ``Decimal(0)``.
    """
    if not isinstance(text, str):
        raise ReportImportError("text_required", "O relatório deve ser texto UTF-8.")
    try:
        size = len(text.encode("utf-8"))
    except UnicodeEncodeError:
        raise ReportImportError("invalid_utf8", "O relatório não pode ser codificado como UTF-8.") from None
    if size > max_bytes:
        raise ReportImportError("file_too_large", "O relatório excede o tamanho máximo permitido.")
    if "\x00" in text:
        raise ReportImportError("nul_byte", "CSV não pode conter byte NUL.")
    try:
        numeric_limit = Decimal(str(max_abs_number))
    except (InvalidOperation, ValueError):
        raise ReportImportError("invalid_numeric_limit", "Limite numérico inválido.") from None
    if not numeric_limit.is_finite() or numeric_limit < 0:
        raise ReportImportError("invalid_numeric_limit", "Limite numérico inválido.")

    checksum = sha256(text.encode("utf-8")).hexdigest()
    source = text[1:] if text.startswith("\ufeff") else text
    reader = csv.reader(io.StringIO(source, newline=""), strict=True)
    try:
        raw_headers = next(reader)
    except StopIteration:
        raise ReportImportError("empty_report", "O relatório está vazio.") from None
    except csv.Error as exc:
        raise ReportImportError("malformed_csv", "CSV malformado no cabeçalho.") from exc

    headers = [_header(value) for value in raw_headers]
    if any(not value for value in headers):
        raise ReportImportError("blank_header", "Cabeçalho vazio não é permitido.", line=1)
    if len(set(headers)) != len(headers):
        raise ReportImportError("duplicate_header", "Cabeçalhos duplicados após normalização.", line=1)
    unknown = sorted(set(headers) - ALLOWED_COLUMNS)
    if unknown:
        raise ReportImportError("unknown_header", f"Coluna não suportada: {unknown[0]}.", line=1)
    missing = REQUIRED_COLUMNS - set(headers)
    if missing:
        raise ReportImportError("required_header", f"Coluna obrigatória ausente: {sorted(missing)[0]}.", line=1)
    if not (set(headers) & METRIC_COLUMNS):
        raise ReportImportError("metric_header", "Ao menos uma coluna de métrica é obrigatória.", line=1)

    rows: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    dates: list[date] = []
    warnings: list[str] = []
    physical_line = 1
    try:
        for raw_row in reader:
            physical_line += 1
            if not raw_row or all(not cell.strip() for cell in raw_row):
                warnings.append(f"blank_row:{physical_line}")
                continue
            if len(rows) >= max_rows:
                raise ReportImportError("too_many_rows", "O relatório excede o número máximo de linhas.", line=physical_line)
            if len(raw_row) != len(headers):
                raise ReportImportError("column_count", "Quantidade de campos diferente do cabeçalho.", line=physical_line)
            raw = dict(zip(headers, raw_row))
            sku = raw["sku"].strip()
            if not sku:
                raise ReportImportError("blank_sku", "SKU não pode ser vazio.", line=physical_line)
            if len(sku) > max_sku_length:
                raise ReportImportError("sku_too_long", "SKU excede o tamanho máximo permitido.", line=physical_line)
            date_text = raw["date"].strip()
            if not _DATE_RE.fullmatch(date_text):
                raise ReportImportError("invalid_date", "Data deve usar o formato ISO YYYY-MM-DD.", line=physical_line)
            try:
                parsed_date = date.fromisoformat(date_text)
            except ValueError:
                raise ReportImportError("invalid_date", "Data ISO inválida.", line=physical_line) from None
            key = (sku, date_text)
            if key in seen:
                raise ReportImportError("duplicate_row", "SKU e data duplicados.", line=physical_line)
            seen.add(key)
            row: dict[str, Any] = {"sku": sku, "date": date_text}
            for column in METRIC_COLUMNS:
                value = raw.get(column, "").strip()
                if value != "":
                    row[column] = _number(value, line=physical_line, column=column, max_abs_number=numeric_limit)
            if not (set(row) & METRIC_COLUMNS):
                raise ReportImportError("missing_metric", "Cada linha precisa de ao menos uma métrica.", line=physical_line)
            if "currency" in headers:
                currency = raw["currency"].strip()
                if currency:
                    if not re.fullmatch(r"[A-Za-z]{3}", currency):
                        raise ReportImportError("invalid_currency", "Moeda deve ser um código de três letras.", line=physical_line)
                    row["currency"] = currency.upper()
            rows.append(row)
            dates.append(parsed_date)
    except csv.Error as exc:
        raise ReportImportError("malformed_csv", "CSV malformado.", line=physical_line) from exc

    if not rows:
        raise ReportImportError("empty_data", "O relatório não contém linhas de dados.")
    return {
        "rows": rows,
        "period": {"start": min(dates).isoformat(), "end": max(dates).isoformat()},
        "checksum": checksum,
        "warnings": warnings,
    }


__all__ = ["MAX_ABS_NUMBER", "MAX_REPORT_BYTES", "MAX_REPORT_ROWS", "MAX_SKU_LENGTH", "ReportImportError", "parse_business_report"]

