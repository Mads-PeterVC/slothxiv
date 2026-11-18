# Integration tests

Place offline tests that exercise multiple components together here. For example,
test a retrieval-to-storage workflow with fixture source responses, a temporary
database, and a fake agent. These tests run with the default suite in CI.

Retrieval tests exercise the arXiv adapter, application workflow, SQLite history,
and CLI with fixture HTTP responses. Installed entry-point checks run from a
temporary directory outside the repository. The default suite blocks socket
connections, and child-process checks replace HTTP and block sockets explicitly.

Tests requiring real services, credentials, or installed agent CLIs must live in a
separate, explicitly invoked location outside the default `tests/` collection.

Browsing tests use temporary storage and fake agent subprocess responses. Optional
NiceGUI UI checks use its in-process user simulation when the `gui-test` dependency
group is installed. Core browsing/read-state and CLI tests run without NiceGUI;
the optional UI module alone is skipped when its dependency is absent. Run all
offline checks with `uv run --group dev --group gui-test pytest`.
