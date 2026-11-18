# Development log

This log preserves context beyond Git history. Add an entry for every change set,
including documentation, configuration, dependency, and instruction changes.
Use newest-first order and add separate descriptive headings for distinct changes
on the same date. One entry may cover a coherent set of related edits; an entry
does not require another entry solely to describe itself.

Each entry must explain what changed, why, how it was validated, and any remaining
questions or limitations. Record actual results rather than planned checks. Keep
earlier entries intact; describe later decisions in new entries and explicitly
correct factual mistakes when necessary. Never include credentials or private
profile contents.

## 2026-11-17 — Organize research browser work into focused commits

- Separated shared browsing/read-state services from the optional NiceGUI interface,
  launcher, GUI dependencies/tests, and user documentation. Temporary snapshots
  preserved the final source files and kept each commit independently usable.
- Validation: the backend snapshot passed 204 tests; the final GUI-enabled suite
  passed 217 tests in 6.01 seconds. The backend documentation build and whitespace
  checks passed. Final documentation is validated before commit creation.
- Local profiles, databases, environments, and generated artifacts remain excluded.
  Real-browser visual verification is still pending; committing does not close
  milestone 4. No runtime behavior changed during commit preparation.

## 2026-11-17 — Add shared research browsing and persistent read status

### Changes and rationale

- Added framework-independent browser query/result/read models and application
  services for stored-paper filtering, compatible evaluations, deterministic
  ordering, and clear missing/empty states. Presented papers remain included.
- Shared evaluation lookup with stored-only digests and added schema 4 for explicit
  global read/unread status under stable source-qualified identity. Read actions
  survive profile/revision changes and use short-lived transactional connections.
- Added offline selection, side-effect, migration, source-identity, persistence,
  and failure-path checks. NiceGUI presentation, its optional dependencies, and
  GUI launch are assembled in the following focused commit.

### Validation

- Backend-only snapshot: `uv run --group dev pytest` passed all 204 tests in 6.15
  seconds without NiceGUI. Its strict documentation build passed with no issues.
- No live paper/model calls or personal data changes. Full milestone 4 acceptance,
  including the previously blocked browser inspection, remains outstanding.

## 2026-11-16 — Implement optional NiceGUI research browser

### Changes and rationale

- Recorded the user's NiceGUI selection and implemented the milestone 4 browser
  as an optional NiceGUI 4 integration. Added isolated `gui` runtime and `gui-test`
  dependency groups; pytest-asyncio belongs to development dependencies. Existing
  CLI commands and help do not import NiceGUI.
- Added framework-independent browsing models/services, compatible-evaluation
  lookup shared with stored-only digests, and pure window/score/ranking selection
  including previously presented papers. Missing evaluations and empty states
  remain explicit. Each UI operation uses a short-lived SQLite connection.
- Added schema 4 with transactional read/unread status keyed by stable paper
  source/identity, shared across profiles and revisions. Browsing itself changes
  neither read state nor digest/presentation history; failed writes preserve state.
- Added `slothxiv gui`, local-only launch, path/profile/port controls, optional
  browser opening, profile/window/score filters, stable-ID paper selection,
  paginated results, literal-text abstracts/justifications/keywords, source links,
  explicit read actions, and error states. Styles/assets are local and Tailwind
  runtime styling is disabled. No download, model, or digest workflow controls.
- Added the browser guide, README/site updates, and automated acceptance coverage.
  Personal profiles, credentials, databases, and browser state were untouched.

### Validation

- `uv run --group dev --group gui-test pytest`: 217 passed in 4.80 seconds. Includes
  core browsing/persistence, all previous workflows, NiceGUI simulated interactions,
  literal metadata, profile/filter/read actions, error handling, local script/CSS/
  font serving, migrations from schema 3, source namespaces, and read persistence.
- Fresh temporary checkout/environment without NiceGUI: `uv run --group dev pytest`
  passed 210 tests with only the optional GUI module skipped (5.07 seconds).
- An initial GUI test used an unsupported `exact` argument to NiceGUI's simulated
  user lookup; corrected it. Replaced deprecated dynamic pytest configuration with
  explicit async settings. The final full suite passes without those warnings.
- `uv build`: source distribution and wheel built successfully.
- Installed the base wheel into temporary uv-tool directories: CLI command help
  works without NiceGUI and missing GUI support produces installation guidance.
  Installed the GUI extra and launched outside the repository; the localhost
  server returned a valid empty page with temporary configuration/storage.
- The first offline GUI-wheel install lacked a cached aiohttp artifact; the
  approved registry-enabled retry succeeded. No paper or model requests were made.
- `uv run --group docs zensical build --strict`: passed with no issues.
  `git diff --check`: passed. Final log/status updates are checked before handoff.

### Remaining acceptance and limitations

- Milestone 4 remains open pending real-browser visual/interaction verification.
  Browser inventory was unavailable and native Chrome access returned "Computer
  Use permissions are not granted". Requested computer-use access while finishing
  independent checks; simulated UI/HTTP checks are not presented as visual QA.
- The first fixture preview port was already occupied. Retried on another local
  port; no existing listener was stopped. Isolated wheel validation used a fresh
  ephemeral port and shut its own server down afterward.
- Profiles/configuration are loaded at launch; read/database changes appear on
  refresh or profile selection. Live multi-client synchronization, GUI workflow
  controls, user ratings, and embedded/downloaded paper reading remain future work.

## 2026-11-16 — Agree milestone 4 local research browser

### Changes and rationale

- Recorded approval of a stored-data research browser with profile/window/score
  controls, ranked paper lists, detail views, clear missing/empty states, and
  explicit persisted read/unread controls. The GUI includes previously presented
  papers and uses compatible existing evaluations without source or model calls.
- Read status uses stable source-qualified paper identity, shared across profiles
  and retained across revisions. Browsing itself does not change read state,
  digest membership, or presentation history.
- Added milestone 4 scope, exclusions, acceptance criteria, and validation to
  `docs/milestones.md` and updated `AGENTS.md`. Keep GUI integration optional and
  business logic in shared application functions. Ratings, analysis, scheduling,
  and GUI workflow controls remain outside scope.
- Panel remains a candidate pending suitability verification; framework selection
  was not implied by approval of the product scope. No runtime code changed.

### Validation

- Reviewed the milestone against the approved browser proposal and shared
  read-status decision. Runtime tests were not run for documentation-only planning.
- `uv run --group docs zensical build --strict`: passed with no issues.
- `git diff --check`: passed.

### Remaining questions and limitations

- Milestone 4 is agreed but not implemented. Verify the GUI framework, then
  document concrete launch/configuration/UI details during implementation; raise
  any discovered conflicts with the agreed product behavior.

## 2026-11-16 — Organize milestone 3 into focused commits

- Separated the independently usable digest library/persistence/writer changes
  from the digest CLI, CLI tests, and final user documentation. Temporary commit
  snapshots preserve the final source files and keep each commit usable.
- Validation: the library snapshot passed 177 tests and a strict documentation
  build; the final implementation passed all 188 tests in 3.90 seconds.
  Whitespace checks passed. Local profiles, databases, and generated artifacts
  remain excluded. No runtime behavior changed during commit preparation.

## 2026-11-16 — Complete milestone 3 persistent research digests

### Changes and rationale

- Added validated per-profile digest settings with explicit independent lookback,
  optional score threshold and entry limit, structured digest snapshots, and pure
  latest-revision/window/repeat/score selection functions for CLI and future GUI use.
- Added digest preparation orchestration reusing retrieval and evaluation services.
  One timestamp anchors separate retrieval/digest windows; only eligible candidates
  are evaluated. Stored-only makes no external calls and reports missing compatible
  evaluations. Stage-start hooks preserve child history links on interruptions.
- Added schema 3 as an ordered migration preserving existing history. Digest runs,
  snapshot membership, deliveries/replays, and stable per-profile presentation
  records are separate. Preparation does not mark papers presented. After flushed
  output, one SQLite transaction completes delivery and records presentation.
- Added the `digest` CLI with stored-only, include-seen, window override, and saved
  rendering. Replays use original snapshots without current profile requirements,
  external calls, new presentation membership, or changes to original run status.
- Added Rich/plain/Markdown/JSON digest writers, including safe Markdown paper
  links and distinct source/generated keywords. Rich broken pipes propagate through
  application failure handling rather than redirecting process-wide stdout.
  Stage, output, flush, and post-output history failures preserve provenance and
  do not falsely consume unseen papers or claim successful delivery.
- Added the digest guide, README/site/output updates, completion evidence, and
  current instruction updates. Personal profiles and databases were untouched.

### Validation

- `uv run --group dev pytest`: 188 passed in 4.25 seconds. Added offline coverage
  for full fixture subprocess workflows, stored-only omissions/compatibility,
  independent windows/boundaries, threshold-before-limit ordering, repeat exclusion
  across revisions and profiles, explicit overrides, snapshot immutability after
  changes to papers/criteria/evaluations, replay semantics, migrations from schemas
  1/2, interruptions, abandoned work, and atomic rollback on output/history failures.
- An initial full-suite run exposed the existing migration test's fixed schema-2
  assertion; updated it to verify the latest schema and added schema-2 evaluation
  preservation coverage. The final full suite passes.
- `uv build`: source distribution and wheel built successfully.
- Installed the wheel offline as a uv tool in temporary tool/bin directories using
  Python 3.12 and cached dependencies. Stored-only JSON creation and saved Markdown
  rendering passed outside the repository without Claude credentials or calls.
- Inspected synthetic 80-column Rich and Markdown digests and checked the complete
  JSON round-trip. Automated rendering checks cover 40/80/120-column layouts.
- `uv run --group docs zensical build --strict`: passed with no issues, including
  the final digest guide and completion documentation.
- `git diff --check`: passed.

### Remaining questions and limitations

- Milestone 3 and the first unattended digest workflow are complete; GUI, generated
  introductory prose, scheduling, delivery integrations, and full-paper evaluation
  remain future work. No live arXiv or paid Claude calls were made.
- Concurrent new digests can select overlapping unseen papers; run them sequentially
  per profile. Recovery of abandoned runs and exactly-once delivery are not included.
  Output may succeed before history recording fails; that case exits nonzero and
  is distinguished in delivery diagnostics. Saved rendering never adds membership.
- Existing model-alias reuse limitations remain; score quality still requires
  assessment against live profile examples.

## 2026-11-16 — Implement digest library and presentation history

### Changes and rationale

- Added validated digest settings/models, side-effect-free window/repeat/score
  selection, and library preparation using shared retrieval/evaluation services.
- Added schema 3 for snapshots, workflow status, deliveries, and per-profile stable
  presentation identities. Presentation commits only after output succeeds; replay
  retains original snapshots without creating new presentation membership.
- Added Rich/plain/Markdown/JSON library writers and broken-pipe propagation,
  preserving delivery failure provenance. Added offline library, persistence,
  migration, snapshot, and writer tests plus a library guide.
- Kept the existing CLI commands operational. The digest CLI integration and final
  milestone acceptance remain for the next change set.

### Validation

- Independently validated this library-only snapshot: 177 tests passed in 3.40
  seconds; `uv run --group docs zensical build --strict` passed with no issues.
- No live source/model calls or personal configuration/storage changes.

### Remaining work

- Add the digest CLI and its integration tests and complete the user guide and
  milestone acceptance documentation.

## 2026-11-16 — Finalize milestone 3 scope and digest workflow policies

### Changes and rationale

- Recorded approval of the remaining digest scope and policies: complete workflow,
  matching evaluation reuse, stored-only omission reporting, `--include-seen`,
  preserved stage progress without publishing failed workflows, presentation only
  after successful output, surfaced history-recording failures, and saved-snapshot
  rendering without external calls or new membership.
- Finalized milestone 3's intended outcome, included work, exclusions, acceptance
  criteria, and offline validation in `docs/milestones.md`; updated `AGENTS.md`
  accordingly. Rich/plain/Markdown/JSON writers and optional score/count limits
  are included; prose generation, scheduling, delivery integrations, GUI, and PDF
  evaluation are excluded.
- Clarified that output completion is not user read status and cannot guarantee
  an atomic external-output/SQLite-history transaction. No implementation changed.

### Validation

- Reviewed the final milestone against the approved scope and all preceding
  selection, revision, window, and CLI/GUI decisions.
- Runtime tests were not run for these documentation-only planning changes.
- `uv run --group docs zensical build --strict`: passed with no issues.
- `git diff --check`: passed.

### Remaining questions and limitations

- Milestone 3 is agreed but not implemented. Concrete option/configuration names
  beyond `--include-seen`, schema design, and writer mechanics are implementation
  details to document; raise any discovered conflicts with the agreed behavior.
- Future user-rating calibration and cross-source deduplication remain outside
  this milestone.

## 2026-11-16 — Agree independent digest windows and timestamp semantics

### Changes and rationale

- Recorded approval of digest selection by source update time, using an explicit
  configured digest lookback independent of retrieval lookback. The UTC window
  uses the same half-open boundaries as retrieval, anchored once at digest start.
- Wider explicit windows retain the unseen-paper filter unless repeat inclusion
  is explicitly requested. The two-day retrieval/seven-day selection example is
  illustrative, not a duration default.
- Updated `AGENTS.md` and milestone 3 planning notes. No runtime code changed.

### Validation

- Reviewed the changes against the approved window proposal and the existing
  UTC boundary and separate retrieval/digest requirements.
- No runtime tests were run for these documentation-only planning changes.
- `uv run --group docs zensical build --strict`: passed with no issues.
- `git diff --check`: passed.

### Remaining questions and limitations

- Final workflow scope, exact CLI options, evaluation eligibility, stored-only
  omissions, and stage-failure/output-delivery semantics still need agreement.

## 2026-11-16 — Exclude presented papers across revisions by default

### Changes and rationale

- Recorded agreement that new revisions alone do not warrant immediate repeat
  inclusion in CLI digests. Exclusion uses stable source-qualified paper identity
  within the selected profile, independently of revision and evaluation history.
- Updated `AGENTS.md` and milestone 3 planning notes; no runtime behavior changed.

### Validation

- Reviewed the decision against stable paper identity, preserved revision history,
  and the agreed separation of CLI digest policy from future GUI selection.
- Runtime tests are unnecessary for these documentation-only planning changes.
- `uv run --group docs zensical build --strict`: passed with no issues.
- `git diff --check`: passed.

### Remaining questions and limitations

- Explicit repeat overrides, digest window semantics, evaluation eligibility,
  failure/delivery behavior, and final milestone acceptance criteria remain open.

## 2026-11-16 — Distinguish CLI digest selection from future GUI views

### Changes and rationale

- Recorded the user's preference for CLI digests to show relevant papers not
  previously presented, while the future GUI should show the best papers over
  a chosen time window regardless of earlier digest inclusion.
- Updated `AGENTS.md` and added milestone 3 planning notes. Presentation-history
  filtering must be separate from shared window/score selection, and querying
  a ranked view must not itself mark papers presented or read. This preserves
  the existing distinction between digest membership and user read status.
- Kept the remainder of the proposed digest scope and policies explicitly under
  discussion. No digest or GUI implementation was added.

### Validation

- Reviewed the planning changes against the user's CLI/GUI distinction and
  existing requirements for shared application functions and independent read state.
- `uv run --group docs zensical build --strict`: passed with no issues.
- `git diff --check`: passed. Runtime tests were not run for documentation-only
  planning changes.

### Remaining questions and limitations

- Revision re-inclusion, CLI overrides, window semantics, evaluation eligibility,
  failure/delivery semantics, and final milestone acceptance criteria remain open.

## 2026-11-16 — Organize implementation into focused commits

### Changes and rationale

- Split the accumulated work after the initial skeleton into independently usable
  retrieval, Claude evaluation/ranking, and terminal/output-format commits. Shared
  CLI, configuration, schema, dependency, test, and documentation changes were
  separated using temporary snapshots while preserving the final working files.
- Added ignore rules for the personal `dev/` directory and SQLite database files
  and sidecars, keeping local profiles and persisted paper data out of commits.

### Validation

- The retrieval snapshot passed all 62 tests and its strict documentation build.
- The evaluation snapshot passed all 112 tests and its strict documentation build.
- The complete implementation passed all 130 tests in 3.04 seconds. Its package
  build and strict documentation build also passed during the output follow-up.
  An initial final-suite attempt hit uv's sandboxed cache lock; the approved
  retry passed.
- Final strict documentation build and `git diff --check`: passed.
- No personal profiles, credentials, databases, virtual environments, or generated
  build/site output are included in the commit snapshots.

### Remaining questions and limitations

- This change organizes existing work; evaluation/digest scope and the live-test
  limitations recorded below remain unchanged.

## 2026-11-16 — Add Rich presentation and explicit CLI output formats

### Changes and rationale

- Addressed the user's request for more readable terminal output with a bounded
  presentation follow-up to milestone 2. Added Rich 14 as a runtime dependency
  via uv and updated the lockfile.
- Extracted result writers from command handlers into `slothxiv.output`.
  Interactive stdout defaults to Rich paper panels with prominent scores,
  wrapped justifications, separated metadata/keywords, and reuse indicators.
  Redirected stdout defaults to plain text.
- Added `--format auto|rich|plain|markdown|json` to both commands. Explicit plain
  and Markdown source bypass Rich rendering; JSON emits one structured object
  containing the database path and complete ranking or retrieval run. Diagnostics
  remain on stderr, including when partial ranking failures produce valid JSON
  and exit nonzero. Fatal errors produce no result on stdout.
- Treat paper and agent text as literal Rich text and escape Markdown metadata.
  Documented format selection, downstream data shapes, stderr/exit behavior,
  and the distinction between workflow results and future digest output writers.
  No retrieval, scoring, persistence, or personal profile behavior was changed.

### Validation

- `uv run --group dev pytest`: 130 passed in 2.72 seconds. Added coverage for
  CLI formats, structured scrape output, partial-failure JSON, stdout/stderr
  separation, terminal detection, metadata escaping, and 40/80/120-column layouts.
- Inspected a synthetic 80-column Rich rendering with a long title,
  justification, keywords, and reused evaluation. No live source or model calls.
- `uv build`: source distribution and wheel built successfully.
- `uv run --group docs zensical build --strict`: passed with no issues.
- `git diff --check`: passed. Adding the dependency initially hit the sandboxed
  uv cache lock; the approved retry installed Rich and updated the lockfile.

### Remaining questions and limitations

- This follow-up is complete; digest construction and historical-run export
  remain outside scope. JSON retrieval reports a run, not all fetched paper data.
- Choosing a format still runs the requested workflow; matching ranking results
  are reused unless forced. JSON consumers should check exit status and handle
  empty stdout for fatal errors before a result exists.

## 2026-11-16 — Complete milestone 2 evaluation, ranking, and history

### Changes and rationale

- Added optional validated per-profile evaluation instructions, configurable
  Claude model selection (Sonnet initially), and a configurable 120-second default
  per-paper timeout. Existing retrieval-only configurations remain valid.
- Added provider-independent evaluation requests/results, versioned Markdown
  prompts separating research instructions from untrusted JSON paper metadata,
  integer 0–100 scoring anchors, justifications, and generated keywords.
- Implemented Claude CLI subprocess execution using explicit model and structured
  output/schema flags, stdin content, safe mode, no tools/MCP/session persistence,
  noninteractive permissions, and an isolated working directory. Checked against
  installed Claude Code 2.1.325 help and official CLI/headless documentation.
  Safe mode retains existing authentication; bare mode would require API-key auth.
- Added schema 2 as a separate ordered migration preserving retrieval history.
  Runs snapshot profile/agent configuration, prompt version, candidate count,
  options, timestamps, and status. Attempts preserve requests, reuse keys,
  successes/failures, and reported model identities. Run entries record reused
  and new evaluations without overwriting previous results.
- Added library ranking and the thin `rank` CLI with candidate limits and forced
  re-evaluation. Candidate selection uses latest stored revisions; score ordering,
  reuse, partial failure continuation, interruption handling, and fatal storage
  error handling follow the agreed policies. Both commands show the database path.
- Added the ranking guide, README/site navigation updates, acceptance evidence,
  and current instruction updates. Personal profiles and storage were untouched.

### Validation

- `uv run --group dev pytest`: 112 passed in 2.49 seconds. Tests include fixture
  agent executables through real subprocesses and SQLite, installed entry-point
  ranking outside the checkout, reuse and model changes, forced re-evaluation,
  malformed/mismatched/duplicate output, authentication/nonzero exits, timeouts,
  interruptions, abandoned runs, partial/fatal failures, provenance, and schema 1
  migration. All tests are offline and require no installed Claude or credentials.
- `uv build`: source distribution and wheel built successfully. The initial
  sandboxed build could not acquire uv's cache lock; approved retries succeeded.
- Installed the wheel offline as an isolated uv tool with Python 3.12 and
  temporary tool/bin directories; `slothxiv rank --help` passed outside the repo.
- `uv run --group docs zensical build --strict`: passed with no issues.
- `git diff --check`: passed.

### Remaining questions and limitations

- Milestone 2 is complete; digest generation and the overall project remain
  incomplete. A live Claude trial was not run and must be explicitly requested.
- Model aliases can change underlying versions; reuse compares configured model
  identity and cannot detect a provider alias change without a fresh invocation.
- No slothxiv automatic retries, concurrency, PDF evaluation, history command,
  abandoned-run recovery, or digest output was added. Claude itself may retry
  internally. Scoring quality remains to be assessed with live profile examples.
- Managed Claude policies still apply. Compatible CLI flags are prerequisites;
  older incompatible installations fail with their diagnostics.

## 2026-11-16 — Finalize evaluation policies and configurable Claude model

### Changes and rationale

- Recorded approval of the proposed prerequisites, noninteractive execution with
  no agent tools, configurable per-paper timeout, continuation after individual
  failures, trial candidate ordering, and score calibration anchors.
- Recorded Sonnet as the initial model with configurable model selection so Opus
  or another supported Claude model can be chosen without code changes. Model
  selection belongs in provenance and reuse matching; switching models requires
  evaluations for the newly selected model rather than reusing the old model's
  results. Reported model identity is preserved where available.
- Updated `AGENTS.md` and `docs/milestones.md` to separate agreed policy from CLI
  contract verification and configuration naming during implementation. No runtime
  code was changed; milestone 2 remains unimplemented.

### Validation

- Reviewed documentation against the user's accepted proposals and explicit
  requirement for configurable Sonnet/Opus selection.
- `uv run --group docs zensical build --strict`: passed with no issues.
- `git diff --check`: passed. Runtime tests were not run for this documentation-only
  change.

### Remaining questions and limitations

- Verify concrete Claude CLI flags and structured output before implementing the
  adapter. Exact configuration keys/options and the timeout value are implementation
  details to document. Model aliases do not guarantee fixed underlying versions.
- Digest scope and future user-rating behavior remain undecided.

## 2026-11-16 — Agree milestone 2 evaluation scope and Claude CLI

### Changes and rationale

- Recorded the user's agreement to evaluate and rank stored profile candidates
  as milestone 2, with Claude CLI as the first adapter. Added bounded scope,
  exclusions, acceptance criteria, and validation to `docs/milestones.md`.
- Recorded integer 0–100 scoring, latest stored revisions without an additional
  date window, sequential one-paper invocations, matching-input reuse, explicit
  re-evaluation, preserved history, partial-failure reporting, deterministic
  ranking, and an optional trial limit. Terminal results will show the database
  path to make persistence easier to locate.
- Updated `AGENTS.md` to distinguish agreed evaluation policies from remaining
  decisions. No evaluation implementation or personal data was changed.

### Validation

- `uv run --group docs zensical build --strict`: passed with no issues. The
  initial sandboxed attempt could not acquire the uv cache lock; the approved
  retry with cache access succeeded.
- Reviewed the milestone against the accepted proposal and Claude CLI choice.
  Runtime tests were not run for this documentation-only change.

### Remaining questions and limitations

- Milestone 2 is agreed but not implemented. Claude CLI execution prerequisites,
  model selection, permissions, timeout and response contract, score calibration,
  exact options, trial candidate ordering, and per-paper failure continuation
  still need resolution before dependent implementation.
- Digest policies and subsequent milestone scopes remain undecided.

## 2026-11-16 — Complete milestone 1 retrieval and SQLite history

### Changes and rationale

- Implemented Pydantic TOML profiles, platform user paths, explicit profile and
  lookback settings, and CLI/configuration database overrides. Relative TOML
  database paths resolve against the configuration file.
- Added source-independent paper, window, and run models, a small source protocol,
  and an arXiv adapter with phrase queries, Atom validation, preserved original
  metadata, explicit revision identity, pagination, request pacing, and timeout.
- arXiv documents update-time sorting but only submission-date filtering. The
  adapter scans by descending update time and applies the agreed UTC window
  locally, preserving eligibility of updates to older papers. Result caps and
  detected pagination inconsistencies fail rather than silently truncate a run.
- Added a SQLite store protocol/implementation and ordered transactional schema
  migrations. Paper revisions are deduplicated while per-run observation snapshots,
  stable profile associations, configuration snapshots, and failure history persist.
  Each observation commits atomically; later failures retain earlier observations.
- Added library orchestration and the thin `slothxiv scrape` CLI. Empty retrievals
  complete successfully; failures exit nonzero and preserve run identity. Abrupt
  termination can leave a run running, never falsely completed.
- Added fixture-based unit/integration tests with blocked network connections,
  an installed-entry-point subprocess check, and a retrieval guide. Updated the
  README, documentation site, milestone status, and package description. Added
  Pydantic, platformdirs, and defusedxml runtime dependencies through uv.

### Validation

- `uv run --group dev pytest`: 62 passed in 1.04 seconds. Earlier test iterations
  exposed two test-harness errors (exception run-ID access and a subprocess HTTP
  fixture path); both were corrected before the passing full run.
- `uv build`: source distribution and wheel built successfully.
- Installed the built wheel using `uv tool install --offline --python` with the
  project's Python 3.12, temporary tool/bin directories, and cached dependencies;
  the installed `slothxiv scrape --help` succeeded outside the repository. The
  initial offline attempt without a pinned interpreter lacked cached compatible
  dependency wheels; selecting Python 3.12 resolved that validation limitation.
- `uv run --group docs zensical build --strict`: passed with no issues.
- `git diff --check`: passed.
- uv workflows required access to the cache outside the sandbox and ran with
  approval. No personal configuration, database, or tool installation was created.

### Remaining questions and limitations

- Milestone 1 is complete; the overall ranking/digest project is not complete.
- No live arXiv requests were made. Broad searches can require many requests,
  remote pagination is not a transactional snapshot, and request pacing is local
  to each adapter instance. Retrieval has no automatic retries.
- History inspection is available through library run/paper methods and SQLite;
  a history CLI, live backups, and recovery of abandoned runs are not included.
- Later milestones still need scope and decisions covering LLM execution,
  evaluation policies, score calibration, digest selection, and output writers.

## 2026-11-16 — Finalize retrieval query and window rules

### Changes and rationale

- Recorded the user's approval of any-category AND any-keyword matching, with
  keyword searches over titles and abstracts and either group usable alone.
- Recorded the UTC window `[run_started_at - lookback, run_started_at)`, anchored
  once per run, including its start and excluding its end.
- Updated `AGENTS.md` and `docs/milestones.md` to remove the corresponding open
  decisions. This completes the behavior decisions identified for milestone 1.

### Validation

- `uv run --group docs zensical build --strict`: passed with no issues after
  approval to access uv's cache outside the workspace.
- `git diff --check`: passed.

### Remaining questions and limitations

- Milestone 1 implementation and acceptance validation remain outstanding.
- Digest window semantics and other later milestone policies remain undecided.

## 2026-11-16 — Agree remaining concrete retrieval proposals

### Changes and rationale

- Recorded approval of TOML, platform-appropriate directories and path overrides,
  ordered SQLite migrations, explicit profile selection and configured lookback,
  source update timestamps with UTC boundaries, and observed revision preservation.
- Updated `AGENTS.md` and `docs/milestones.md` to distinguish these agreements
  from behavior not actually specified in the earlier proposals: query composition
  and exact time-boundary inclusion.
- Proposed concrete query rules and a half-open window anchored to run start for
  resolution before dependent implementation. No retrieval code was added.

### Validation

- `uv run --group docs zensical build --strict`: passed with no issues after
  approval to access uv's cache outside the workspace.
- `git diff --check`: passed.

### Remaining questions and limitations

- Query composition/search fields and exact time boundaries await resolution.
- Later milestone scopes and LLM/digest policies remain undecided.

## 2026-11-16 — Agree retrieval milestone and SQLite storage

### Changes and rationale

- Recorded SQLite as the agreed initial backend in `AGENTS.md`; schema migration
  design remains open. SQLite suits the intended local CLI and future lightweight
  GUI without requiring users to operate a database server.
- Added `docs/milestones.md` and site navigation for the agreed first milestone:
  retrieve arXiv papers for a named profile and persist retrieval history.
- Defined scope, exclusions, acceptance criteria, and validation while explicitly
  retaining unapproved configuration, time-window, query, revision, profile
  selection, and migration choices as proposals.

### Validation

- `uv run --group docs zensical build --strict`: passed with no issues after
  approval to access uv's cache outside the workspace.
- Reviewed the documentation diff to distinguish agreed decisions from proposals.

### Remaining questions and limitations

- The application remains a skeleton; no retrieval or storage code was added.
- Milestone behavior choices listed in `docs/milestones.md` remain to be resolved
  before dependent implementation. Later milestone scopes are still proposals.

## 2026-11-16 — Require bounded implementation milestones

### Changes and rationale

- Added the agreed milestone policy to `AGENTS.md`: define outcomes, scope,
  exclusions, acceptance criteria, and validation before implementation.
- Broad requests must be decomposed into finite plans, with material ambiguities
  discussed before dependent implementation. Authorization for an agreed plan
  permits progress through its milestones without repeated permission requests.
- Required completion reports to distinguish milestone completion from overall
  project completion and capture adjacent improvements as follow-up work.
- Reserved `docs/milestones.md` for concrete agreed plans; no implementation
  milestones or application scope were added by this policy change.

### Validation

- Reviewed the policy against existing design-phase, testing, and logging rules.
- `uv run --group docs zensical build --strict`: passed with no issues.

### Remaining questions and limitations

- The concrete implementation milestones still need to be agreed.

## 2026-11-16 — Add pytest and module organization guidance

### Changes and rationale

- Added pytest as a development dependency, with collection under `tests/`,
  importlib import mode, and strict configuration and marker validation.
- Added a smoke test that checks the installed console entry point resolves to
  the package callable, without locking in the skeleton's temporary greeting.
- Established `tests/unit/` for tests mirroring the package and
  `tests/integration/` for offline component workflows. No application integration
  tests are present because the application is still a skeleton.
- Updated `AGENTS.md` to prefer short, cohesive modules and responsibility-based
  subpackages without a rigid line limit. Consolidated testing instructions into
  one section requiring fast, deterministic, offline default tests, fixture scrape
  data, temporary storage, and substitutes at external boundaries.
- Documented local/CI test commands and ignored pytest's generated cache.

### Validation

- `uv run --group dev pytest`: one smoke test passed in 0.01 seconds.
- `uv run --group docs zensical build --strict`: passed with no issues.

### Remaining questions and limitations

- CI workflow configuration is not yet present; the documented default pytest
  command can be used by a future CI workflow.
- Network isolation is a testing requirement, not currently enforced by a plugin.
  Live checks must remain outside default test collection.

## 2026-11-16 — Establish documentation and development memory

### Changes and rationale

- Added a Zensical site, a dedicated `docs` dependency group, and a dependency
  lockfile so documentation builds can be reproduced without adding documentation
  tooling to the package's runtime dependencies.
- Added local preview/build instructions and ignored generated site output.
- Required development-log entries in `AGENTS.md` so future sessions can recover
  the reasoning and validation behind changes.
- Added this initial record of the earlier design discussion. `AGENTS.md` defines
  a publishable Python tool with research profiles, independent retrieval and
  digest windows, score thresholds and count limits, persistent evaluations,
  Pydantic digests, and separate output writers. Source adapters start with arXiv;
  agent adapters are intended for Claude and Codex CLI subprocesses.

### Validation

- `uv run --group docs zensical build --strict` passed with no issues. Generated
  output includes the home page and development log.

### Remaining questions and limitations

- The application remains a skeleton; no retrieval, ranking, or digest workflow
  has been implemented.
- Hosting and deployment are not configured.
- Product decisions such as storage backend, score scale, initial agent adapter,
  and repeat-inclusion policy remain open in `AGENTS.md`.
