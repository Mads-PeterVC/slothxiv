from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from slothxiv.digests import Digest
from slothxiv.evaluation import AgentResponse, EvaluationRecord, EvaluationResult
from slothxiv.models import RetrievalWindow
from slothxiv.sources.arxiv import parse_feed


@pytest.fixture
def snapshot(arxiv_page):
    end = datetime(2026, 11, 16, tzinfo=UTC)
    paper = parse_feed(arxiv_page())[2][0]
    record = EvaluationRecord(evaluation_id="evaluation", run_id="run", paper=paper,
              response=AgentResponse(result=EvaluationResult(
                  paper_id=paper.paper_id, revision=paper.revision, score=85,
                  justification="Graph methods", generated_keywords=())), started_at=end, finished_at=end)
    return Digest(digest_id="digest", profile_name="graphs", profile_snapshot={}, agent_identity={},
                  window=RetrievalWindow(start=datetime(2026, 11, 9, tzinfo=UTC), end=end),
                  created_at=end, stored_only=True, include_seen=False, candidate_count=1,
                  missing_evaluation_count=0, entries=(record,)).model_dump(mode="json")


@pytest.mark.parametrize("case", ["duplicates", "counts", "identity", "window"])
def test_incoherent_saved_snapshot_is_rejected(snapshot, case):
    if case == "duplicates":
        snapshot["entries"] *= 2
        snapshot["candidate_count"] = 2
    elif case == "counts":
        snapshot["missing_evaluation_count"] = 1
    elif case == "identity":
        snapshot["entries"][0]["response"]["result"]["paper_id"] = "arxiv:wrong"
    else:
        snapshot["window"]["start"] = "2026-11-15T15:00:00Z"
    with pytest.raises(ValidationError):
        Digest.model_validate(snapshot)
