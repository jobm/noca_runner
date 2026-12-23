from noca_runner import models


def test_local_by_id_known():
    m = models.local_by_id("deepseek-proxy")
    assert m is not None
    assert m["port"] == 9386
    assert m["vision"] is True


def test_local_by_id_unknown():
    assert models.local_by_id("nope") is None


def test_guess_hosted_known():
    ptype, url = models.guess_hosted("DeepSeek")
    assert ptype == "openai"
    assert url == "https://api.deepseek.com"


def test_guess_hosted_unknown_defaults():
    ptype, url = models.guess_hosted("custom")
    assert ptype == "openai"
    assert url == ""


def test_vision_capable_ids():
    assert "lfm3-vl-2b" in models.VISION_CAPABLE_LOCAL_IDS
    assert "deepseek-proxy" in models.VISION_CAPABLE_LOCAL_IDS
    assert "qwen3.5-9b" not in models.VISION_CAPABLE_LOCAL_IDS