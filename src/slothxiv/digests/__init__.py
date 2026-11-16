"""Structured digest snapshots, independent of delivery and user read state."""

from typing import Annotated, Literal

from pydantic import Field, JsonValue, model_validator

from slothxiv.evaluation import EvaluationRecord
from slothxiv.models import Model, NonEmpty, RetrievalWindow, UTCDateTime


class Digest(Model):
    digest_id: NonEmpty
    profile_name: NonEmpty
    profile_snapshot: dict[str, JsonValue]
    agent_identity: dict[str, str | int]
    window: RetrievalWindow
    created_at: UTCDateTime
    stored_only: bool
    include_seen: bool
    candidate_count: Annotated[int, Field(strict=True, ge=0)]
    missing_evaluation_count: Annotated[int, Field(strict=True, ge=0)]
    retrieval_run_id: str | None = None
    evaluation_run_id: str | None = None
    entries: tuple[EvaluationRecord, ...]

    @model_validator(mode="after")
    def coherent_entries(self) -> "Digest":
        ids = [entry.paper.paper_id for entry in self.entries]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate digest paper")
        if len(ids) + self.missing_evaluation_count > self.candidate_count:
            raise ValueError("digest counts exceed candidate count")
        for entry in self.entries:
            result = entry.response.result
            if (result.paper_id, result.revision) != (entry.paper.paper_id, entry.paper.revision):
                raise ValueError("digest evaluation does not match its paper")
            if not self.window.contains(entry.paper.updated_at):
                raise ValueError("digest paper is outside selection window")
        return self


class DigestRun(Model):
    digest_id: str
    profile_name: str
    started_at: UTCDateTime
    finished_at: UTCDateTime | None = None
    status: Literal["running", "prepared", "completed", "failed"]
    error: str | None = None
    retrieval_run_id: str | None = None
    evaluation_run_id: str | None = None


class DigestDelivery(Model):
    delivery_id: str
    digest_id: str
    format: str
    replay: bool
    started_at: UTCDateTime
    finished_at: UTCDateTime | None = None
    status: Literal["running", "completed", "failed"]
    error: str | None = None
