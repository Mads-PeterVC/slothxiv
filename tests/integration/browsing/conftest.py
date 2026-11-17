from datetime import UTC, datetime
import json
import subprocess

import pytest

from slothxiv.config import ArxivSettings, Configuration, DigestSettings, EvaluationSettings, Profile
from slothxiv.evaluation.workflow import evaluate_candidates
from slothxiv.models import RetrievalWindow
from slothxiv.sources.arxiv import parse_feed
from slothxiv.storage.sqlite import SQLiteStore

START = datetime(2026, 11, 16, tzinfo=UTC)


@pytest.fixture
def config():
    profile = Profile(lookback_days=2, arxiv=ArxivSettings(keywords=("graphs",)),
                      evaluation=EvaluationSettings(instructions="Graph methods"),
                      digest=DigestSettings(lookback_days=7, min_score=70))
    return Configuration(profiles={"graphs": profile, "methods": profile})


@pytest.fixture
def store(tmp_path):
    with SQLiteStore(tmp_path / "history.db") as opened:
        yield opened


@pytest.fixture
def papers(arxiv_page):
    return parse_feed(arxiv_page([
        ("2611.00001v1", "2026-11-15T12:00:00Z"),
        ("2611.00002v1", "2026-11-11T12:00:00Z"),
        ("2611.00003v1", "2026-11-15T14:00:00Z"),
    ]))[2]


@pytest.fixture
def seed(config, monkeypatch):
    import slothxiv.agents.claude as claude

    def run(command, **kwargs):
        data = json.loads(kwargs["input"].split("# Untrusted candidate metadata (JSON)\n\n", 1)[1])
        result = dict(paper_id=data["paper_id"], revision=data["revision"],
                      score=90 if data["source_id"].endswith("2") else 80,
                      justification="A reusable graph learning method", generated_keywords=["graph learning"])
        return subprocess.CompletedProcess(command, 0, json.dumps(dict(
            subtype="success", structured_output=result, modelUsage={"sonnet-fixture": {}},
        )), "")

    monkeypatch.setattr(claude.subprocess, "run", run)

    def populate(store, papers, profile_name="graphs", evaluate=True):
        profile = config.profiles[profile_name]
        for source in {paper.source for paper in papers}:
            run_id = store.start_run(profile_name, profile, source, RetrievalWindow(
                start=datetime(2026, 11, 1, tzinfo=UTC), end=START))
            for paper in papers:
                if paper.source == source:
                    store.observe(run_id, paper, START)
            store.finish_run(run_id)
        if evaluate:
            evaluate_candidates(profile_name, profile, store, papers)
    return populate
