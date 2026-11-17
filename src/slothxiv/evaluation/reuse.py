"""Shared successful-evaluation lookup for stored-only digests and browsing."""

from slothxiv.config import Profile
from slothxiv.evaluation import EvaluationRecord
from slothxiv.evaluation.prompts import build_request, reuse_key
from slothxiv.models import Paper
from slothxiv.storage.evaluations import EvaluationStore


def matching_evaluations(papers: list[Paper], profile: Profile, store: EvaluationStore,
                         identity: dict[str, str | int]) -> list[EvaluationRecord]:
    if profile.evaluation is None:
        return []
    records = []
    for paper in papers:
        request = build_request(paper, profile.evaluation.instructions)
        record = store.find_evaluation(reuse_key(request, identity))
        if record is not None:
            records.append(record)
    return records
