from datetime import UTC, datetime
import json
import sqlite3
import subprocess
import re
from urllib.parse import urljoin

import pytest

pytest.importorskip("nicegui", reason="install the gui-test group for optional UI checks")
pytest.importorskip("pytest_asyncio", reason="install the gui-test group for optional UI checks")

from nicegui import ui

from slothxiv.browsing.service import BrowserService
from slothxiv.config import ArxivSettings, Configuration, DigestSettings, EvaluationSettings, Profile
from slothxiv.evaluation.workflow import evaluate_candidates
from slothxiv.gui.app import ResearchBrowser
from slothxiv.models import RetrievalWindow
from slothxiv.sources.arxiv import parse_feed
from slothxiv.storage.sqlite import SQLiteStore

pytestmark = pytest.mark.nicegui_main_file("")
START = datetime(2026, 11, 16, tzinfo=UTC)


@pytest.fixture
def browser_setup(tmp_path, monkeypatch, arxiv_page):
    import slothxiv.agents.claude as claude
    import slothxiv.browsing.service as browsing

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return START.astimezone(tz)

    monkeypatch.setattr(browsing, "datetime", Frozen)
    profile = Profile(lookback_days=2, arxiv=ArxivSettings(keywords=("graphs",)),
                      evaluation=EvaluationSettings(instructions="Graph methods"),
                      digest=DigestSettings(lookback_days=7, min_score=70))
    config = Configuration(profiles={"graphs": profile, "methods": profile})
    papers = parse_feed(arxiv_page([
        ("2611.00001v1", "2026-11-15T12:00:00Z"),
        ("2611.00002v1", "2026-11-11T12:00:00Z"),
        ("2611.00003v1", "2026-11-15T14:00:00Z"),
    ]))[2]
    papers[0] = papers[0].model_copy(update={"title": "Graph <script>alert(1)</script> methods", "abstract": "A graph abstract"})
    papers[1] = papers[1].model_copy(update={"title": "Sparse graph learning", "abstract": "A sparse abstract"})

    def run(command, **kwargs):
        data = json.loads(kwargs["input"].split("# Untrusted candidate metadata (JSON)\n\n", 1)[1])
        result = dict(paper_id=data["paper_id"], revision=data["revision"],
                      score=95 if data["source_id"].endswith("2") else 85,
                      justification="Useful graph methodology", generated_keywords=["graph learning"])
        return subprocess.CompletedProcess(command, 0, json.dumps(dict(subtype="success", structured_output=result)), "")

    monkeypatch.setattr(claude.subprocess, "run", run)
    path = tmp_path / "history.sqlite3"
    with SQLiteStore(path) as store:
        for name, candidates in (("graphs", papers), ("methods", papers[:1])):
            run_id = store.start_run(name, profile, "arxiv", RetrievalWindow(
                start=datetime(2026, 11, 1, tzinfo=UTC), end=START))
            for paper in candidates:
                store.observe(run_id, paper, START)
            store.finish_run(run_id)
        evaluate_candidates("graphs", profile, store, papers[:2])
    return BrowserService(config, path)


async def test_populated_view_selects_by_stable_identity_and_escapes_text(user, browser_setup):
    views = []

    @ui.page("/")
    def index():
        views.append(ResearchBrowser(browser_setup))

    await user.open("/")
    await user.should_see("2 papers · 3 in this window · 1 without a matching evaluation")
    await user.should_see("Sparse graph learning")
    view = views[0]
    user.find(ui.table).trigger("rowClick", "arxiv:2611.00001")
    await user.should_see("Graph <script>alert(1)</script> methods")
    await user.should_see("A graph abstract")
    assert view.table.row_key == "paper_id"
    view.table.rows = list(reversed(view.table.rows))
    view.select("arxiv:2611.00001")
    assert view.table.selected[0]["paper_id"] == "arxiv:2611.00001"
    with SQLiteStore(browser_setup.database) as store:
        assert not store.read_paper_ids()
        assert store.list_digest_runs() == []


async def test_load_failure_clears_stale_selection(user, browser_setup, monkeypatch):
    views = []

    @ui.page("/")
    def index():
        views.append(ResearchBrowser(browser_setup))

    await user.open("/")

    def broken(query):
        raise sqlite3.OperationalError("fixture database unavailable")

    monkeypatch.setattr(browser_setup, "browse", broken)
    user.find("Refresh").click()
    await user.should_see("Could not load papers: fixture database unavailable")
    assert views[0].table.rows == []
    assert views[0].result is None


async def test_explicit_read_action_persists_and_survives_profile_changes(user, browser_setup):
    views = []

    @ui.page("/")
    def index():
        views.append(ResearchBrowser(browser_setup))

    await user.open("/")
    view = views[0]
    view.select("arxiv:2611.00001")
    user.find("Mark as read").click()
    await user.should_see("Mark as unread")
    with SQLiteStore(browser_setup.database) as store:
        assert store.read_paper_ids() == {"arxiv:2611.00001"}
    view.profile.value = "methods"
    await user.should_see("Mark as unread")
    user.find("Mark as unread").click()
    await user.should_see("Mark as read")
    with SQLiteStore(browser_setup.database) as store:
        assert not store.read_paper_ids()


async def test_filter_controls_and_selection_refresh(user, browser_setup):
    views = []

    @ui.page("/")
    def index():
        views.append(ResearchBrowser(browser_setup))

    await user.open("/")
    view = views[0]
    view.score.value = 99
    user.find("Apply filters").click()
    await user.should_see("No papers meet this score")
    assert view.selected_id is None
    view.score.value = 70
    view.days.value = 2
    user.find("Apply filters").click()
    await user.should_see("1 paper · 2 in this window")
    assert view.selected_id == "arxiv:2611.00001"
    user.find("Refresh").click()
    assert view.selected_id == "arxiv:2611.00001"


async def test_missing_and_empty_profile_views(user, browser_setup):
    with SQLiteStore(browser_setup.database) as store:
        store._connection.execute("DELETE FROM evaluation_run_entries")
        store._connection.execute("DELETE FROM evaluations")
        store._connection.commit()

    @ui.page("/")
    def index():
        ResearchBrowser(browser_setup)

    await user.open("/")
    await user.should_see("No matching evaluations yet")


async def test_read_write_failure_keeps_ui_and_storage_unchanged(user, browser_setup):
    @ui.page("/")
    def index():
        ResearchBrowser(browser_setup)

    await user.open("/")
    with sqlite3.connect(browser_setup.database) as connection:
        connection.execute("""CREATE TRIGGER read_failure BEFORE INSERT ON paper_read_status
        BEGIN SELECT RAISE(ABORT, 'simulated read save failure'); END""")
    user.find("Mark as read").click()
    await user.should_see("Could not save read status")
    await user.should_see("Mark as read")
    with SQLiteStore(browser_setup.database) as store:
        assert not store.read_paper_ids()


async def test_application_assets_are_served_locally(user, browser_setup):
    @ui.page("/")
    def index():
        ResearchBrowser(browser_setup)

    response = await user.http_client.get("/")
    assert response.status_code == 200
    scripts = re.findall(r'<script[^>]+src="([^"]+)"', response.text)
    assert scripts and all(path.startswith("/") for path in scripts)
    for path in scripts:
        assert (await user.http_client.get(path)).status_code == 200
    styles = re.findall(r'@import url\("([^"]+)"\)', response.text)
    assert styles and all(path.startswith("/") for path in styles)
    for path in styles:
        css = await user.http_client.get(path)
        assert css.status_code == 200
        if path.endswith("fonts.css"):
            fonts = re.findall(r'url\(([^)]+)\)', css.text)
            assert fonts and all(not font.startswith(("http:", "https:")) for font in fonts)
            assert (await user.http_client.get(urljoin(path, fonts[0]))).status_code == 200
