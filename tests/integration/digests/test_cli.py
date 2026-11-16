from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

import pytest

from slothxiv.cli import main
from slothxiv.evaluation.workflow import evaluate_candidates


def write_config(path, database):
    path.write_text(f'''[storage]
database = {json.dumps(str(database))}
[profiles.graphs]
lookback_days = 2
[profiles.graphs.arxiv]
keywords = ["graphs"]
[profiles.graphs.evaluation]
instructions = "Graph learning methods"
model = "sonnet"
timeout_seconds = 120
[profiles.graphs.digest]
lookback_days = 7
min_score = 70
max_entries = 10
''')


def test_full_cli_with_real_fixture_agent_subprocess(tmp_path, store, fake_claude, monkeypatch, frozen_clock, arxiv_page, capsys):
    import slothxiv.sources.arxiv as arxiv

    config = tmp_path / "config.toml"
    write_config(config, store.path)
    monkeypatch.setattr(arxiv, "urlopen", lambda request, timeout: BytesIO(arxiv_page()))
    main(["digest", "--profile", "graphs", "--config", str(config), "--format", "json"])
    output = capsys.readouterr()
    snapshot = json.loads(output.out)["digest"]
    assert snapshot["entries"][0]["response"]["result"]["score"] == 85
    assert snapshot["candidate_count"] == 1
    assert store.get_digest_run(snapshot["digest_id"]).status == "completed"
    assert store.presented_paper_ids("graphs") == {"arxiv:2611.00001"}
    assert fake_claude.read_text().splitlines() == ["arxiv:2611.00001"]
    assert output.err == ""


def test_cli_stored_only_and_saved_need_no_external_calls(tmp_path, store, profile, seed, make_paper, fake_claude,
                                                         frozen_clock, capsys, monkeypatch):
    config = tmp_path / "config.toml"
    write_config(config, store.path)
    paper = make_paper()
    seed(store, [paper, make_paper("2611.00002")])
    evaluate_candidates("graphs", profile, store, [paper])
    args = ["digest", "--profile", "graphs", "--config", str(config), "--stored-only", "--format", "json"]
    main(args)
    first = json.loads(capsys.readouterr().out)
    assert first["digest"]["missing_evaluation_count"] == 1
    assert first["digest"]["stored_only"] is True
    assert len(store.list_runs()) == 1
    monkeypatch.chdir(tmp_path)
    main(["digest", "--saved", first["digest"]["digest_id"], "--database", str(store.path), "--format", "json"])
    replay = json.loads(capsys.readouterr().out)
    assert replay == first
    assert fake_claude.read_text().splitlines() == ["arxiv:2611.00001"]
    assert store.presented_paper_ids("graphs") == {paper.paper_id}


def test_cli_stage_failure_has_no_digest_stdout(tmp_path, store, fake_claude, frozen_clock, monkeypatch, arxiv_page, capsys):
    import slothxiv.sources.arxiv as arxiv

    config = tmp_path / "config.toml"
    write_config(config, store.path)
    monkeypatch.setattr(arxiv, "urlopen", lambda request, timeout: BytesIO(arxiv_page()))
    monkeypatch.setenv("SLOTHXIV_FIXTURE_FAIL", "1")
    with pytest.raises(SystemExit) as caught:
        main(["digest", "--profile", "graphs", "--config", str(config), "--format", "json"])
    assert caught.value.code == 1
    output = capsys.readouterr()
    assert output.out == "" and "evaluation(s) failed" in output.err
    assert store.list_digest_runs()[0].status == "failed"
    assert store.presented_paper_ids("graphs") == set()


@pytest.mark.parametrize("extra", [["--lookback-days", "0"], ["--lookback-days", "-1"]])
def test_invalid_override_does_not_create_database(tmp_path, extra):
    database = tmp_path / "absent.db"
    config = tmp_path / "config.toml"
    write_config(config, database)
    with pytest.raises(SystemExit) as caught:
        main(["digest", "--profile", "graphs", "--config", str(config), *extra])
    assert caught.value.code == 1
    assert not database.exists()


def test_cli_explicit_repeat_and_window_overrides(tmp_path, store, profile, seed, make_paper, fake_claude,
                                                frozen_clock, capsys):
    config = tmp_path / "config.toml"
    write_config(config, store.path)
    paper = make_paper(updated="2026-11-11T12:00:00Z")
    seed(store, [paper])
    evaluate_candidates("graphs", profile, store, [paper])
    args = ["digest", "--profile", "graphs", "--config", str(config), "--stored-only", "--format", "json"]
    main(args)
    first = json.loads(capsys.readouterr().out)["digest"]
    assert len(first["entries"]) == 1
    main([*args, "--lookback-days", "14"])
    assert json.loads(capsys.readouterr().out)["digest"]["entries"] == []
    main([*args, "--include-seen", "--lookback-days", "2"])
    assert json.loads(capsys.readouterr().out)["digest"]["entries"] == []
    main([*args, "--include-seen"])
    assert len(json.loads(capsys.readouterr().out)["digest"]["entries"]) == 1
    assert len(fake_claude.read_text().splitlines()) == 1


@pytest.mark.parametrize("args", [[], ["--saved", "id", "--profile", "graphs"],
                                   ["--saved", "id", "--stored-only"]])
def test_cli_rejects_ambiguous_saved_requests(args):
    with pytest.raises(SystemExit) as caught:
        main(["digest", *args])
    assert caught.value.code == 2


def test_unknown_saved_database_is_not_created(tmp_path):
    database = tmp_path / "missing.db"
    with pytest.raises(SystemExit) as caught:
        main(["digest", "--saved", "absent", "--database", str(database)])
    assert caught.value.code == 1
    assert not database.exists()


def test_installed_digest_outside_repository(tmp_path, store, profile, seed, make_paper, fake_claude):
    paper = make_paper()
    seed(store, [paper])
    evaluate_candidates("graphs", profile, store, [paper])
    config = tmp_path / "config.toml"
    write_config(config, store.path)
    script = '''
from datetime import UTC, datetime
from importlib.metadata import distribution
import socket, sys
import slothxiv.digests.workflow as workflow
class Frozen(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 11, 16, tzinfo=UTC)
def blocked(*args, **kwargs):
    raise AssertionError("unexpected network")
socket.socket.connect = blocked
workflow.datetime = Frozen
sys.argv = ["slothxiv", "digest", "--config", sys.argv[1], "--profile", "graphs", "--stored-only", "--format", "json"]
next(entry for entry in distribution("slothxiv").entry_points if entry.name == "slothxiv").load()()
'''
    result = subprocess.run([sys.executable, "-c", script, str(config)], cwd=tmp_path,
                            capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stderr
    digest = json.loads(result.stdout)["digest"]
    assert len(digest["entries"]) == 1
    executable = Path(sys.executable).parent / "slothxiv"
    help_result = subprocess.run([str(executable), "digest", "--help"], cwd=tmp_path,
                                 capture_output=True, text=True, timeout=20)
    assert help_result.returncode == 0
    assert "--include-seen" in help_result.stdout
    assert "--saved" in help_result.stdout
