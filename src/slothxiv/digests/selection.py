"""Side-effect-free selection shared by CLI digests and future GUI views."""

from collections.abc import Collection

from slothxiv.config import DigestSettings
from slothxiv.evaluation import EvaluationRecord
from slothxiv.evaluation.workflow import select_candidates
from slothxiv.models import Paper, RetrievalWindow


def eligible_papers(papers: list[Paper], window: RetrievalWindow, *,
                    presented: Collection[str] = (), include_seen: bool = False) -> list[Paper]:
    """Choose latest stored revisions first; never fall back to an older revision."""
    seen = set(presented)
    return [paper for paper in select_candidates(papers)
            if window.contains(paper.updated_at) and (include_seen or paper.paper_id not in seen)]


def select_entries(evaluations: list[EvaluationRecord], settings: DigestSettings) -> tuple[EvaluationRecord, ...]:
    matching = [record for record in evaluations
                if settings.min_score is None or record.response.result.score >= settings.min_score]
    matching.sort(key=lambda record: (-record.response.result.score,
                                      -record.paper.updated_at.timestamp(), record.paper.paper_id))
    return tuple(matching[:settings.max_entries])
