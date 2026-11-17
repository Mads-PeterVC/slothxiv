import pytest
from pydantic import ValidationError

from slothxiv.browsing import BrowseQuery, ReadStatus


@pytest.mark.parametrize("values", [
    {"lookback_days": 0}, {"lookback_days": True}, {"lookback_days": 1.5},
    {"min_score": -1}, {"min_score": 101}, {"min_score": True}, {"profile_name": " "},
])
def test_invalid_queries(values):
    with pytest.raises(ValidationError):
        BrowseQuery.model_validate({"profile_name": "graphs", "lookback_days": 7, **values})


def test_unmarked_paper_is_unread():
    status = ReadStatus(source="arxiv", source_id="2611.00001")
    assert status.is_read is False and status.updated_at is None
