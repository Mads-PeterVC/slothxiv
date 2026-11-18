# Local research browser

The optional NiceGUI interface browses stored research and lets you explicitly
mark papers read or unread. It does not retrieve papers, invoke Claude, or create
digests. Earlier digest inclusion does not exclude papers from the browser.

Implementation is under validation for milestone 4. See the
[milestone specification](milestones.md) and development log for verification status.

## Install and launch

From a checkout:

```sh
uv run --extra gui slothxiv gui --config dev/test-profile.toml
```

As an installed tool:

```sh
uv tool install 'slothxiv[gui]'
slothxiv gui --config /absolute/path/to/config.toml
```

For a tool installation from a checkout, use `uv tool install '.[gui]'`.
The base package keeps its existing small runtime dependency set. NiceGUI is
imported only when launching the GUI; other CLI commands and `gui --help` work
without it. The implementation is tested against NiceGUI 4.0.0, with the GUI
dependency constrained to major version 4.

Use the same [profile configuration and database paths](retrieval.md) as the CLI.
The configured database must already exist; retrieve candidates using `scrape`
and evaluate them using `rank` or `digest`. No new configuration section is needed.
An empty existing database is a valid browser input with a clear empty state.

```sh
slothxiv gui --config /path/to/config.toml --profile graphs --port 8081 --no-open
slothxiv gui --config /path/to/config.toml --database /path/to/history.sqlite3
```

The server binds only to `127.0.0.1`. The default port is 8080; `--port` accepts
1–65535. It opens a browser tab unless `--no-open` is supplied. Stop it with Ctrl-C
in the launching terminal. Development reload is disabled, and launch works outside
the repository directory. Remote hosting and multi-user accounts are outside scope.

## Browse and inspect

The first configured profile is initially selected unless `--profile` is supplied.
Change profiles with the dropdown. Initial lookback uses the profile's digest
lookback when configured, otherwise its explicit retrieval lookback. Initial minimum
score uses the digest threshold when configured, otherwise no score filter.
The digest entry-count limit does not constrain GUI results.

Set **Last X days** and **Minimum score**, then choose **Apply filters**. Clearing
minimum score removes that filter. **Refresh** reruns the current query against
storage, which is useful after running CLI retrieval or ranking elsewhere.
Profile changes reset controls to that profile's settings. Configuration is read
at launch; restart the GUI to pick up configuration-file edits.

The window uses source update time with aware UTC boundaries
`[query_started_at - lookback_days, query_started_at)`. The latest stored revision
is selected before window filtering, just as in the digest workflow. Papers need
successful evaluations matching current paper content, instructions, prompt/version,
and agent configuration. Profiles without evaluation settings can be selected but
report candidates without compatible evaluations.

Results rank by score descending, source update time descending, then stable
source-qualified identity. The table supports pagination and optional column
sorting for exploration. Select a row to inspect its title, authors, source identity,
revision, abstract, evaluation justification, keywords, and source/PDF links.
Opening a link delegates to the browser; this milestone does not download or embed
full papers. Source and generated keywords are labelled separately.

The summary reports papers shown, candidates in the window, and candidates lacking
compatible evaluations. Missing scores cannot be filtered, so that omission count
is calculated before the score threshold. Empty windows, missing evaluations, and
scores below the threshold have distinct messages. Storage/filter errors clear
stale results and show an inline diagnostic.

## Read status and side effects

Only **Mark as read** or **Mark as unread** changes read status. Merely selecting,
filtering, refreshing, following links, or inspecting an abstract does not mark
anything read or presented. Read status is shared across profiles and revisions
under stable source-qualified paper identity. An unmarked paper is unread.

Explicit writes are transactional and persist across restarts. Failed writes leave
the previous status intact and display a diagnostic. Browsing neither excludes
presented papers nor changes digest membership, presentation records, or delivery
history. Marking a paper unread does not undo earlier digest presentation.

Schema 4 adds `paper_read_status` while preserving prior history. Opening existing
storage applies ordered migrations. The application uses short-lived SQLite
connections on each operation rather than sharing handles between UI sessions.
Research metadata is shown as literal text; source HTML is not inserted into the UI.
Styles, fonts, and NiceGUI assets are packaged locally; no external stylesheet or
font service is configured. Tailwind runtime styling is disabled in this interface.

## Library and testing boundaries

`slothxiv.browsing.service.browse_papers` accepts a validated `BrowseQuery`,
configuration, and a store and returns a `BrowserResult`. `BrowserService` handles
configured paths, defaults, short-lived connections, and explicit read actions.
The same evaluation-matching lookup is used by stored-only digests. No NiceGUI
types are required by browsing models, services, persistence, or selection.

Core tests run with:

```sh
uv run --group dev pytest
```

Include optional NiceGUI interaction checks with:

```sh
uv run --group dev --group gui-test pytest
```

Without NiceGUI, only its optional UI module is skipped; core browsing/storage and
CLI checks still run. GUI checks use NiceGUI's in-process user simulation, fixture
metadata, temporary storage, and fake agent subprocess responses. No live requests,
installed Claude, credentials, or paid calls are required. Real-browser inspection
is a separate milestone acceptance check.
