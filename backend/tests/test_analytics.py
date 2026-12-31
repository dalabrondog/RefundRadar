"""Synthetic parser fixtures + independent checks against the actual pinned release."""
from copy import deepcopy
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from app.core.config import Settings
from app.main import create_app
from app.services.analytics import AnalyticsService, DEFAULT_DATA, percent
from app.services.analytics_ingestion import normalize, read_source, slug, number, IngestionError, AGG, MAP
from app.services.errors import DomainError

REV = "a" * 40  # Explicitly synthetic fixture revision, not a genuine source claim.


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"success": True, "code": "SUCCESS", "data": data}), encoding="utf-8")


@pytest.fixture
def source(tmp_path):
    (tmp_path / "LICENSE").write_bytes((DEFAULT_DATA / "LICENSE").read_bytes())
    for (year, quarter), multiplier in zip([(2019, 4), (2020, 1), (2020, 4), (2021, 1)], [1, 2, 3, 4]):
        def metric(n):
            return [{"type": "TOTAL", "count": n * multiplier, "amount": n * multiplier * 10}]
        def categories(n):
            return {"transactionData": [{"name": name, "paymentInstruments": [{"type": "TOTAL", "count": n * multiplier}]} for name in ("Retail", "P2P")]}
        write(tmp_path / AGG / str(year) / f"{quarter}.json", categories(5))
        write(tmp_path / MAP / str(year) / f"{quarter}.json", {"hoverDataList": [{"name": "karnataka", "metric": metric(6)}, {"name": "maharashtra", "metric": metric(4)}]})
        for state, n in [("karnataka", 3), ("maharashtra", 2)]:
            write(tmp_path / AGG / "state" / state / str(year) / f"{quarter}.json", categories(n))
            write(tmp_path / MAP / "state" / state / str(year) / f"{quarter}.json", {"hoverDataList": [{"name": "north district", "metric": metric(n)}, {"name": "south district", "metric": metric(n)}]})
    return tmp_path


@pytest.fixture
def built(source):
    data = normalize(source, REV, "2026-12-27T00:00:00+00:00")
    target = source / "processed"
    target.mkdir()
    raw = data.model_dump_json().encode()
    (target / "pulse.json").write_bytes(raw)
    (target / "LICENSE").write_bytes((source / "LICENSE").read_bytes())
    (target / "manifest.json").write_text(json.dumps({"revision": REV, "processed_sha256": hashlib.sha256(raw).hexdigest()}))
    return AnalyticsService(target)


def test_normalization_precision_provenance_and_no_double_count(built):
    data = built.dataset
    assert data.metadata.source_files == 24
    assert len(data.metadata.source_hashes) == 24
    assert data.metadata.license == "CDLA-Permissive-2.0"
    summary = built.summary(2021, 1)
    assert summary.metrics.count == 40 and summary.metrics.value_inr == "400"
    assert summary.metrics.average_inr == "10.00"
    # The dataset also holds categories, two states and four districts. They are
    # NOT added to the national sum a second time.
    assert built.summary(2021, 1, "karnataka").metrics.count == 24
    assert data.metadata.district_reconciliation_differences == 0


def test_growth_calendar_gap_and_zero_denominator(built):
    assert built.summary(2020, 1).qoq.count_percent == "100.00"
    assert built.summary(2020, 4).qoq.count_percent is None
    assert built.summary(2020, 4).yoy.count_percent == "200.00"
    assert built.summary(2019, 4).yoy.value_percent is None
    assert percent(0, 20) == "-100.00"
    assert percent(20, 0) is None and percent(None, 1) is None
    trends = built.trends(2021, 1)
    missing = next(t for t in trends if t.period.id == "2020-Q2")
    assert missing.count is None and missing.value_inr is None and not missing.available


def test_category_counts_missing_values_and_shares(built):
    cats = built.categories(2021, 1, "karnataka")
    assert len(cats) == 2 and all(c.value_inr is None for c in cats)
    assert sum(Decimal(c.share_percent) for c in cats) == 100


def test_geography_rankings_and_independent_district_ids(built):
    assert slug("Andaman & Nicobar Islands") == "andaman-nicobar-islands"
    assert built.rankings(2021, 1)[0].id == "karnataka"
    districts = built.rankings(2021, 1, "karnataka", "value_inr")
    assert all(r.id.startswith("karnataka:") for r in districts)
    assert sum(r.count for r in districts) == 24
    assert built.rankings(2021, 1, "maharashtra")[0].id != districts[0].id


@pytest.mark.parametrize("value", [True, -1, "100", Decimal("NaN"), Decimal("Infinity"), Decimal("1.5")])
def test_invalid_counts_rejected(value):
    with pytest.raises(IngestionError):
        number(value, True)


def test_decimal_values_and_missing_are_not_zero():
    assert number(Decimal("12345678901234.123456")) == "12345678901234.123456"
    assert number(None) is None
    assert number(0, True) == 0


@pytest.mark.parametrize("content", ["not json", '{"data":{}}', '{"success":true,"code":"SUCCESS","data":{},"data":{}}'])
def test_malformed_and_duplicate_json_keys(tmp_path, content):
    path = tmp_path / "bad.json"; path.write_text(content)
    with pytest.raises(IngestionError): read_source(path)


def test_missing_files_and_expected_source_inventory(source):
    with pytest.raises(IngestionError): read_source(source / "missing.json")
    paths = [p.relative_to(source).as_posix() for p in source.glob("data/**/*.json")]
    (source / AGG / "2019/4.json").unlink()
    with pytest.raises(IngestionError): normalize(source, REV, "2026-12-27", expected_paths=paths)
    with pytest.raises(IngestionError): normalize(source, REV, "2026-12-27")


def test_duplicate_geography_and_mismatched_counts(source):
    path = source / MAP / "2019/4.json"
    value = json.loads(path.read_text())
    value["data"]["hoverDataList"].append(deepcopy(value["data"]["hoverDataList"][0]))
    path.write_text(json.dumps(value))
    with pytest.raises(IngestionError, match="Duplicate geographical"): normalize(source, REV, "2026-12-27")
    value["data"]["hoverDataList"].pop()
    value["data"]["hoverDataList"][0]["metric"][0]["count"] += 1
    path.write_text(json.dumps(value))
    with pytest.raises(IngestionError, match="reconcile"): normalize(source, REV, "2026-12-27")


def test_missing_metrics_stay_null(source):
    path = source / MAP / "2019/4.json"
    value = json.loads(path.read_text()); del value["data"]["hoverDataList"][0]["metric"][0]["amount"]
    path.write_text(json.dumps(value))
    data = normalize(source, REV, "2026-12-27")
    row = next(r for r in data.aggregates if r.level == "national" and r.year == 2019)
    assert row.value_inr is None and row.count == 10 and row.average_inr is None


def test_absent_districts_and_changed_totals_are_reported(source):
    (source / MAP / "state/karnataka/2019/4.json").unlink()
    data = normalize(source, REV, "2026-12-27")
    assert not any(r.level == "district" and r.state_id == "karnataka" and r.year == 2019 for r in data.aggregates)
    path = source / MAP / "state/karnataka/2020/1.json"
    d = json.loads(path.read_text()); d["data"]["hoverDataList"][0]["metric"][0]["count"] += 1; path.write_text(json.dumps(d))
    assert normalize(source, REV, "2026-12-27").metadata.district_reconciliation_differences == 1


def test_corrupt_processed_dataset_fails_closed(built):
    (built.folder / "pulse.json").write_text("{}")
    with pytest.raises(DomainError) as error: built.summary(2021, 1)
    assert error.value.status_code == 503


def test_missing_dataset_does_not_break_process_health(tmp_path):
    client = TestClient(create_app(Settings(_env_file=None, storage_mode="memory"), analytics_service=AnalyticsService(tmp_path)))
    assert client.get("/api/v1/health").status_code == 200
    assert client.get("/api/v1/analytics/metadata").status_code == 503


def test_typed_api_filters_provenance_and_scope_separation(built):
    client = TestClient(create_app(Settings(_env_file=None, storage_mode="memory"), analytics_service=built))
    before = client.get("/api/v1/workspace").json()
    sandbox = client.get("/api/v1/sandbox/orders").json()
    prefix = "/api/v1/analytics"
    for endpoint in ("summary", "trends", "categories", "states"):
        assert client.get(prefix + "/" + endpoint, params={"year": 2021, "quarter": 1}).status_code == 200
    assert client.get(prefix + "/districts?year=2021&quarter=1&state=karnataka").status_code == 200
    comparison = client.get(prefix + "/compare?year=2021&quarter=1&states=karnataka&states=maharashtra").json()
    assert len(comparison["rows"]) == 2
    assert client.get(prefix + "/compare?year=2021&quarter=1&states=karnataka&states=karnataka").status_code == 422
    assert client.get(prefix + "/compare?year=2021&quarter=1&states=india&states=karnataka").status_code == 404
    assert client.get(prefix + "/summary?year=2021&quarter=4").status_code == 404
    assert client.get(prefix + "/summary?year=2021&quarter=0").status_code == 422
    assert client.get(prefix + "/states?year=2021&quarter=1&metric=refund_rate").status_code == 422
    assert client.get(prefix + "/summary?year=2021&quarter=1&state=unknown").status_code == 404
    assert len(client.get(prefix + "/periods").json()) == 4
    meta = client.get(prefix + "/metadata").json()
    assert meta["revision"] == REV and meta["scope"] == "phonepe_public_aggregates"
    assert "source_hashes" not in meta
    assert "Community Data License" in meta["license_text"]
    assert "Community Data License" in client.get(prefix + "/license").text
    assert client.get("/api/v1/workspace").json() == before
    assert client.get("/api/v1/sandbox/orders").json() == sandbox


def test_actual_pinned_release_coverage_and_statistics():
    service = AnalyticsService()
    meta = service.dataset.metadata
    assert meta.revision == "1239e9fa2c930c9a985c8bc9ab7d68da23e0b71c"
    assert meta.periods[0].id == "2018-Q1" and meta.periods[-1].id == "2026-Q3"
    assert len(meta.periods) == 35 and len(meta.states) == 36 and meta.source_files == 2590
    assert service.summary(2026, 3).metrics.count == 40371005013
    assert service.summary(2026, 3, "karnataka").metrics.value_inr == "5386018642650.922"
    assert service.rankings(2026, 3, "karnataka")[0].count == 2281897410
    assert len(meta.source_hashes) == 2590 and meta.district_reconciliation_differences == 0
    assert meta.district_value_differences_over_paise == 205
    assert meta.district_value_max_difference_inr == "0.304378"
