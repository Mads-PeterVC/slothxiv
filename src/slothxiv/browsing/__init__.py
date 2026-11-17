"""Framework-independent research browsing and explicit user read state."""

from typing import Annotated, Literal

from pydantic import Field

from slothxiv.evaluation import EvaluationRecord
from slothxiv.models import Model, NonEmpty, RetrievalWindow, UTCDateTime


class BrowseQuery(Model):
    profile_name: NonEmpty
    lookback_days: Annotated[int, Field(strict=True, gt=0, le=365000)]
    min_score: Annotated[int, Field(strict=True, ge=0, le=100)] | None = None


class ReadStatus(Model):
    source: NonEmpty
    source_id: NonEmpty
    is_read: Annotated[bool, Field(strict=True)] = False
    updated_at: UTCDateTime | None = None


class BrowserEntry(Model):
    evaluation: EvaluationRecord
    is_read: bool


class BrowserResult(Model):
    profile_name: NonEmpty
    window: RetrievalWindow
    candidate_count: int
    missing_evaluation_count: int
    entries: tuple[BrowserEntry, ...]
    empty_reason: Literal["no_candidates", "missing_evaluations", "below_threshold"] | None = None
