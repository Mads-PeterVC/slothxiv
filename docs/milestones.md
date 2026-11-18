# Implementation milestones

## Milestone 1 — Retrieve and persist papers for a named profile

Completed on 2026-11-16. The behavior below is implemented and validated offline.
See the [retrieval guide](retrieval.md) for installation and use.

### Intended outcome

A `slothxiv scrape --profile <name>` command fetches arXiv candidates for a
configured research profile and preserves papers and retrieval history in SQLite.
The same workflow is independently callable as a library function.

### Included work

- Pydantic configuration for named profiles, separating arXiv retrieval settings
  from common profile settings.
- Shared paper models with source-qualified identity, source timestamps, and
  explicit revision information.
- An arXiv adapter behind a small source interface.
- SQLite persistence for papers, profile associations, retrieval runs, and
  observations, with a schema evolution approach.
- Application orchestration and a thin scrape command.
- User documentation, unit tests, and offline integration tests.
- Configurable configuration/data paths independent of the working directory.

### Exclusions

LLM execution, scoring, digest selection and rendering, the GUI, additional
sources, and cross-source deduplication are outside this milestone.

### Acceptance criteria

- A configured named profile can fetch and persist candidates.
- Repeated retrieval avoids duplicate paper revisions and preserves retrieval
  observations, following the revision policy agreed before implementation.
- Empty results are valid; failures and incomplete runs are distinguishable from
  successful completed runs.
- Installed usage works outside the repository directory.
- User documentation describes the implemented behavior and configuration.

### Validation

- Unit tests use fixture responses for parsing, malformed results, and date
  boundaries.
- Offline integration tests exercise retrieval and real temporary SQLite storage,
  including repeat retrieval, revisions, empty results, and failures.
- Verify installed CLI usage from another working directory using temporary
  configuration and data, without live network access.
- Run `uv run --group dev pytest` and
  `uv run --group docs zensical build --strict`.

### Agreed decisions

These choices are agreed and implemented for milestone 1.

| Decision | Agreement |
| --- | --- |
| Configuration | TOML, platform-appropriate user configuration/data locations, and explicit path overrides |
| Migrations | Schema version and ordered migrations from the first schema |
| Profile selection | Require explicit `--profile` initially |
| Retrieval window | Source update time, timezone-aware UTC boundaries, and separately recorded local retrieval time |
| Revisions | Preserve each observed source revision under a stable paper identity, with repeat observations recorded separately |
| Lookback default | Require an explicit configured window initially |
| Query semantics | Match any configured category AND any configured keyword, searching keywords in titles and abstracts; either group may be used alone |
| Window boundaries | `[run_started_at - lookback, run_started_at)` in UTC, calculated once per run; include the lookback start and exclude the run start |

Revision preservation covers revisions observed during retrieval; fetching unseen
historical revisions is outside this milestone. Exact platform paths and filenames
are documented in the retrieval guide.

### Completion evidence

- `uv run --group dev pytest`: 62 tests passed, covering parsing, window edges,
  pagination failures, repeat retrieval, revisions, partial failures, interruptions,
  schema handling, configuration paths, and CLI errors.
- Installed entry-point retrieval ran outside the repository with fixture HTTP,
  temporary TOML/SQLite files, and no live network access.
- `uv build`: built the source distribution and wheel successfully.
- Installed the wheel as a uv tool in temporary tool/bin directories using Python
  3.12 and cached dependencies; `slothxiv scrape --help` passed outside the checkout.
- `uv run --group docs zensical build --strict`: passed with no issues.

Live arXiv checks were not performed. Source result changes can affect pagination;
detected inconsistencies fail the run. Evaluation and digest work remain outside
this milestone.

## Milestone 2 — Evaluate and rank stored papers for a named profile

Completed on 2026-11-16. The behavior below is implemented and validated offline.
See the [ranking guide](ranking.md) for configuration, execution, and history.

### Intended outcome

`slothxiv rank --config /path/to/config.toml --profile graphs` evaluates stored
candidates against profile research interests, preserves results in SQLite, and
displays a ranked list with scores and justifications. The terminal output also
identifies the database path. The same workflow is callable through the library.

### Included work

- Profile evaluation instructions distinct from retrieval keywords.
- A provider-independent interface with structured requests and results, and
  Claude CLI as the first and only agent adapter in this milestone.
- Pydantic-validated results with explicit paper identity, integer relevance
  score, justification, and generated keywords distinct from source keywords.
- SQLite migrations and evaluation history preserving paper revision, profile
  settings, prompt version, agent/model identity where available, execution
  timestamps, completion status, and failures.
- A thin rank command, readable terminal results, library orchestration,
  documentation, and offline unit/integration tests.

### Agreed behavior

| Decision | Agreement |
| --- | --- |
| Candidates | Latest stored source revision of each paper associated with the selected profile; no additional date window initially |
| Scores | Integer 0–100: 0 unrelated, 25 tangential, 50 moderately relevant, 75 strongly relevant, 100 directly addresses the profile's central interests |
| Model | Sonnet initially; model selection is configurable so users can switch to Opus or another supported Claude model without code changes |
| Prerequisites | Claude CLI installed and authenticated beforehand; unattended runs fail clearly when authentication is needed |
| Execution | Noninteractive execution with no agent tools and a configurable per-paper timeout |
| Batching | One paper per agent invocation, processed sequentially |
| Reuse | Skip successful evaluations when paper content, evaluation instructions, prompt version, and agent/model configuration match |
| Re-evaluation | An explicit option forces new evaluations while preserving earlier results |
| Failures | Continue with other papers after an individual evaluation fails, preserve successes, record failures, and exit nonzero if any candidate fails; no automatic retries |
| Ordering | Score descending, source update time descending, then source-qualified identifier |
| Trial runs | Optional candidate limit; select by source update time descending, then source-qualified identifier before applying the limit |

External paper metadata is untrusted content, separated from instructions.
Results must identify the requested paper explicitly; response ordering is not
an identity mechanism. Python owns candidate selection, persistence, and ranking;
the adapter owns subprocess execution and response translation.

### Exclusions

Digest construction and output writers, full-paper/PDF retrieval, the GUI,
additional agent adapters, parallel evaluation, automatic retries, and user
ratings are outside this milestone. Terminal ranking output does not establish
future digest selection or repeat-inclusion policies.

### Implemented execution contract

- Verified flags against Claude Code 2.1.325 help and official documentation.
  The adapter uses noninteractive JSON/schema output, safe mode, an empty tool
  set and strict empty MCP configuration, disabled slash commands, `dontAsk`,
  no session persistence, a custom system prompt, stdin paper data, and a
  temporary working directory. Existing authentication remains available.
- Profiles have an optional `evaluation` section with required `instructions`,
  configurable `model` (default `sonnet`), and positive integer `timeout_seconds`
  (default 120, maximum 86400). Retrieval-only profiles remain compatible.
- `rank` supports `--profile`, `--config`, `--database`, `--limit`, and `--force`.
  Model selection is explicit in the invocation, preserved in provenance, and
  included in reuse matching. Reported model identities are preserved when
  available. Aliases do not guarantee fixed underlying model versions.
- Latest stored revision is selected by source update time, with numeric revision
  tie-breaking for decimal revisions and lexical tie-breaking otherwise. Trial
  selection limits apply before reuse. Ranking returns successful selected
  candidates, including weak scores; digest thresholds remain outside scope.

### Acceptance criteria

- Stored profile candidates can be evaluated and ranked without another scrape.
- Validated evaluations persist across process invocations and remain associated
  with their exact paper revision, profile, and evaluation run.
- Matching successful evaluations are reused; changed evaluation inputs and
  forced re-evaluation create new history without overwriting earlier results.
- Invalid, missing, duplicate, or mismatched paper results cannot become
  successful evaluations. Agent failures, interruptions, and partial runs are
  distinguishable from successful completed runs.
- Scores and tie-breaking determine ranking in Python, with useful terminal
  results and an explicit database path.
- Installed usage remains independent of the working directory; milestone 1
  data remains usable after schema migration.

### Validation

- Offline unit tests cover prompt construction, structured result validation,
  subprocess failures/timeouts, reuse rules, candidate selection, and ordering.
- Offline integration tests use fixture agent subprocess responses and real
  temporary SQLite storage for persistence, migrations, re-evaluation, partial
  failures, and CLI behavior. No credentials, installed agent, network access,
  or paid calls are required by the default suite.
- Run `uv run --group dev pytest` and
  `uv run --group docs zensical build --strict`; verify installed CLI usage.
- A small live Claude CLI trial may be explicitly requested after offline
  validation; it is separate from the default tests.

### Completion evidence

- `uv run --group dev pytest`: 112 passed in 2.49 seconds. Includes fixture
  executable subprocesses, installed entry-point ranking outside the checkout,
  model changes, re-evaluation, malformed results, partial failures, interruptions,
  abandoned runs, fatal storage errors, provenance, and migration from schema 1.
- `uv build`: source distribution and wheel built successfully.
- Installed the wheel as a uv tool using temporary tool/bin directories, Python
  3.12, and cached dependencies; `rank --help` passed outside the repository.
- Strict documentation build and whitespace validation are recorded in the
  development log.

No live Claude evaluation was performed. Installed CLI help and official docs
establish the supported invocation contract; actual provider execution and score
quality remain to be checked in an explicitly requested live trial. Alias reuse
cannot detect an underlying provider model change without a fresh invocation.

## Milestone 2 follow-up — Readable terminal and explicit result formats

Completed on 2026-11-16. See [CLI output formats](output.md).

### Intended outcome and scope

Make existing `rank` and `scrape` results readable interactively using Rich,
while supporting explicit plain, Markdown, and raw structured JSON results for
downstream use. This follows the user's request after milestone 2; it does not
change evaluation or retrieval policies.

Included work: Rich as a runtime dependency, separate presentation writers,
`--format auto|rich|plain|markdown|json`, automatic Rich selection for terminal
stdout and plain selection for redirection, stderr diagnostics, documentation,
and offline verification. No digest construction, new selection policies,
schema changes, or arbitrary historical-run export are included.

### Acceptance criteria and validation

- Rich paper panels make scores, metadata, justifications, keywords, and reuse
  status easy to distinguish and wrap at narrow terminal widths.
- Plain and Markdown source output bypass Rich presentation. JSON stdout is one
  complete result object without a human summary or ANSI styling.
- External metadata is displayed literally in Rich and escaped in Markdown.
- Partial failures retain successful results, machine-readable failure details,
  stderr diagnostics, and nonzero exit status.
- Offline tests cover writer content, narrow rendering, terminal detection,
  CLI format selection, structured scrape output, and partial-failure JSON.
  Run the full pytest suite and strict documentation build; inspect a sample
  Rich rendering and build the package.

### Completion evidence

- `uv run --group dev pytest`: 130 passed in 2.72 seconds.
- `uv build`: source distribution and wheel built successfully with Rich.
- `uv run --group docs zensical build --strict`: passed with no issues.
- Inspected a synthetic 80-column Rich ranking; automated rendering checks cover
  40-, 80-, and 120-column layouts, literal metadata, and unstyled JSON/Markdown.
- `git diff --check`: passed. No live retrieval or model calls were made.

## Milestone 3 — Persistent research digests

Scope, behavior, acceptance criteria, and validation agreed on 2026-11-16.
Completed on 2026-11-16 and validated offline. See the [digest guide](digests.md)
for configuration, execution, failure semantics, history, and library use.

### Intended outcome

An unattended `slothxiv digest --profile <name>` workflow retrieves candidates,
evaluates eligible stored papers, selects relevant papers not previously shown
to the profile, preserves a structured digest, and renders it. Selection considers
the independent digest window across storage, not only the latest scrape.
Shared library selection also supports future GUI views that include previously
presented papers without changing read or presentation history.

### Agreed selection direction

- CLI digest requests should return relevant papers not previously presented to
  the selected profile.
- Repeat exclusion uses the stable source-qualified paper identity across
  revisions: a new revision alone does not make an already-presented paper
  eligible again. Revision/evaluation history remains preserved separately.
- Use source update time for digest eligibility, with the half-open UTC window
  `[digest_started_at - digest_lookback, digest_started_at)` anchored once per
  workflow. Require an explicit configured digest lookback, independent of
  retrieval lookback. For example, retrieve two days but select from seven days
  of stored papers; neither duration is an implicit default.
- Apply window and unseen-paper filtering together. A wider explicitly requested
  window still excludes presented papers unless repeats are explicitly requested.
- The future GUI should support the best papers over the last X days, regardless
  of whether those papers appeared in a CLI digest.
- Shared selection functions must keep presentation-history filtering independent
  of window, threshold, and ranking logic. The CLI supplies its unseen-paper
  policy; a GUI can query the same stored papers/evaluations without that filter.
- Keep paper read status separate from digest membership. Querying or constructing
  a ranked view must not itself mark papers as read or presented; delivery/history
  recording belongs to the workflow, separate from selection and rendering.
- Implement the CLI now as the next milestone, preparing shared boundaries for
  the GUI without implementing GUI behavior prematurely.

### Included work

- Pydantic digest models containing paper and evaluation snapshots sufficient for
  rendering without another LLM call.
- Independent per-profile digest lookback, optional minimum score, and optional
  maximum entry count. Apply the score threshold before the count limit; preserve
  the existing deterministic score/update-time/paper-identity ordering. Empty
  digests are valid and weak matches are never added to meet a quota.
- End-to-end `digest` orchestration, a stored-evaluations-only mode, and explicit
  `--include-seen` to disable repeat exclusion while retaining other filters.
- Shared selection, digest construction, persistence, and separate Rich, plain,
  Markdown, and JSON writers; keep business logic outside CLI handlers.
- Ordered SQLite migrations for digest snapshots, membership, workflow completion,
  delivery status, and failures, preserving existing retrieval/evaluation data.
- Saved-digest rendering from original snapshots without fetching, evaluating,
  or creating new presentation membership.
- User documentation and offline unit/integration tests.

### Agreed workflow and failure behavior

| Area | Agreement |
| --- | --- |
| Normal digest | Retrieve, evaluate eligible unseen candidates within the digest window, then select and render; with `--include-seen`, candidates may include earlier-presented papers |
| Evaluation reuse | Require matching paper content, evaluation instructions, prompt/version, and agent configuration; preserve the existing evaluation history |
| Stored-only | No external calls; select matching existing successful evaluations and report how many otherwise-eligible candidates lack them |
| Required stage failure | Preserve retrieval/evaluation progress, exit nonzero, and do not publish a completed digest |
| Presentation | Mark papers presented only after output completes successfully; report any subsequent history-recording failure rather than claiming success |
| Output failure | Preserve failure/delivery provenance without marking the selected papers successfully presented |
| Saved rendering | Use original digest snapshots, with no new retrieval, evaluation, or presentation membership |

Output completion records successful writing, not proof that a human read the
papers. External output and SQLite history cannot be one atomic transaction:
if writing succeeds but history recording fails, report that failure and do not
claim exactly-once delivery. Keep user read status separate.

### Exclusions

Generated introductory prose, scheduling, email or other delivery integrations,
the GUI, PDF/full-paper evaluation, additional sources/agents, and cross-source
deduplication remain outside this milestone.

### Acceptance criteria

- A configured profile can produce a digest through the complete workflow and
  select eligible papers stored before the latest retrieval run.
- Explicit independent digest windows use the agreed timestamp and boundaries;
  thresholds precede limits and ranking is deterministic.
- Default repeat exclusion is per-profile and spans source revisions.
  `--include-seen` retains date/score filters; broader windows alone do not
  enable repeats. Shared queries can include presented papers without side effects.
- Only evaluations compatible with current inputs are used. Stored-only mode
  makes no external calls and reports candidates omitted for missing compatible
  evaluations. An empty result remains valid.
- Paper/evaluation snapshots, digest membership, and completion/delivery history
  persist. Required stage and writer failures do not consume unseen papers.
  Post-output history failures are surfaced with nonzero status.
- All four output writers render the structured digest without invoking an LLM;
  a saved digest reproduces its original content after underlying papers, profiles,
  or evaluations change, without creating new presentation membership.
- Installed usage works outside the repository with explicit/configured paths,
  and existing databases migrate without losing history.

### Validation

- Unit tests cover window edges, latest revision identity, thresholds before
  limits, deterministic ordering, repeat policy/overrides, compatible evaluation
  selection, and structured digest/writer behavior.
- Offline integration tests exercise real temporary SQLite storage, fixture
  retrieval and agent subprocess boundaries, full orchestration, stored-only
  omission reporting, independent retrieval/digest windows, empty digests,
  per-profile membership, stage/output/history-recording failures, migrations,
  and immutable saved-digest rendering.
- Run `uv run --group dev pytest`, `uv build`, and
  `uv run --group docs zensical build --strict`. Verify installed CLI behavior
  outside the repository; inspect representative Rich/Markdown/JSON output.
- No live network or paid model calls in default validation. Any live trial
  remains explicit and opt-in.

### Implemented configuration and commands

- Profiles have optional `digest` settings with required positive integer
  `lookback_days`, optional integer `min_score` (0–100), and optional positive
  integer `max_entries`. Existing retrieval/ranking profiles remain compatible.
- `digest --profile NAME` orchestrates the full workflow; `--stored-only` uses
  existing compatible evaluations, `--include-seen` enables repeats, and
  `--lookback-days` overrides only the configured digest window.
- `digest --saved DIGEST_ID` renders original snapshots with no selection options,
  profile requirement, external calls, or new presentation membership.
- Existing `--config`, `--database`, and all output format options apply. Output
  is flushed before transactional presentation recording. Schema 3 adds separate
  workflow, snapshot/membership, delivery, and stable presentation-history tables.

### Completion evidence

- `uv run --group dev pytest`: 188 passed in 4.25 seconds, including fixture-agent
  executable CLI runs, independent windows, compatibility/omissions, repeat policy,
  saved-snapshot immutability, schema upgrades, stage/writer/flush/history failures,
  interrupted/abandoned work, and all output formats at multiple terminal widths.
- `uv build`: source distribution and wheel built successfully.
- An isolated uv-tool wheel installation ran stored-only JSON digest creation and
  saved Markdown rendering outside the repository using temporary configuration
  and storage. Representative Rich/Markdown output and JSON round-trip were checked.
- Strict documentation build and whitespace checks are recorded in the development log.

No live source or model calls were performed. Output and history are not an atomic
external transaction, and concurrent new digests can overlap; run them sequentially
per profile. Scheduling, GUI, user read/rating state, recovery of abandoned work,
and exactly-once delivery remain outside this milestone.

## Milestone 4 — Local research browser

Scope and behavior agreed on 2026-11-16. NiceGUI selected on 2026-11-16.
Implementation and automated validation are in progress. Real-browser visual
verification is required before declaring completion.

### Intended outcome

A locally launched GUI lets the user select a profile, browse the best stored
papers over the last X days, inspect paper/evaluation details, and explicitly
mark papers read or unread. Earlier digest inclusion does not exclude papers.
Browsing makes no source or model calls and does not create presentation history.

### Included work

- Local launch entry point with configurable configuration/database paths,
  independent of the working directory. Isolate GUI dependencies/integration
  so existing CLI/library usage does not require the GUI.
- Profile selection, a source-update-time window control, minimum score control,
  and existing deterministic score/update-time/paper-identity ranking.
- Shared application/query functions using current paper content, evaluation
  instructions, prompt/version, and agent configuration to identify compatible
  successful evaluations. Keep business logic outside UI callbacks.
- A ranked list showing titles, scores, dates, and read status, and a detail view
  showing abstracts, justifications, authors, paper links, source keywords, and
  generated keywords as distinct fields.
- Clear empty states and reporting of candidates lacking compatible evaluations.
- Explicit persisted read/unread controls, validated application data, and an
  ordered SQLite migration preserving retrieval, evaluation, and digest history.
- User documentation and offline application/storage/UI validation.

### Agreed behavior and boundaries

- A GUI view shows the best papers within its selected window regardless of
  previous digest membership, using compatible successful evaluations and the
  same deterministic ranking as existing workflows.
- Use source update time and half-open UTC boundaries, consistent with digests.
  Reading stored data does not fetch, evaluate, create a digest, record output
  delivery, mark papers presented, or automatically mark papers read.
- Read status belongs to stable source-qualified paper identity, shared across
  profiles. New revisions retain that status. Only explicit user actions change it.
  Computed relevance scores and profile-specific evaluations remain separate.
- Data access is limited to stored papers/evaluations and explicit read-status
  writes. Retrieval and evaluation remain CLI operations for this milestone.
- NiceGUI is the selected framework, isolated behind shared Python application
  services. Raise any implementation choices that would change product behavior.

### Exclusions

User relevance ratings, score-comparison analysis, scheduling, GUI retrieval or
evaluation/digest controls, additional sources/agents, full-paper/PDF evaluation,
remote hosting, and multi-user account management remain outside this milestone.

### Acceptance criteria

- A local browser can open configured storage, select a named profile, and display
  correctly filtered/ranked compatible results with useful details and empty states.
- Date/score controls follow shared selection logic, include earlier-presented
  papers, and clearly report missing compatible evaluations.
- Browsing has no effects on read state, digest membership, or presentation/delivery
  history, and performs no retrieval or model execution.
- Explicit read/unread actions persist across restarts and profile changes, and
  across revisions of the same source-qualified paper. Other papers are unaffected.
- Existing databases migrate without loss of retrieval/evaluation/digest history;
  CLI usage and the package remain usable without the optional GUI integration.
- Launch and documented paths work outside the repository; external metadata is
  displayed safely rather than treated as executable content or UI instructions.

### Validation

- Offline unit/integration tests cover profile selection, window boundaries,
  score filtering and tie-breaking, compatible evaluation selection, missing/empty
  states, inclusion of presented papers, and absence of workflow side effects.
- Use temporary SQLite storage to test read/unread persistence across profiles,
  revisions, and reopening, plus migration/history preservation and failure paths.
- Verify the chosen GUI's local launch, widget interactions, paper/detail views,
  and read controls against fixture data without credentials or paid/network calls.
  Inspect representative populated and empty views in a browser.
- Run the full default pytest suite, relevant GUI checks, `uv build`, and
  `uv run --group docs zensical build --strict`. Verify installed launch outside
  the repository and CLI operation without the GUI extra.

### Implemented interface and automated validation

- NiceGUI 4 is an optional `gui` extra. `slothxiv gui` accepts configuration and
  database overrides, an optional initial profile, local port (default 8080),
  and `--no-open`. It binds only to `127.0.0.1` with development reload disabled.
- Shared browsing models/services and compatible-evaluation lookup have no GUI
  dependency. Schema 4 adds global stable-identity read state with transactional
  writes. Existing histories and stored-only digest behavior are preserved.
- The interface has profile/window/score controls, selectable paginated results,
  literal-text details, explicit read/unread controls, and missing/empty/error states.
  Initial filters use configured digest settings when present, otherwise retrieval
  lookback and no score threshold. GUI results have no digest entry-count limit.
- Full offline suite with GUI dependencies: 217 passed in 4.80 seconds. A fresh
  environment without NiceGUI passed 210 tests with the optional UI module skipped.
  Local JS/CSS/font serving, UI interactions, failures, migrations, and shared read
  state are tested with temporary storage and no source/model calls.
- Package build and strict documentation build passed. Isolated base-wheel CLI
  help works without NiceGUI, and missing GUI support has an actionable diagnostic.
  The GUI-enabled wheel starts outside the repository and returns a valid empty
  page from temporary storage over localhost HTTP.

### Outstanding acceptance

Real-browser inspection of populated and empty views remains blocked: the computer
use tool reported "Computer Use permissions are not granted". Automated simulated
UI and HTTP/resource checks do not replace that visual/interaction acceptance
check. Milestone 4 remains open until browser verification is completed.
