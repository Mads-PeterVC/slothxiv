from io import StringIO
import sqlite3

import pytest

from slothxiv.digests.delivery import deliver_digest
from slothxiv.digests.workflow import DigestError
from slothxiv.output import TerminalOutput
from slothxiv.storage.sqlite import SQLiteStore


def test_output_failure_records_failure_without_consuming_papers(store, prepared_digest):
    def broken(_):
        raise OSError("disk full")

    with pytest.raises(DigestError, match="not marked presented"):
        deliver_digest(prepared_digest.digest_id, store, broken, format="markdown")
    assert store.presented_paper_ids("graphs") == set()
    assert store.get_digest_run(prepared_digest.digest_id).status == "failed"
    assert store.list_digest_deliveries(prepared_digest.digest_id)[0].status == "failed"
    assert store.get_digest(prepared_digest.digest_id) == prepared_digest


def test_flush_failure_is_output_failure(store, prepared_digest):
    class Unflushed(StringIO):
        def flush(self):
            raise OSError("flush failed")

    output = TerminalOutput("json", stdout=Unflushed())
    with pytest.raises(DigestError, match="flush failed"):
        deliver_digest(prepared_digest.digest_id, store, lambda saved: output.digest(saved, store.path), format="json")
    assert store.presented_paper_ids("graphs") == set()


@pytest.mark.parametrize("format", ["rich", "plain", "markdown", "json"])
def test_closed_output_pipe_never_records_presentation(store, prepared_digest, format):
    class Closed(StringIO):
        def write(self, value):
            raise BrokenPipeError("closed output")

    output = TerminalOutput(format, stdout=Closed())
    with pytest.raises(DigestError, match="output failed"):
        deliver_digest(prepared_digest.digest_id, store, lambda saved: output.digest(saved, store.path), format=format)
    assert store.presented_paper_ids("graphs") == set()
    assert store.get_digest_run(prepared_digest.digest_id).status == "failed"


def test_membership_and_delivery_commit_atomically_after_output(store, prepared_digest):
    with sqlite3.connect(store.path) as connection:
        connection.execute("""CREATE TRIGGER fail_second_membership BEFORE INSERT ON presented_papers
            WHEN NEW.source_id='2611.00002' BEGIN SELECT RAISE(ABORT, 'history unavailable'); END""")
    written = []
    with pytest.raises(DigestError, match="output was written, but presentation history"):
        deliver_digest(prepared_digest.digest_id, store, written.append, format="plain")
    assert written == [prepared_digest]
    assert store.presented_paper_ids("graphs") == set()
    assert store.get_digest_run(prepared_digest.digest_id).status == "failed"
    failed = store.list_digest_deliveries(prepared_digest.digest_id)[0]
    assert failed.status == "failed" and "history unavailable" in failed.error


def test_saved_rendering_is_immutable_and_does_not_add_membership(store, prepared_digest, agent_transport,
                                                                seed, make_paper, profile):
    from slothxiv.config import EvaluationSettings
    from slothxiv.evaluation.workflow import evaluate_candidates

    original = StringIO()
    output = TerminalOutput("json", stdout=original)
    deliver_digest(prepared_digest.digest_id, store, lambda saved: output.digest(saved, store.path), format="json")
    presented_before = store.presented_paper_ids("graphs")
    newer = make_paper(revision="2", updated="2026-11-15T14:00:00Z").model_copy(update={"title": "A revised paper"})
    seed(store, [newer])
    changed = profile.model_copy(update={"evaluation": EvaluationSettings(instructions="Different criteria", model="opus")})
    agent_transport[1][newer.paper_id] = 20
    evaluate_candidates("graphs", changed, store, [newer])
    calls_before = list(agent_transport[0])
    with SQLiteStore(store.path) as reopened:
        replay = StringIO()
        replay_output = TerminalOutput("json", stdout=replay)
        deliver_digest(prepared_digest.digest_id, reopened, lambda saved: replay_output.digest(saved, reopened.path),
                       format="json", replay=True)
        assert replay.getvalue() == original.getvalue()
        assert reopened.get_digest(prepared_digest.digest_id) == prepared_digest
        assert reopened.presented_paper_ids("graphs") == presented_before
        deliveries = reopened.list_digest_deliveries(prepared_digest.digest_id)
        assert [delivery.replay for delivery in deliveries] == [False, True]
    assert agent_transport[0] == calls_before


def test_saved_rendering_of_failed_delivery_does_not_consume_papers(store, prepared_digest):
    def broken(_):
        raise BrokenPipeError("pipe closed")

    with pytest.raises(DigestError):
        deliver_digest(prepared_digest.digest_id, store, broken, format="plain")
    deliver_digest(prepared_digest.digest_id, store, lambda _: None, format="plain", replay=True)
    assert store.presented_paper_ids("graphs") == set()
    assert store.get_digest_run(prepared_digest.digest_id).status == "failed"


def test_replay_failure_preserves_original_completion(store, prepared_digest):
    deliver_digest(prepared_digest.digest_id, store, lambda _: None, format="plain")
    before = store.get_digest_run(prepared_digest.digest_id)

    def broken(_):
        raise OSError("closed")

    with pytest.raises(DigestError):
        deliver_digest(prepared_digest.digest_id, store, broken, format="json", replay=True)
    assert store.get_digest_run(prepared_digest.digest_id) == before
    assert len(store.presented_paper_ids("graphs")) == 2


def test_interrupted_delivery_is_not_successful(store, prepared_digest):
    def interrupted(_):
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        deliver_digest(prepared_digest.digest_id, store, interrupted, format="plain")
    assert store.presented_paper_ids("graphs") == set()
    assert store.get_digest_run(prepared_digest.digest_id).status == "failed"


def test_abandoned_preparation_or_delivery_is_not_success(store, prepared_digest, profile):
    run_id = store.start_digest_run("graphs", profile, prepared_digest.window, {}, {})
    store.start_digest_delivery(prepared_digest.digest_id, "plain", False)
    with SQLiteStore(store.path) as reopened:
        assert reopened.get_digest_run(run_id).status == "running"
        assert reopened.get_digest_run(prepared_digest.digest_id).status == "prepared"
        assert reopened.list_digest_deliveries(prepared_digest.digest_id)[0].status == "running"
        assert reopened.presented_paper_ids("graphs") == set()
