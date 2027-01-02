"""Read-only processed public data. No ledger, database or provider dependency."""
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
from pathlib import Path
from threading import RLock
from app.models.analytics import Dataset, Metrics, Growth, Region, Summary, Trend, Ranking
from app.services.analytics_ingestion import period
from app.services.errors import DomainError

DEFAULT_DATA = Path(__file__).resolve().parents[3] / "data/phonepe"


def percent(current, previous):
    if current is None or previous is None or Decimal(previous) == 0:
        return None
    return format(((Decimal(current) - Decimal(previous)) / Decimal(previous) * 100).quantize(Decimal(".01"), rounding=ROUND_HALF_UP), "f")


class AnalyticsService:
    def __init__(self, folder=DEFAULT_DATA):
        self.folder = Path(folder)
        self._dataset = None
        self._lock = RLock()

    @property
    def dataset(self):
        with self._lock:
            return self._load_dataset()

    def _load_dataset(self):
        if self._dataset is None:
            try:
                raw = (self.folder / "pulse.json").read_bytes()
                manifest = json.loads((self.folder / "manifest.json").read_text())
                if hashlib.sha256(raw).hexdigest() != manifest["processed_sha256"]:
                    raise ValueError("Processed checksum mismatch")
                dataset = Dataset.model_validate_json(raw)
                if dataset.metadata.revision != manifest["revision"] or hashlib.sha256((self.folder / "LICENSE").read_bytes()).hexdigest() != dataset.metadata.license_sha256:
                    raise ValueError("Provenance mismatch")
                del raw
                # Keep one validated snapshot. Reuse repeated labels/paths instead
                # of retaining copies on thousands of aggregate rows. Money/nulls
                # and the hashed source bytes are never rewritten.
                shared = {}
                for row in [*dataset.aggregates, *dataset.categories]:
                    for field in ("region_id", "name", "source_path", "state_id", "level"):
                        value = getattr(row, field, None)
                        if isinstance(value, str):
                            setattr(row, field, shared.setdefault(value, value))
                self._dataset = dataset
                self.processed_sha256 = manifest["processed_sha256"]
                self.lookup = {(r.year, r.quarter, r.region_id): r for r in dataset.aggregates}
                if len(self.lookup) != len(dataset.aggregates):
                    self._dataset = None
                    raise ValueError("Duplicate processed rows")
            except (OSError, ValueError, KeyError):
                self._dataset = None
                raise DomainError("analytics_unavailable", "Local PhonePe dataset is missing or invalid. Run backend/scripts/ingest_pulse.py, then restart the backend.", 503) from None
        return self._dataset

    def validate(self, year, quarter, state=None):
        metadata = self.dataset.metadata
        if not any(p.year == year and p.quarter == quarter for p in metadata.periods):
            raise DomainError("period_unavailable", "This quarter is not present in the pinned PhonePe dataset.", 404)
        rid = state or "india"
        if rid != "india" and rid not in {s.id for s in metadata.states}:
            raise DomainError("region_unavailable", "Unknown PhonePe state/UT identifier.", 404)
        row = self.lookup.get((year, quarter, rid))
        if row is None:
            raise DomainError("region_unavailable", "No published region aggregate exists for this quarter.", 404)
        return row

    def metrics(self, row):
        return Metrics(count=row.count, value_inr=row.value_inr, average_inr=row.average_inr) if row else Metrics(count=None, value_inr=None, average_inr=None)

    def growth(self, current, prior):
        def unrounded_average(row):
            return Decimal(row.value_inr) / row.count if row and row.value_inr is not None and row.count else None
        return Growth(count_percent=percent(current.count, prior.count if prior else None), value_percent=percent(current.value_inr, prior.value_inr if prior else None), average_percent=percent(unrounded_average(current), unrounded_average(prior)))

    def summary(self, year, quarter, state=None):
        row = self.validate(year, quarter, state)
        ordinal = year * 4 + quarter - 1
        previous = self.lookup.get(((ordinal - 1) // 4, (ordinal - 1) % 4 + 1, row.region_id))
        annual = self.lookup.get((year - 1, quarter, row.region_id))
        return Summary(period=period(year, quarter), region=Region(id=row.region_id, name=row.name), metrics=self.metrics(row), qoq=self.growth(row, previous), yoy=self.growth(row, annual), value_method="Sum of state/UT map aggregates, counted once" if row.level == "national" else "Published state/UT map aggregate")

    def trends(self, year, quarter, state=None):
        row = self.validate(year, quarter, state)
        start = self.dataset.metadata.periods[0]
        result = []
        for n in range(start.year * 4 + start.quarter - 1, year * 4 + quarter):
            p = period(n // 4, n % 4 + 1)
            value = self.lookup.get((p.year, p.quarter, row.region_id))
            result.append(Trend(period=p, available=value is not None, **self.metrics(value).model_dump()))
        return result

    def categories(self, year, quarter, state=None):
        row = self.validate(year, quarter, state)
        values = [c.model_copy(deep=True) for c in self.dataset.categories if (c.year, c.quarter, c.region_id) == (year, quarter, row.region_id)]
        if not values:
            raise DomainError("categories_unavailable", "No published categories exist for this region and quarter.", 404)
        for category in values:
            category.share_percent = format((Decimal(category.count) / row.count * 100).quantize(Decimal(".01"), rounding=ROUND_HALF_UP), "f") if category.count is not None and row.count else None
        return sorted(values, key=lambda c: (-(c.count or 0), c.name))

    def rankings(self, year, quarter, state=None, metric="count"):
        self.validate(year, quarter, state)
        level = "district" if state else "state"
        values = [r for r in self.dataset.aggregates if (r.year, r.quarter, r.level) == (year, quarter, level) and (not state or r.state_id == state)]
        if not values:
            raise DomainError("districts_unavailable", "District data is not published for this state and quarter.", 404)
        values.sort(key=lambda r: (getattr(r, metric) is None, -Decimal(getattr(r, metric) or 0), r.name))
        return [Ranking(id=r.region_id, name=r.name, rank=i + 1, source_path=r.source_path, **self.metrics(r).model_dump()) for i, r in enumerate(values)]
