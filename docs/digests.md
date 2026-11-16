# Digest library

Milestone 3 library selection, preparation, delivery, persistence, and output
writers are implemented. The `digest` CLI integration remains outstanding.
Existing `scrape` and `rank` commands continue to work.

## Configuration

Add optional digest settings to a profile with retrieval and evaluation settings:

```toml
[profiles.graphs.digest]
lookback_days = 7
min_score = 75
max_entries = 10
```

`lookback_days` is a required positive integer, independent of retrieval lookback.
The example is not a default. `min_score` is optional (integer 0–100) and
`max_entries` is optional (positive integer); omitted filters impose no constraint.

## Preparation and delivery

```python
from pathlib import Path

from slothxiv.config import default_database_path, load_config
from slothxiv.digests.delivery import deliver_digest
from slothxiv.digests.workflow import prepare_digest
from slothxiv.output import TerminalOutput
from slothxiv.storage.sqlite import SQLiteStore

config = load_config(Path("/path/to/config.toml"))
output = TerminalOutput("markdown")
with SQLiteStore(config.storage.database or default_database_path()) as store:
    digest = prepare_digest("graphs", config.profiles["graphs"], store, stored_only=True)
    deliver_digest(digest.digest_id, store,
                   lambda snapshot: output.digest(snapshot, store.path), format="markdown")
```

Normal preparation retrieves and evaluates eligible candidates. `stored_only=True`
makes no external calls, selects compatible existing successful evaluations, and
reports candidates lacking them. `include_seen=True` disables presentation-history
filtering while retaining window/score/count selection. Paper source update time
uses the half-open UTC window anchored once at workflow start. The threshold
precedes the entry limit; empty digests are valid. Repeat exclusion is per-profile
and spans revisions of a stable source-qualified paper identity.

Preparation saves snapshots without marking papers presented. Output callbacks
must finish and flush before returning. Delivery then records presentation and
completion atomically in SQLite; read status is independent. Failures preserve
progress and provenance. Output and SQLite are not one atomic external transaction:
a post-output history failure is reported rather than claiming exactly-once delivery.

All Rich/plain/Markdown/JSON writers consume the structured snapshot without
further model calls. `deliver_digest(..., replay=True)` renders the saved original
without adding presentation membership or changing original workflow status.
Pure functions in `slothxiv.digests.selection` also support future GUI queries
without creating digests or modifying presentation/read state.

Schema 3 adds workflow, snapshot/membership, delivery, and stable presentation
history tables while preserving existing retrieval/evaluation history. History is
available through `list_digest_runs`, `get_digest`, and `list_digest_deliveries`.
New workflows should run sequentially per profile; independent concurrent
preparations may overlap. Abandoned-run recovery and GUI implementation remain
outside scope. See the [milestone specification](milestones.md).
