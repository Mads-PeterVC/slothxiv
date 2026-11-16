from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from slothxiv.config import DigestSettings
from slothxiv.digests.selection import eligible_papers, select_entries
from slothxiv.evaluation import AgentResponse, EvaluationRecord, EvaluationResult
from slothxiv.models import RetrievalWindow
from slothxiv.sources.arxiv import parse_feed


def test_exact_window_edges_and_latest_revision_before_window_filter(arxiv_page):
    window = RetrievalWindow(start=datetime(2026, 11, 9, tzinfo=UTC), end=datetime(2026, 11, 16, tzinfo=UTC))
    rows = parse_feed(arxiv_page([
        ("2611.00001v1", "2026-11-09T00:00:00Z"),
        ("2611.00002v1", "2026-11-16T00:00:00Z"),
        ("2611.00003v1", "2026-11-08T23:59:59Z"),
        ("2611.00004v1", "2026-11-15T00:00:00Z"),
        ("2611.00004v2", "2026-11-16T00:00:00Z"),
    ]))[2]
    assert [p.source_id for p in eligible_papers(rows, window)] == ["2611.00001"]
    assert eligible_papers(rows, window, presented={"arxiv:2611.00001"}) == []
    assert len(eligible_papers(rows, window, presented={"arxiv:2611.00001"}, include_seen=True)) == 1


def test_score_threshold_before_count_and_deterministic_order(arxiv_page):
    papers = parse_feed(arxiv_page([
        ("2611.00001v1", "2026-11-15T12:00:00Z"),
        ("2611.00002v1", "2026-11-15T12:00:00Z"),
        ("2611.00003v1", "2026-11-15T14:00:00Z"),
        ("2611.00004v1", "2026-11-15T14:00:00Z"),
    ]))[2]
    now = datetime(2026, 11, 16, tzinfo=UTC)
    records = [EvaluationRecord(evaluation_id=str(i), run_id="run", paper=paper,
               response=AgentResponse(result=EvaluationResult(
                   paper_id=paper.paper_id, revision=paper.revision, score=80 if i < 3 else 10,
                   justification="Evidence", generated_keywords=())), started_at=now, finished_at=now)
               for i, paper in enumerate(papers)]
    selected = select_entries(list(reversed(records)), DigestSettings(lookback_days=7, min_score=80, max_entries=2))
    assert [r.paper.source_id for r in selected] == ["2611.00003", "2611.00001"]
    assert select_entries(records, DigestSettings(lookback_days=7, min_score=99)) == ()
    assert len(select_entries(records, DigestSettings(lookback_days=7))) == 4


@pytest.mark.parametrize("values", [
    {}, {"lookback_days": 0}, {"lookback_days": True}, {"lookback_days": 1.5},
    {"lookback_days": 7, "min_score": -1}, {"lookback_days": 7, "min_score": 101},
    {"lookback_days": 7, "min_score": True}, {"lookback_days": 7, "max_entries": 0},
])
def test_invalid_digest_settings(values):
    with pytest.raises(ValidationError):
        DigestSettings(**values)
