"""Persistent digest preparation; selection and output delivery remain separate."""

from datetime import UTC, datetime, timedelta

from slothxiv.agents.claude import ClaudeCLIAgent
from slothxiv.application import scrape
from slothxiv.config import Profile
from slothxiv.digests import Digest
from slothxiv.digests.selection import eligible_papers, select_entries
from slothxiv.evaluation import EvaluationAgent, EvaluationRecord
from slothxiv.evaluation.prompts import build_request, reuse_key
from slothxiv.evaluation.workflow import evaluate_candidates
from slothxiv.models import RetrievalWindow
from slothxiv.sources import PaperSource
from slothxiv.storage.digests import DigestStore


class DigestError(RuntimeError):
    def __init__(self, digest_id: str, detail: str) -> None:
        self.digest_id = digest_id
        super().__init__(f"digest {digest_id}: {detail}")


def prepare_digest(profile_name: str, profile: Profile, store: DigestStore, *,
                   stored_only: bool = False, include_seen: bool = False,
                   started_at: datetime | None = None, source: PaperSource | None = None,
                   agent: EvaluationAgent | None = None) -> Digest:
    """Save an immutable prepared digest, without marking any paper presented.

    Failures retain completed retrieval/evaluation work. Stored-only does not call
    either external adapter. Call delivery separately to publish and record history.
    """
    if profile.digest is None or profile.evaluation is None:
        raise ValueError("digest requires profile digest settings and evaluation instructions")
    end = started_at if started_at is not None else datetime.now(UTC)
    window = RetrievalWindow(start=end - timedelta(days=profile.digest.lookback_days), end=end)
    adapter = agent if agent is not None else ClaudeCLIAgent(
        profile.evaluation.model, profile.evaluation.timeout_seconds,
    )
    identity = dict(adapter.identity)
    digest_id = store.start_digest_run(profile_name, profile, window, identity,
                                       {"stored_only": stored_only, "include_seen": include_seen})
    retrieval_id = evaluation_id = None
    try:
        if not stored_only:
            retrieved = scrape(profile_name, profile, store, source=source, started_at=end,
                               on_run_started=lambda run_id: store.set_digest_stage(digest_id, "retrieval", run_id))
            retrieval_id = retrieved.run_id
        candidates = eligible_papers(store.list_papers(profile_name), window,
                                      presented=store.presented_paper_ids(profile_name), include_seen=include_seen)
        records: list[EvaluationRecord] = []
        if not stored_only:
            ranked = evaluate_candidates(
                profile_name, profile, store, candidates, agent=adapter,
                on_run_started=lambda run_id: store.set_digest_stage(digest_id, "evaluation", run_id),
            )
            evaluation_id = ranked.run.run_id
            if ranked.failures:
                raise RuntimeError(f"{len(ranked.failures)} evaluation(s) failed; "
                                   f"see evaluation run {evaluation_id}")
            records = [entry.evaluation for entry in ranked.entries]
        else:
            for paper in candidates:
                record = store.find_evaluation(reuse_key(build_request(paper, profile.evaluation.instructions), identity))
                if record is not None:
                    records.append(record)
        digest = Digest(
            digest_id=digest_id, profile_name=profile_name, profile_snapshot=profile.model_dump(mode="json"),
            agent_identity=identity, window=window, created_at=datetime.now(UTC),
            stored_only=stored_only, include_seen=include_seen, candidate_count=len(candidates),
            missing_evaluation_count=len(candidates) - len(records), retrieval_run_id=retrieval_id,
            evaluation_run_id=evaluation_id, entries=select_entries(records, profile.digest),
        )
        store.save_digest(digest)
    except BaseException as error:
        try:
            store.fail_digest_run(digest_id, f"{type(error).__name__}: {error}")
        except Exception as recording_error:
            error.add_note(f"Could not record digest failure: {recording_error}")
        if not isinstance(error, Exception):
            raise
        raise DigestError(digest_id, f"preparation failed; papers remain unseen: {error}") from error
    return digest
