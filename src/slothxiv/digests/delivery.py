"""Output completion and presentation recording, independent of output format."""

from collections.abc import Callable

from slothxiv.digests import Digest
from slothxiv.digests.workflow import DigestError
from slothxiv.storage.digests import DigestStore


def deliver_digest(digest_id: str, store: DigestStore, writer: Callable[[Digest], None], *,
                   format: str, replay: bool = False) -> Digest:
    """Writer must flush its output before returning. Replay never adds membership."""
    digest = store.get_digest(digest_id)
    delivery_id = store.start_digest_delivery(digest_id, format, replay)
    written = False
    try:
        writer(digest)
        written = True
        store.complete_digest_delivery(delivery_id)
    except BaseException as error:
        if replay:
            detail = ("saved output was written, but delivery history could not be recorded"
                      if written else "saved rendering failed; presentation history is unchanged")
        else:
            detail = ("output was written, but presentation history could not be recorded"
                      if written else "output failed; papers were not marked presented")
        try:
            store.fail_digest_delivery(delivery_id, f"{detail}: {type(error).__name__}: {error}")
        except Exception as recording_error:
            error.add_note(f"Could not record delivery failure: {recording_error}")
        if not isinstance(error, Exception):
            raise
        raise DigestError(digest_id, f"{detail}: {error}") from error
    return digest
