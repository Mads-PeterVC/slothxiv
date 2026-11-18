import builtins
from pathlib import Path
import subprocess
import sys
from types import ModuleType

import pytest

from slothxiv.cli import main
from slothxiv.storage.sqlite import SQLiteStore


def config_file(tmp_path):
    config = tmp_path / "config.toml"
    config.write_text('''[storage]
database="history.db"
[profiles.graphs]
lookback_days=7
[profiles.graphs.arxiv]
keywords=["graphs"]
[profiles.methods]
lookback_days=2
[profiles.methods.arxiv]
keywords=["methods"]
''')
    return config


def test_gui_launch_arguments_and_paths(tmp_path, monkeypatch):
    config = config_file(tmp_path)
    with SQLiteStore(tmp_path / "override.db"):
        pass
    calls = []
    launcher = ModuleType("slothxiv.gui.launch")
    launcher.launch = lambda service, **kwargs: calls.append((service, kwargs))
    monkeypatch.setitem(sys.modules, "slothxiv.gui.launch", launcher)
    monkeypatch.chdir(tmp_path)
    main(["gui", "--config", str(config), "--database", "override.db", "--profile", "methods",
          "--port", "8765", "--no-open"])
    assert calls[0][0].database == tmp_path / "override.db"
    assert calls[0][1] == {"profile_name": "methods", "port": 8765, "show": False}


@pytest.mark.parametrize("extra", [["--port", "0"], ["--port", "65536"], ["--profile", "absent"]])
def test_invalid_gui_arguments_do_not_create_storage(tmp_path, extra):
    config = config_file(tmp_path)
    with pytest.raises(SystemExit) as caught:
        main(["gui", "--config", str(config), *extra])
    assert caught.value.code == 1
    assert not (tmp_path / "history.db").exists()


def test_missing_gui_dependency_has_actionable_error(tmp_path, monkeypatch, capsys):
    config = config_file(tmp_path)
    with SQLiteStore(tmp_path / "history.db"):
        pass
    original = builtins.__import__

    def import_module(name, *args, **kwargs):
        if name == "slothxiv.gui.launch":
            raise ModuleNotFoundError("No module named 'nicegui'", name="nicegui")
        return original(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", import_module)
    with pytest.raises(SystemExit) as caught:
        main(["gui", "--config", str(config)])
    assert caught.value.code == 1
    assert "uv run --extra gui" in capsys.readouterr().err


def test_gui_help_outside_repository_requires_no_gui_import(tmp_path):
    script = '''
import sys
from slothxiv.cli import main
try:
    main(["gui", "--help"])
except SystemExit as error:
    assert error.code == 0
assert "nicegui" not in sys.modules
'''
    result = subprocess.run([sys.executable, "-c", script], cwd=tmp_path, capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stderr
    assert "--no-open" in result.stdout and "--port" in result.stdout
    executable = Path(sys.executable).parent / "slothxiv"
    assert executable.exists()
