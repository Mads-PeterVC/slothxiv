# Research digests

`slothxiv digest` retrieves, evaluates, selects, saves, and renders a research
digest. It defaults to relevant papers not previously presented to the selected
profile. Presentation is separate from user read status.

## Configure

Add independent digest settings to a profile with existing
[retrieval](retrieval.md) and [evaluation](ranking.md) settings:

```toml
[profiles.graphs]
lookback_days = 2

[profiles.graphs.arxiv]
categories = ["cs.LG", "stat.ML"]
keywords = ["graph learning", "graph neural networks"]

[profiles.graphs.evaluation]
instructions = "Prioritize methodological contributions to graph representation learning."
model = "sonnet"
timeout_seconds = 120

[profiles.graphs.digest]
lookback_days = 7
min_score = 75
max_entries = 10
```

Digest `lookback_days` is a required positive integer, independently of retrieval
lookback; there is no default duration. `min_score` is optional (integer 0–100)
and `max_entries` is optional (positive integer). Omit either to remove that
filter. The example values are not implicit defaults. Profiles without digest
settings still support `scrape` and `rank`.

## Complete workflow and selection

```sh
slothxiv digest --config /path/to/config.toml --profile graphs
```

From a checkout, prefix commands with `uv run`. For example, after adding the
evaluation and digest sections to your local file:

```sh
uv run slothxiv digest --config dev/test-profile.toml --profile graphs
```

Normal operation uses authenticated Claude CLI. Successful matching evaluations
are reused according to the [ranking reuse policy](ranking.md).

One aware UTC timestamp anchors the workflow. Retrieval uses its configured
lookback; digest selection independently queries stored papers by source update
time within `[digest_started_at - digest_lookback_days, digest_started_at)`.
Include the lower boundary and exclude the upper; a day is 24 hours. Publication
and local retrieval times do not govern selection. The example fetches two days
of updates but selects from seven days already in storage, including earlier runs.

Choose the latest stored revision of each associated paper using the same
update-time/revision ordering as `rank`. Do not fall back to an older revision
when the latest is outside the window. Exclude presented stable source-qualified
paper identities across revisions. Presentation in one profile does not exclude
a paper from another profile.

Evaluate or reuse all eligible unseen candidates, then apply the minimum score
before the entry limit. Sort by score descending, source update time descending,
and source-qualified identity ascending. Entry limits restrict output, not model
calls: candidates must be scored before choosing the best ones. Never add papers
below the threshold to fill a quota; an empty digest is valid. Only selected,
successfully output papers are marked presented. Other candidates remain eligible
while within the window, and their evaluations can be reused.

## Stored-only and overrides

```sh
slothxiv digest --config /path/to/config.toml --profile graphs --stored-only
slothxiv digest --config /path/to/config.toml --profile graphs --lookback-days 14
slothxiv digest --config /path/to/config.toml --profile graphs --include-seen
```

`--stored-only` performs no retrieval or agent invocation. Select successful
evaluations matching current paper content, evaluation instructions, prompt/version,
and agent configuration, including model and timeout. Report how many otherwise
eligible candidates lack compatible evaluations, before score filtering (a missing
score cannot be tested against the threshold). No compatible evaluations produces
an empty digest with an omission count. This mode creates and delivers a new
digest, recording presentation; it is not a read-only preview.

`--lookback-days` overrides the configured digest duration without changing the
retrieval lookback. A broader window still excludes presented papers.
`--include-seen` disables repeat exclusion while retaining window, score, and count
filters; flags can be combined. A new revision alone does not enable repeats.
Effective settings and flags are saved in the digest snapshot.

## Output and saved snapshots

All [output formats](output.md) are supported: Rich automatically in a terminal,
plain automatically when redirected, or explicit Markdown/JSON source:

```sh
slothxiv digest --config /path/to/config.toml --profile graphs --format markdown > digest.md
slothxiv digest --config /path/to/config.toml --profile graphs --format json > digest.json
slothxiv digest --saved DIGEST_ID --database /path/to/slothxiv.sqlite3 --format markdown
```

JSON stdout has `database` and `digest`. The digest contains its ID, profile and
configuration snapshot, agent identity, selection window, creation time, mode and
override flags, candidate/omission counts, stage run IDs, and complete selected
evaluation records with paper snapshots. Source and generated keywords remain
distinct. Every prepared digest is saved before writing; its ID appears in output.

`--saved` re-renders the original snapshot regardless of later paper, profile, or
evaluation changes. It needs no profile or Claude installation. With `--database`,
it needs no configuration file; alternatively use `--config` to resolve storage,
or the platform default. It cannot be combined with selection options. It makes
no external calls and adds no presentation membership, even if original output
failed. A separate replay delivery attempt is logged without changing the original
workflow's completion status.

## Persistence and failures

Schema 3 preserves retrieval/evaluation history and adds:

- `digest_runs`: effective settings, window, child stage IDs, status, times, error.
- `digests` and `digest_entries`: original snapshots and selected membership.
- `digest_deliveries`: output attempts, formats, replay flags, status, error.
- `presented_papers`: per-profile stable identities from successful original
  deliveries, independently of user read status.

Preparation starts as `running` and becomes `prepared` after snapshot/membership
are saved atomically. No papers are yet presented. Output must finish and flush;
then one SQLite transaction records presentation, completes delivery, and marks
the workflow `completed`.

A required retrieval/evaluation failure preserves progress, fails the digest run,
exits nonzero, and emits no completed digest. Successful evaluations remain reusable.
Writer/flush failures preserve the snapshot and failure history without presenting
selected papers. Ctrl-C attempts to record failure and exits 130. Abrupt termination
or storage failure may leave `running` or `prepared` work; neither means success.

Output and SQLite cannot form one transaction. If writing succeeds but history
recording fails, stderr reports that distinction and the command exits nonzero.
Stdout may already contain a complete digest; check the exit status. Papers may
appear again if history could not be recorded. Saved rendering never adds missing
presentation membership. There is no exactly-once delivery claim.

Run new digests sequentially per profile: unseen filtering reflects history at
preparation, so independently prepared concurrent digests may overlap. Abandoned
run recovery and scheduling remain outside scope.

## Library use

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
    history = store.list_digest_runs("graphs")
    attempts = store.list_digest_deliveries(digest.digest_id)
```

Preparation accepts custom/fixture `PaperSource` and `EvaluationAgent` boundaries
and an aware `started_at`. `DigestError` identifies the digest; interruptions
propagate. Custom delivery callbacks must finish and flush before returning.
Preparation alone does not mark papers presented.

Pure `eligible_papers` and `select_entries` functions in `slothxiv.digests.selection`
separate window/score selection from repeat policy and side effects. A future GUI
can query the best papers in a window with `include_seen=True` without creating
a digest, delivery attempt, or read/presentation state change.
