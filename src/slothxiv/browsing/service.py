"""Application queries and read actions shared by any GUI implementation."""

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Protocol

from slothxiv.agents.claude import ClaudeCLIAgent
from slothxiv.browsing import BrowseQuery, BrowserEntry, BrowserResult, ReadStatus
from slothxiv.config import Configuration, DigestSettings
from slothxiv.digests.selection import eligible_papers, select_entries
from slothxiv.evaluation.reuse import matching_evaluations
from slothxiv.models import RetrievalWindow
from slothxiv.storage.evaluations import EvaluationStore
from slothxiv.storage.reading import ReadingStore
from slothxiv.storage.sqlite import SQLiteStore


class BrowserStore(EvaluationStore, ReadingStore, Protocol):
    pass


def browse_papers(query: BrowseQuery, config: Configuration, store: BrowserStore, *,
                  as_of: datetime | None = None) -> BrowserResult:
    if query.profile_name not in config.profiles:
        raise ValueError(f"unknown profile {query.profile_name!r}")
    profile = config.profiles[query.profile_name]
    end = as_of if as_of is not None else datetime.now(UTC)
    window = RetrievalWindow(start=end - timedelta(days=query.lookback_days), end=end)
    candidates = eligible_papers(store.list_papers(query.profile_name), window, include_seen=True)
    identity = (ClaudeCLIAgent(profile.evaluation.model, profile.evaluation.timeout_seconds).identity
                if profile.evaluation is not None else {})
    # Constructing an adapter identity never invokes the CLI or contacts a model.
    records = matching_evaluations(candidates, profile, store, identity)
    selected = select_entries(records, DigestSettings(lookback_days=query.lookback_days, min_score=query.min_score))
    read = store.read_paper_ids()
    missing = len(candidates) - len(records)
    reason = None
    if not selected:
        reason = ("no_candidates" if not candidates else
                  "missing_evaluations" if not records else "below_threshold")
    return BrowserResult(profile_name=query.profile_name, window=window, candidate_count=len(candidates),
                         missing_evaluation_count=missing, empty_reason=reason,
                         entries=tuple(BrowserEntry(evaluation=record, is_read=record.paper.paper_id in read)
                                       for record in selected))


class BrowserService:
    """Use short-lived connections on the calling thread; UI sessions own no DB handles."""

    def __init__(self, config: Configuration, database: Path) -> None:
        self.config = config
        self.database = database.expanduser().resolve()
        self._require_database()

    def _require_database(self) -> None:
        if not self.database.is_file():
            raise FileNotFoundError(f"database not found: {self.database}; run slothxiv scrape first")

    def defaults(self, profile_name: str) -> BrowseQuery:
        profile = self.config.profiles[profile_name]
        return BrowseQuery(profile_name=profile_name,
                           lookback_days=profile.digest.lookback_days if profile.digest else profile.lookback_days,
                           min_score=profile.digest.min_score if profile.digest else None)

    def browse(self, query: BrowseQuery) -> BrowserResult:
        self._require_database()
        with SQLiteStore(self.database) as store:
            return browse_papers(query, self.config, store)

    def set_read_status(self, paper_id: str, is_read: bool) -> ReadStatus:
        source, separator, source_id = paper_id.partition(":")
        if not separator or not source or not source_id:
            raise ValueError("paper identity must be source-qualified")
        self._require_database()
        with SQLiteStore(self.database) as store:
            return store.set_read_status(source, source_id, is_read)
