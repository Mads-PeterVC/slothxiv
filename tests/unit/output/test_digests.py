from datetime import UTC, datetime
from io import StringIO
import json
from pathlib import Path

import pytest
from rich.console import Console

from slothxiv.digests import Digest
from slothxiv.evaluation import AgentResponse, EvaluationRecord, EvaluationResult
from slothxiv.models import RetrievalWindow
from slothxiv.output import TerminalOutput
from slothxiv.sources.arxiv import parse_feed


@pytest.fixture
def digest(arxiv_page):
    now = datetime(2026, 11, 16, tzinfo=UTC)
    paper = parse_feed(arxiv_page())[2][0].model_copy(update={
        "title": "Graph [red]learning[/red] <script>", "source_keywords": ("source tag",),
    })
    record = EvaluationRecord(evaluation_id="evaluation", run_id="ranking", paper=paper,
              response=AgentResponse(result=EvaluationResult(
                  paper_id=paper.paper_id, revision=paper.revision, score=85,
                  justification="Relevant *graph* methods", generated_keywords=("generated tag",))),
              started_at=now, finished_at=now)
    return Digest(digest_id="digest", profile_name="graphs", profile_snapshot={}, agent_identity={},
                  window=RetrievalWindow(start=datetime(2026, 11, 9, tzinfo=UTC), end=now),
                  created_at=now, stored_only=True, include_seen=False,
                  candidate_count=2, missing_evaluation_count=1, entries=(record,))


@pytest.mark.parametrize("format", ["plain", "markdown", "json", "rich"])
def test_digest_writers_preserve_data_and_report_omissions(digest, format):
    stream = StringIO()
    output = TerminalOutput(format, stdout=stream)
    output.console = Console(file=stream, width=80, color_system=None)
    output.digest(digest, Path("/tmp/history.db"))
    text = stream.getvalue()
    assert "\x1b" not in text
    if format == "json":
        assert json.loads(text)["digest"] == digest.model_dump(mode="json")
    else:
        assert "85/100" in text
        assert "1 missing compatible evaluations" in text
        assert "source tag" in text and "generated tag" in text
    if format == "markdown":
        assert "# Research digest: graphs" in text and "&lt;script&gt;" in text
        assert r"\[red\]learning\[/red\]" in text
        assert "**URL:** <https://arxiv.org/abs/" in text
    if format == "rich":
        assert "[red]learning[/red]" in text


@pytest.mark.parametrize("width", [40, 80, 120])
def test_digest_rich_wraps_at_terminal_width(digest, width):
    stream = StringIO()
    output = TerminalOutput("rich", stdout=stream)
    output.console = Console(file=stream, width=width, color_system=None)
    output.digest(digest, Path("/tmp/history.db"))
    assert all(len(line) <= width for line in stream.getvalue().splitlines())
