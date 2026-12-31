"""Offline ETL for one pinned official PhonePe Pulse transaction release."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import hashlib
import json
from pathlib import Path
import re
from app.models.analytics import Aggregate, Category, Dataset, Metadata, Period, Region

AGG = "data/aggregated/transaction/country/india"
MAP = "data/map/transaction/hover/country/india"


class IngestionError(ValueError):
    pass


def slug(value):
    result = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")
    if not result:
        raise IngestionError("Empty geographical identifier")
    return result


def period(year, quarter):
    return Period(year=year, quarter=quarter, id=f"{year}-Q{quarter}")


def number(value, count=False):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, Decimal)):
        raise IngestionError("Metrics must be JSON numbers, not strings or booleans")
    n = Decimal(value)
    if not n.is_finite() or n < 0 or (count and n != n.to_integral_value()):
        raise IngestionError("Invalid negative/nonfinite/fractional metric")
    return int(n) if count else format(n, "f")


def average(value, count):
    return format((Decimal(value) / count).quantize(Decimal(".01"), rounding=ROUND_HALF_UP), "f") if value is not None and count else None


def read_source(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise IngestionError(f"Duplicate JSON key: {key}")
            result[key] = value
        return result
    try:
        result = json.loads(path.read_text(encoding="utf-8"), parse_float=Decimal, object_pairs_hook=unique)
        if not isinstance(result, dict) or result.get("success") is not True or result.get("code") != "SUCCESS" or not isinstance(result.get("data"), dict):
            raise IngestionError("Invalid Pulse envelope")
        return result["data"]
    except (OSError, json.JSONDecodeError, InvalidOperation) as error:
        raise IngestionError(f"Unreadable or malformed source: {path.name}") from error


def total(metrics):
    if not isinstance(metrics, list) or len(metrics) != 1 or not isinstance(metrics[0], dict) or metrics[0].get("type") != "TOTAL":
        raise IngestionError("Expected exactly one TOTAL instrument")
    m = metrics[0]
    return number(m.get("count"), True), number(m.get("amount"))


def normalize(root: Path, revision: str, retrieved_at: str, expected_paths=None):
    paths = sorted([*root.glob(AGG + "/**/*.json"), *root.glob(MAP + "/**/*.json")])
    if not paths:
        raise IngestionError("No official transaction source files found")
    relative = [p.relative_to(root).as_posix() for p in paths]
    if expected_paths is not None and set(relative) != set(expected_paths):
        raise IngestionError("Source checkout is incomplete or contains unexpected transaction files")
    rows, categories, keys, category_keys = [], [], set(), set()
    states, national_periods, hashes = {}, set(), {}
    for path, rel in zip(paths, relative):
        match = re.fullmatch(r"data/(aggregated/transaction|map/transaction/hover)/country/india/(?:state/([^/]+)/)?([0-9]{4})/([1-4])\.json", rel)
        if not match:
            raise IngestionError(f"Unexpected transaction source path: {rel}")
        kind, state, year, quarter = match.groups()
        year, quarter = int(year), int(quarter)
        if not 2018 <= year <= 2100:
            raise IngestionError("Unsupported source year")
        sid = slug(state) if state else "india"
        data = read_source(path)
        hashes[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
        if kind.startswith("aggregated"):
            if "transactionData" not in data:
                raise IngestionError("Category field missing from source schema")
            source = data.get("transactionData")
            if source is None:
                continue  # Published missing dataset: never substitute zeros.
            if not isinstance(source, list) or not source:
                raise IngestionError("Invalid category collection")
            for item in source:
                if not isinstance(item, dict) or not isinstance(item.get("name"), str) or not item["name"].strip():
                    raise IngestionError("Invalid category name")
                count, value = total(item.get("paymentInstruments"))
                key = (year, quarter, sid, item["name"])
                if key in category_keys:
                    raise IngestionError("Duplicate category record")
                category_keys.add(key)
                categories.append(Category(year=year, quarter=quarter, region_id=sid, name=item["name"], count=count, value_inr=value, source_path=rel))
        else:
            if "hoverDataList" not in data:
                raise IngestionError("Geographical field missing from source schema")
            source = data.get("hoverDataList")
            if source is None:
                continue
            if not isinstance(source, list) or not source:
                raise IngestionError("Invalid geographical collection")
            if not state:
                national_periods.add((year, quarter))
            for item in source:
                if not isinstance(item, dict) or not isinstance(item.get("name"), str):
                    raise IngestionError("Invalid geographical record")
                rid = slug(item["name"])
                name = item["name"].strip().title()
                level = "district" if state else "state"
                rid = sid + ":" + rid if state else rid
                count, value = total(item.get("metric"))
                key = (year, quarter, level, rid)
                if key in keys:
                    raise IngestionError("Duplicate geographical record")
                keys.add(key)
                if not state:
                    states[rid] = name
                rows.append(Aggregate(year=year, quarter=quarter, level=level, region_id=rid, name=name, state_id=sid if state else None, count=count, value_inr=value, average_inr=average(value, count), source_path=rel))
    if not national_periods:
        raise IngestionError("No published state aggregates found")
    # National values are a sum of ONE mutually exclusive set of state/UT rows.
    # Never add district, category, national or top-N records to that total.
    for year, quarter in sorted(national_periods):
        group = [r for r in rows if r.level == "state" and (r.year, r.quarter) == (year, quarter)]
        count = sum(r.count for r in group) if all(r.count is not None for r in group) else None
        value = format(sum((Decimal(r.value_inr) for r in group), Decimal(0)), "f") if all(r.value_inr is not None for r in group) else None
        rows.append(Aggregate(year=year, quarter=quarter, level="national", region_id="india", name="India", count=count, value_inr=value, average_inr=average(value, count), source_path=f"{MAP}/{year}/{quarter}.json", derived=True))
    aggregate_lookup = {(r.year, r.quarter, r.region_id): r for r in rows if r.level != "district"}
    for key, aggregate in aggregate_lookup.items():
        group = [c for c in categories if (c.year, c.quarter, c.region_id) == key]
        if aggregate.level == "national" and not group:
            raise IngestionError("National category source missing for a published period")
        if group and aggregate.count is not None and all(c.count is not None for c in group):
            if sum(c.count for c in group) != aggregate.count:
                raise IngestionError(f"Category counts do not reconcile: {key}")
    if any(r.state_id not in states for r in rows if r.level == "district") or any(c.region_id not in {"india", *states} for c in categories):
        raise IngestionError("Unknown state in category/district sources")
    district_differences = 0
    value_differences = []
    for key, aggregate in aggregate_lookup.items():
        if aggregate.level != "state":
            continue
        group = [r for r in rows if r.level == "district" and (r.year, r.quarter, r.state_id) == key]
        if group and aggregate.count is not None and all(r.count is not None for r in group) and sum(r.count for r in group) != aggregate.count:
            district_differences += 1
        if group and aggregate.value_inr is not None and all(r.value_inr is not None for r in group):
            value_differences.append(abs(Decimal(aggregate.value_inr) - sum((Decimal(r.value_inr) for r in group), Decimal(0))))
    periods = [period(*p) for p in sorted(national_periods)]
    ordinals = [p.year * 4 + p.quarter - 1 for p in periods]
    missing = [period(n // 4, n % 4 + 1).id for n in range(min(ordinals), max(ordinals) + 1) if n not in ordinals]
    license_path = root / "LICENSE"
    if not license_path.is_file() or "Community Data License Agreement - Permissive - Version 2.0" not in license_path.read_text(encoding="utf-8"):
        raise IngestionError("Required official license text missing or unsupported")
    metadata = Metadata(source_url="https://github.com/PhonePe/pulse", data_url="https://www.phonepe.com/pulse/data/", revision=revision, retrieved_at=retrieved_at, license="CDLA-Permissive-2.0", license_sha256=hashlib.sha256(license_path.read_bytes()).hexdigest(), methodology="Single restated release; national values sum state/UT map records once. Categories retain source labels.", units="Counts are transactions; monetary values are INR decimal strings, not paise. Published fractional rupees are retained.", periods=periods, states=[Region(id=k, name=v) for k, v in sorted(states.items())], source_files=len(paths), source_bytes=sum(p.stat().st_size for p in paths), aggregate_rows=len(rows), category_rows=len(categories), district_reconciliation_differences=district_differences, district_value_differences_over_paise=sum(d > Decimal(".01") for d in value_differences), district_value_max_difference_inr=format(max(value_differences, default=Decimal(0)), "f"), missing_periods=missing, warnings=["PhonePe platform aggregates, not all Indian payments or UPI market totals.", "Category values are unavailable where absent in the source; never inferred from counts.", "District boundaries/names can change. No administrative code equivalence or constant-boundary growth is claimed.", "Refund rates, failure rates and compensation cannot be derived from these public totals."], source_hashes=hashes)
    return Dataset(metadata=metadata, aggregates=rows, categories=categories)
