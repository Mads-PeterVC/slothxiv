from datetime import UTC, datetime
import sqlite3

import pytest
from pydantic import ValidationError

from slothxiv.browsing import BrowseQuery
from slothxiv.browsing.service import BrowserService, browse_papers
from slothxiv.config import Configuration, EvaluationSettings
from slothxiv.digests.delivery import deliver_digest
from slothxiv.digests.workflow import prepare_digest
from slothxiv.storage.sqlite import SQLiteStore

START = datetime(2026, 11, 16, tzinfo=UTC)


def test_filtering_order_missing_evaluations_and_no_writes(config, store, seed, papers):
    seed(store, papers[:2])
    seed(store, papers[2:], evaluate=False)
    with sqlite3.connect(store.path) as connection:
        def counts():
            return {table: connection.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in (
                "retrieval_runs", "evaluations", "digest_runs", "digest_deliveries", "presented_papers", "paper_read_status")}
        before = counts()
        result = browse_papers(BrowseQuery(profile_name="graphs", lookback_days=7), config, store, as_of=START)
        assert [entry.evaluation.response.result.score for entry in result.entries] == [90, 80]
        assert result.candidate_count == 3 and result.missing_evaluation_count == 1
        assert counts() == before
    shorter = browse_papers(BrowseQuery(profile_name="graphs", lookback_days=2), config, store, as_of=START)
    assert len(shorter.entries) == 1
    high = browse_papers(BrowseQuery(profile_name="graphs", lookback_days=7, min_score=85), config, store, as_of=START)
    assert [entry.evaluation.paper.source_id for entry in high.entries] == ["2611.00002"]


def test_presented_papers_are_included(config, store, seed, papers):
    seed(store, papers[:2])
    digest = prepare_digest("graphs", config.profiles["graphs"], store, stored_only=True, started_at=START)
    deliver_digest(digest.digest_id, store, lambda _: None, format="plain")
    result = browse_papers(BrowseQuery(profile_name="graphs", lookback_days=7), config, store, as_of=START)
    assert len(result.entries) == 2
    assert store.presented_paper_ids("graphs") == {paper.paper_id for paper in papers[:2]}
    assert store.list_digest_deliveries(digest.digest_id)[0].status == "completed"
    assert not store.read_paper_ids()


def test_read_state_shared_across_profiles_revisions_and_restart(config, store, seed, papers):
    seed(store, papers[:2])
    seed(store, papers[:2], profile_name="methods")
    service = BrowserService(config, store.path)
    status = service.set_read_status(papers[0].paper_id, True)
    assert status.is_read and status.updated_at is not None
    newer = papers[0].model_copy(update={"revision": "2", "updated_at": datetime(2026, 11, 15, 15, tzinfo=UTC)})
    seed(store, [newer])
    with SQLiteStore(store.path) as reopened:
        for name in ("graphs", "methods"):
            result = browse_papers(BrowseQuery(profile_name=name, lookback_days=7), config, reopened, as_of=START)
            entry = next(e for e in result.entries if e.evaluation.paper.paper_id == newer.paper_id)
            assert entry.is_read and entry.evaluation.paper.revision == "2"
            assert not next(e for e in result.entries if e.evaluation.paper.paper_id == papers[1].paper_id).is_read
    service.set_read_status(newer.paper_id, False)
    assert store.get_read_status(newer.source, newer.source_id).is_read is False
    assert store.get_read_status(newer.source, newer.source_id).updated_at is not None


def test_read_state_namespaces_sources(config, store, seed, papers):
    other = papers[0].model_copy(update={"source": "biorxiv"})
    seed(store, [papers[0], other])
    store.set_read_status(papers[0].source, papers[0].source_id, True)
    assert store.get_read_status(other.source, other.source_id).is_read is False


def test_invalid_read_writes_and_storage_failure_are_atomic(config, store, seed, papers):
    seed(store, papers[:1])
    with pytest.raises(ValueError, match="unknown"):
        store.set_read_status("arxiv", "absent", True)
    with pytest.raises(ValidationError):
        store.set_read_status(papers[0].source, papers[0].source_id, 1)
    store.set_read_status(papers[0].source, papers[0].source_id, True)
    before = store.get_read_status(papers[0].source, papers[0].source_id)
    with sqlite3.connect(store.path) as connection:
        connection.execute("""CREATE TRIGGER fail_read_update BEFORE UPDATE ON paper_read_status
        BEGIN SELECT RAISE(ABORT, 'simulated storage failure'); END""")
    with pytest.raises(sqlite3.IntegrityError):
        store.set_read_status(papers[0].source, papers[0].source_id, False)
    assert store.get_read_status(papers[0].source, papers[0].source_id) == before


def test_stale_evaluations_and_profiles_without_instructions(config, store, seed, papers):
    seed(store, papers[:1])
    profile = config.profiles["graphs"].model_copy(update={"evaluation": EvaluationSettings(instructions="Different criteria")})
    changed = Configuration(profiles={"graphs": profile})
    result = browse_papers(BrowseQuery(profile_name="graphs", lookback_days=7), changed, store, as_of=START)
    assert result.empty_reason == "missing_evaluations" and result.missing_evaluation_count == 1
    changed = Configuration(profiles={"graphs": profile.model_copy(update={"evaluation": None})})
    assert browse_papers(BrowseQuery(profile_name="graphs", lookback_days=7), changed, store, as_of=START).entries == ()


def test_defaults_empty_states_unknown_profiles_and_missing_database(config, store, seed, papers, tmp_path):
    service = BrowserService(config, store.path)
    assert service.defaults("graphs").lookback_days == 7
    no_digest = Configuration(profiles={"graphs": config.profiles["graphs"].model_copy(update={"digest": None})})
    assert BrowserService(no_digest, store.path).defaults("graphs").lookback_days == 2
    query = BrowseQuery(profile_name="graphs", lookback_days=7)
    assert browse_papers(query, config, store, as_of=START).empty_reason == "no_candidates"
    seed(store, papers[:1])
    assert browse_papers(query.model_copy(update={"min_score": 99}), config, store, as_of=START).empty_reason == "below_threshold"
    with pytest.raises(ValueError, match="unknown profile"):
        browse_papers(query.model_copy(update={"profile_name": "missing"}), config, store)
    with pytest.raises(FileNotFoundError):
        BrowserService(config, tmp_path / "absent.sqlite3")
    assert not (tmp_path / "absent.sqlite3").exists()
    with pytest.raises(ValueError):
        service.set_read_status("unqualified", True)


def test_schema_three_upgrade_preserves_all_history(tmp_path, config, seed, papers, monkeypatch):
    import slothxiv.storage.migrations as migrations
    path = tmp_path / "schema-three.db"
    with monkeypatch.context() as context:
        context.setattr(migrations, "MIGRATIONS", migrations.MIGRATIONS[:3])
        with SQLiteStore(path) as previous:
            seed(previous, papers[:1])
            digest = prepare_digest("graphs", config.profiles["graphs"], previous, stored_only=True, started_at=START)
            deliver_digest(digest.digest_id, previous, lambda _: None, format="plain")
            evaluations = previous.list_evaluations()
    with SQLiteStore(path) as current:
        assert current.get_digest(digest.digest_id) == digest
        assert current.list_evaluations() == evaluations
        assert current.presented_paper_ids("graphs") == {papers[0].paper_id}
        assert not current.read_paper_ids()
        current.set_read_status(papers[0].source, papers[0].source_id, True)
    with sqlite3.connect(path) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 4
