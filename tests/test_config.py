import os

from noca_runner import config


def test_set_env_var_creates_and_updates(tmp_path, monkeypatch):
    noca_dir = tmp_path / ".noca"
    runner_dir = tmp_path / ".noca-runner"
    monkeypatch.setattr(config, "NOCA_DIR", noca_dir)
    monkeypatch.setattr(config, "RUNNER_DIR", runner_dir)
    monkeypatch.setattr(config, "CONFIG_PATH", runner_dir / "config.yaml")
    monkeypatch.setattr(config, "ROUTER_ENV", noca_dir / "router.env")

    config.set_env_var("FOO_API_KEY", "secret1")
    assert (noca_dir / "router.env").read_text() == "FOO_API_KEY=secret1\n"

    config.set_env_var("FOO_API_KEY", "secret2")
    assert (noca_dir / "router.env").read_text() == "FOO_API_KEY=secret2\n"

    config.set_env_var("BAR_API_KEY", "bar")
    text = (noca_dir / "router.env").read_text()
    assert "FOO_API_KEY=secret2" in text
    assert "BAR_API_KEY=bar" in text


def test_save_api_key_mode(tmp_path, monkeypatch):
    noca_dir = tmp_path / ".noca"
    runner_dir = tmp_path / ".noca-runner"
    monkeypatch.setattr(config, "NOCA_DIR", noca_dir)
    monkeypatch.setattr(config, "RUNNER_DIR", runner_dir)
    monkeypatch.setattr(config, "CONFIG_PATH", runner_dir / "config.yaml")

    p = config.save_api_key("deepseek", "key123")
    assert p.read_text().strip() == "key123"
    if os.name != "nt":
        assert (p.stat().st_mode & 0o777) == 0o600