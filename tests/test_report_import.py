from decimal import Decimal

import pytest

from team_amazon.report_import import ReportImportError, parse_business_report


def test_parse_bom_normalizes_headers_and_preserves_missing_vs_zero():
    report = "\ufeffSKU,Date,Page Views,orders,revenue,currency\nA-1,2026-01-02,0,2,10.50,brl\nA-2,2026-01-03,,0,,\n"
    parsed = parse_business_report(report)
    assert parsed["period"] == {"start": "2026-01-02", "end": "2026-01-03"}
    assert parsed["rows"][0]["page_views"] == Decimal("0")
    assert parsed["rows"][1]["orders"] == Decimal("0")
    assert "page_views" not in parsed["rows"][1]
    assert "revenue" not in parsed["rows"][1]
    assert parsed["rows"][0]["currency"] == "BRL"
    assert len(parsed["checksum"]) == 64


def test_requires_sku_date_and_metric_header():
    with pytest.raises(ReportImportError) as error:
        parse_business_report("sku,date\nA-1,2026-01-01\n")
    assert error.value.code == "metric_header"
    with pytest.raises(ReportImportError) as error:
        parse_business_report("sku,sessions\nA-1,1\n")
    assert error.value.code == "required_header"


@pytest.mark.parametrize("value,code", [("-1", "negative_number"), ("NaN", "non_finite_number"), ("Infinity", "non_finite_number"), ("abc", "invalid_number")])
def test_rejects_invalid_numbers(value, code):
    with pytest.raises(ReportImportError) as error:
        parse_business_report(f"sku,date,sessions\nA-1,2026-01-01,{value}\n")
    assert error.value.code == code


def test_counts_are_integers_and_numbers_have_magnitude_limit():
    with pytest.raises(ReportImportError) as error:
        parse_business_report("sku,date,sessions\nA-1,2026-01-01,1.5\n")
    assert error.value.code == "fractional_count"
    with pytest.raises(ReportImportError) as error:
        parse_business_report("sku,date,revenue\nA-1,2026-01-01,1e16\n")
    assert error.value.code == "number_too_large"
    with pytest.raises(ReportImportError) as error:
        parse_business_report("sku,date,orders\n" + ("A" * 201) + ",2026-01-01,1\n")
    assert error.value.code == "sku_too_long"


def test_rejects_duplicate_rows_bad_dates_and_malformed_shape():
    with pytest.raises(ReportImportError) as error:
        parse_business_report("sku,date,orders\nA-1,2026-01-01,1\nA-1,2026-01-01,2\n")
    assert error.value.code == "duplicate_row"
    with pytest.raises(ReportImportError) as error:
        parse_business_report("sku,date,orders\nA-1,01/01/2026,1\n")
    assert error.value.code == "invalid_date"
    with pytest.raises(ReportImportError) as error:
        parse_business_report("sku,date,orders\nA-1,2026-01-01\n")
    assert error.value.code == "column_count"


def test_limits_and_blank_rows_are_explicit():
    with pytest.raises(ReportImportError) as error:
        parse_business_report("sku,date,orders\nA-1,2026-01-01,1\n", max_rows=0)
    assert error.value.code == "too_many_rows"
    parsed = parse_business_report("sku,date,orders\n\nA-1,2026-01-01,1\n")
    assert parsed["warnings"] == ["blank_row:2"]

