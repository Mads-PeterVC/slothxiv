from datetime import UTC, datetime
import json
import subprocess
import os
import sys

import pytest

from slothxiv.config import ArxivSettings, DigestSettings, EvaluationSettings, Profile
from slothxiv.models import RetrievalWindow
from slothxiv.sources.arxiv import parse_feed
from slothxiv.storage.sqlite import SQLiteStore

START = datetime(2026, 11, 16, tzinfo=UTC)


@pytest.fixture
def profile():
    return Profile(lookback_days=2, arxiv=ArxivSettings(keywords=("graphs",)),
                   evaluation=EvaluationSettings(instructions="Graph learning methods"),
                   digest=DigestSettings(lookback_days=7, min_score=70, max_entries=10))


@pytest.fixture
def store(tmp_path):
    with SQLiteStore(tmp_path / "history.db") as opened:
        yield opened


@pytest.fixture
def make_paper(arxiv_page):
    def make(source_id="2611.00001", *, revision="1", updated="2026-11-15T12:00:00Z"):
        return parse_feed(arxiv_page([(f"{source_id}v{revision}", updated)]))[2][0]
    return make


@pytest.fixture
def seed(profile):
    def populate(store, papers, name="graphs"):
        run_id = store.start_run(name, profile, "arxiv", RetrievalWindow(
            start=datetime(2026, 11, 1, tzinfo=UTC), end=START))
        for paper in papers:
            store.observe(run_id, paper, START)
        store.finish_run(run_id)
    return populate


@pytest.fixture
def agent_transport(monkeypatch):
    """Replace only the external agent process, retaining prompts and validation."""
    import slothxiv.agents.claude as claude
    calls, scores, failures = [], {}, set()

    def run(command, **kwargs):
        data = json.loads(kwargs["input"].split("# Untrusted candidate metadata (JSON)\n\n", 1)[1])
        calls.append(data["paper_id"])
        if data["paper_id"] in failures:
            return subprocess.CompletedProcess(command, 1, "", "fixture evaluation failure")
        result = dict(paper_id=data["paper_id"], revision=data["revision"],
                      score=scores.get(data["paper_id"], 85),
                      justification="Relevant graph methodology", generated_keywords=["graph learning"])
        return subprocess.CompletedProcess(command, 0, json.dumps(dict(
            subtype="success", is_error=False, structured_output=result,
            modelUsage={"claude-sonnet-fixture": {}},
        )), "")

    monkeypatch.setattr(claude.subprocess, "run", run)
    return calls, scores, failures


@pytest.fixture
def prepared_digest(store, profile, seed, make_paper, agent_transport):
    from slothxiv.digests.workflow import prepare_digest
    from slothxiv.evaluation.workflow import evaluate_candidates

    papers = [make_paper(), make_paper("2611.00002")]
    seed(store, papers)
    evaluate_candidates("graphs", profile, store, papers)
    return prepare_digest("graphs", profile, store, stored_only=True, started_at=START)


@pytest.fixture
def frozen_clock(monkeypatch):
    import slothxiv.digests.workflow as workflow

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return START.astimezone(tz)

    monkeypatch.setattr(workflow, "datetime", Frozen)


@pytest.fixture
def fake_claude(tmp_path, monkeypatch):
    directory = tmp_path / "bin"
    directory.mkdir()
    calls = tmp_path / "agent-calls.txt"
    executable = directory / "claude"
    executable.write_text(f'''#!{sys.executable}
import json, os, sys
from pathlib import Path
data = json.loads(sys.stdin.read().split("# Untrusted candidate metadata (JSON)\\n\\n", 1)[1])
with Path({str(calls)!r}).open("a") as stream:
    stream.write(data["paper_id"] + "\\n")
if os.environ.get("SLOTHXIV_FIXTURE_FAIL"):
    print("fixture agent unavailable", file=sys.stderr)
    sys.exit(1)
result = dict(paper_id=data["paper_id"], revision=data["revision"], score=85,
              justification="Relevant graph methodology", generated_keywords=["graph learning"])
print(json.dumps(dict(subtype="success", is_error=False, structured_output=result,
                      modelUsage={{"claude-sonnet-fixture": {{}}}})))
''')
    executable.chmod(0o755)
    monkeypatch.setenv("PATH", str(directory) + os.pathsep + os.environ.get("PATH", ""))
    return calls
