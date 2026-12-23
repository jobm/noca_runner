import os

from noca_runner import runner


def test_load_router_env(tmp_path, monkeypatch):
    noca_dir = tmp_path / ".noca"
    noca_dir.mkdir()
    (noca_dir / "router.env").write_text("FOO=bar\n# comment\nBADLINE\nBAZ=qux\n")
    monkeypatch.setattr("noca_runner.runner.Path.home", lambda: tmp_path)
    os.environ.pop("FOO", None)
    os.environ.pop("BAZ", None)
    runner._load_router_env()
    assert os.environ.get("FOO") == "bar"
    assert os.environ.get("BAZ") == "qux"


def test_router_running_true(monkeypatch):
    class R:
        returncode = 0
        stdout = "Status: running"
    monkeypatch.setattr("noca_runner.runner.noca", lambda *a, **k: R())
    assert runner.router_running() is True


def test_router_running_false(monkeypatch):
    class R:
        returncode = 1
        stdout = ""
    monkeypatch.setattr("noca_runner.runner.noca", lambda *a, **k: R())
    assert runner.router_running() is False