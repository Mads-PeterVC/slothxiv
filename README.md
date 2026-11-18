# slothxiv

A Python tool for retrieving research papers for named profiles and preserving
discovery and evaluation history in SQLite. Claude CLI can evaluate and rank
stored candidates. The digest command combines retrieval, evaluation, and selection
of relevant papers not previously presented to the profile.

## Retrieve papers

```sh
uv tool install .
slothxiv scrape --config /absolute/path/to/config.toml --profile graphs
```

Example configuration:

```toml
[profiles.graphs]
lookback_days = 2

[profiles.graphs.arxiv]
categories = ["cs.LG"]
keywords = ["graph learning"]
```

See the [retrieval guide](docs/retrieval.md) for default locations, path overrides,
query and window semantics, history, failures, and library usage.

## Rank stored papers

Install and authenticate Claude CLI, then add evaluation instructions to a profile:

```toml
[profiles.graphs.evaluation]
instructions = "Prioritize methodological contributions to graph representation learning."
model = "sonnet" # Change to "opus" or another supported model when desired.
timeout_seconds = 120
```

```sh
slothxiv rank --config /absolute/path/to/config.toml --profile graphs --limit 3
```

Results include relevance scores, justifications, and generated keywords. Successful
evaluations persist and are reused when inputs match; `--force` preserves history
while evaluating again. See the [ranking guide](docs/ranking.md) for configuration,
execution prerequisites, selection, reuse, failures, and library use.

Interactive output uses Rich for readable paper panels. Use `--format plain`,
`--format markdown`, or `--format json` for undecorated or structured output;
redirected output defaults to plain text. See [CLI output formats](docs/output.md)
for downstream usage and error handling.

## Produce a digest

Add independent digest settings to a profile with retrieval and evaluation settings:

```toml
[profiles.graphs.digest]
lookback_days = 7
min_score = 75
max_entries = 10
```

```sh
slothxiv digest --config /absolute/path/to/config.toml --profile graphs
slothxiv digest --config /absolute/path/to/config.toml --profile graphs --stored-only --format markdown
slothxiv digest --saved DIGEST_ID --database /absolute/path/to/slothxiv.sqlite3 --format json
```

The digest window is independent of retrieval. `--stored-only` makes no external
calls and reports missing compatible evaluations. `--include-seen` allows repeats;
`--lookback-days` overrides the digest window. Saved snapshots can be rendered
again without altering presentation membership. See the [digest guide](docs/digests.md)
for selection, output completion, history, and library use.

Project requirements and agent instructions are in [AGENTS.md](AGENTS.md).

## Browse stored research

Install optional GUI support and launch the local NiceGUI interface:

```sh
uv run --extra gui slothxiv gui --config dev/test-profile.toml
```

For installed usage, use `uv tool install 'slothxiv[gui]'`. Browse by profile,
time window, and score; inspect abstracts/evaluations and explicitly mark papers
read or unread. Read status persists across profiles and revisions. Browsing makes
no retrieval or model calls and includes papers already presented in digests.
See the [browser guide](docs/browser.md) for paths, optional installation,
launch controls, and current validation status.
Development context is recorded in the [development log](docs/development-log.md).

## Tests

```sh
uv sync --group dev
uv run --group dev pytest
```

Unit tests in `tests/unit/` mirror the package layout; offline integration tests
belong in `tests/integration/`. The default suite is intended to run quickly in CI
without network services, credentials, or installed LLM agents. See `AGENTS.md`
for testing and module organization guidance.

## Documentation

The documentation site uses [Zensical](https://zensical.org/docs/).

```sh
uv sync --group docs
uv run --group docs zensical serve
```

To build the static site in `site/`:

```sh
uv run --group docs zensical build --strict
```
