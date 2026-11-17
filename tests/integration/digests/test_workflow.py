from datetime import UTC, datetime
import sqlite3

import pytest

from slothxiv.config import DigestSettings, EvaluationSettings
from slothxiv.digests.delivery import deliver_digest
from slothxiv.digests.selection import eligible_papers
from slothxiv.digests.workflow import DigestError, prepare_digest
from slothxiv.evaluation.workflow import evaluate_candidates
from slothxiv.sources.arxiv import ArxivSource
from slothxiv.storage.sqlite import SQLiteStore

START = datetime(2026, 11, 16, tzinfo=UTC)


def test_full_workflow_independent_windows_and_reuse(store, profile, seed, make_paper, agent_transport, arxiv_page):
    calls, scores, _ = agent_transport
    older = make_paper(updated="2026-11-11T12:00:00Z")
    seed(store, [older])
    scores["arxiv:2611.00002"] = 95
    profile = profile.model_copy(update={"digest": DigestSettings(lookback_days=7, min_score=80, max_entries=1)})
    source = ArxivSource(profile.arxiv, transport=lambda _: arxiv_page([
        ("2611.00002v1", "2026-11-15T12:00:00Z"),
    ]), sleep=lambda _: None)
    digest = prepare_digest("graphs", profile, store, source=source, started_at=START)
    assert len(calls) == 2
    assert digest.candidate_count == 2 and len(digest.entries) == 1
    assert digest.entries[0].paper.source_id == "2611.00002"
    assert store.get_run(digest.retrieval_run_id).window.start == datetime(2026, 11, 14, tzinfo=UTC)
    assert digest.window.start == datetime(2026, 11, 9, tzinfo=UTC)
    assert store.get_digest_run(digest.digest_id).status == "prepared"
    assert store.presented_paper_ids("graphs") == set()
    seen_during_write = []
    deliver_digest(digest.digest_id, store, lambda _: seen_during_write.append(store.presented_paper_ids("graphs")), format="plain")
    assert seen_during_write == [set()]
    assert store.presented_paper_ids("graphs") == {"arxiv:2611.00002"}
    second = prepare_digest("graphs", profile, store, stored_only=True, started_at=START)
    assert [r.paper.paper_id for r in second.entries] == [older.paper_id]
    assert len(calls) == 2


def test_stored_only_omits_missing_and_never_calls_boundaries(store, profile, seed, make_paper, agent_transport):
    first, second = make_paper(), make_paper("2611.00002")
    seed(store, [first, second])
    evaluate_candidates("graphs", profile, store, [first])
    calls_before = list(agent_transport[0])

    class Never:
        name = "arxiv"

        def fetch(self, window):
            pytest.fail("stored-only must not fetch")

    digest = prepare_digest("graphs", profile, store, stored_only=True, source=Never(), started_at=START)
    assert digest.missing_evaluation_count == 1 and digest.candidate_count == 2
    assert [r.paper.paper_id for r in digest.entries] == [first.paper_id]
    assert agent_transport[0] == calls_before
    assert digest.retrieval_run_id is digest.evaluation_run_id is None


@pytest.mark.parametrize("change", ["model", "instructions", "timeout", "revision", "prompt"])
def test_stored_only_rejects_incompatible_evaluations(store, profile, seed, make_paper, agent_transport, change, monkeypatch):
    paper = make_paper()
    seed(store, [paper])
    evaluate_candidates("graphs", profile, store, [paper])
    changes = {"model": "opus", "instructions": "Statistics", "timeout": 42}
    if change == "prompt":
        import slothxiv.evaluation.prompts as prompts
        monkeypatch.setattr(prompts, "PROMPT_VERSION", "new-prompt")
    elif change == "revision":
        seed(store, [make_paper(revision="2", updated="2026-11-15T14:00:00Z")])
    else:
        settings = profile.evaluation.model_dump()
        settings["timeout_seconds" if change == "timeout" else change] = changes[change]
        profile = profile.model_copy(update={"evaluation": EvaluationSettings(**settings)})
    digest = prepare_digest("graphs", profile, store, stored_only=True, started_at=START)
    assert digest.entries == () and digest.missing_evaluation_count == 1
    assert len(agent_transport[0]) == 1


def test_repeat_exclusion_spans_revisions_and_is_per_profile(store, profile, seed, make_paper, agent_transport):
    paper = make_paper()
    seed(store, [paper])
    evaluate_candidates("graphs", profile, store, [paper])
    first = prepare_digest("graphs", profile, store, stored_only=True, started_at=START)
    deliver_digest(first.digest_id, store, lambda _: None, format="json")
    newer = make_paper(revision="2", updated="2026-11-15T14:00:00Z")
    seed(store, [newer])
    evaluate_candidates("graphs", profile, store, [newer])
    hidden = prepare_digest("graphs", profile, store, stored_only=True, started_at=START)
    assert hidden.candidate_count == 0 and hidden.entries == ()
    included = prepare_digest("graphs", profile, store, stored_only=True, include_seen=True, started_at=START)
    assert [record.paper.revision for record in included.entries] == ["2"]
    seed(store, [newer], name="other")
    other = prepare_digest("other", profile, store, stored_only=True, started_at=START)
    assert len(other.entries) == 1
    before = store.presented_paper_ids("graphs")
    assert len(eligible_papers(store.list_papers("graphs"), hidden.window, presented=before, include_seen=True)) == 1
    assert store.presented_paper_ids("graphs") == before
    assert store.presented_paper_ids("other") == set()


def test_partial_evaluation_failure_preserves_successes_without_digest(store, profile, seed, make_paper, agent_transport, arxiv_page):
    seed(store, [make_paper(), make_paper("2611.00002")])
    agent_transport[2].add("arxiv:2611.00002")
    source = ArxivSource(profile.arxiv, transport=lambda _: arxiv_page([]))
    with pytest.raises(DigestError, match="evaluation.*failed"):
        prepare_digest("graphs", profile, store, source=source, started_at=START)
    run = store.list_digest_runs()[0]
    assert run.status == "failed" and run.evaluation_run_id is not None
    assert len(store.list_evaluations()) == 1
    assert store.presented_paper_ids("graphs") == set()
    with pytest.raises(ValueError, match="no saved"):
        store.get_digest(run.digest_id)


def test_retrieval_failure_keeps_partial_observations(store, profile, agent_transport, arxiv_page):
    count = 0

    def transport(_):
        nonlocal count
        count += 1
        return arxiv_page(total=2) if count == 1 else b"malformed"

    source = ArxivSource(profile.arxiv, transport=transport, page_size=1, sleep=lambda _: None)
    with pytest.raises(DigestError):
        prepare_digest("graphs", profile, store, source=source, started_at=START)
    run = store.list_digest_runs()[0]
    assert run.status == "failed" and run.retrieval_run_id is not None
    assert store.get_run(run.retrieval_run_id).observation_count == 1
    assert agent_transport[0] == []
    assert store.presented_paper_ids("graphs") == set()


def test_empty_and_interrupted_workflows(store, profile, arxiv_page):
    source = ArxivSource(profile.arxiv, transport=lambda _: arxiv_page([]))
    empty = prepare_digest("graphs", profile, store, source=source, started_at=START)
    assert empty.candidate_count == 0 and empty.entries == ()
    deliver_digest(empty.digest_id, store, lambda _: None, format="plain")
    assert store.get_digest_run(empty.digest_id).status == "completed"

    def interrupted(_):
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        prepare_digest("graphs", profile, store, source=ArxivSource(profile.arxiv, transport=interrupted), started_at=START)
    assert all(run.status != "running" for run in store.list_digest_runs())
    failed = next(run for run in store.list_digest_runs() if run.status == "failed")
    assert failed.retrieval_run_id is not None
    assert store.get_run(failed.retrieval_run_id).status == "failed"


def test_evaluation_interruption_retains_stage_link(store, profile, seed, make_paper, monkeypatch, arxiv_page):
    import slothxiv.agents.claude as claude

    def interrupted(*args, **kwargs):
        raise KeyboardInterrupt

    seed(store, [make_paper()])
    monkeypatch.setattr(claude.subprocess, "run", interrupted)
    source = ArxivSource(profile.arxiv, transport=lambda _: arxiv_page([]))
    with pytest.raises(KeyboardInterrupt):
        prepare_digest("graphs", profile, store, source=source, started_at=START)
    failed = store.list_digest_runs()[0]
    assert failed.status == "failed"
    assert failed.evaluation_run_id is not None
    assert store.get_evaluation_run(failed.evaluation_run_id).status == "failed"


def test_snapshot_save_failure_rolls_back_membership(store, profile, seed, make_paper, agent_transport):
    seed(store, [make_paper()])
    evaluate_candidates("graphs", profile, store, store.list_papers("graphs"))
    with sqlite3.connect(store.path) as connection:
        connection.execute("""CREATE TRIGGER fail_digest_entry BEFORE INSERT ON digest_entries
            BEGIN SELECT RAISE(ABORT, 'snapshot storage failed'); END""")
    with pytest.raises(DigestError, match="snapshot storage failed"):
        prepare_digest("graphs", profile, store, stored_only=True, started_at=START)
    run = store.list_digest_runs()[0]
    assert run.status == "failed"
    assert store.presented_paper_ids("graphs") == set()
    assert len(store.list_evaluations()) == 1
    with pytest.raises(ValueError):
        store.get_digest(run.digest_id)


def test_schema_two_migrates_without_losing_evaluations(tmp_path, profile, seed, make_paper, agent_transport, monkeypatch):
    import slothxiv.storage.migrations as migrations
    path = tmp_path / "version-two.db"
    with monkeypatch.context() as context:
        context.setattr(migrations, "MIGRATIONS", migrations.MIGRATIONS[:2])
        with SQLiteStore(path) as old:
            paper = make_paper()
            seed(old, [paper])
            evaluate_candidates("graphs", profile, old, [paper])
            evaluation = old.list_evaluations()[0]
    with SQLiteStore(path) as current:
        assert current.list_evaluations() == [evaluation]
        assert current.list_papers() == [paper]
        assert current.list_digest_runs() == []
    with sqlite3.connect(path) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == len(migrations.MIGRATIONS)
