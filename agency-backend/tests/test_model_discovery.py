from app import model_discovery


def test_hf_discovery_parses_model_card_metadata_and_never_enables_download(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            return None
        def json(self):
            return [{"id":"example/free-model","pipeline_tag":"text-generation","downloads":1234,"likes":10,"tags":["license:apache-2.0"]}]
    monkeypatch.setattr(model_discovery.httpx, "get", lambda *args, **kwargs: FakeResponse())
    models = model_discovery.discover_models(task="text-generation", query="example", limit=4)
    assert models[0]["id"] == "example/free-model"
    assert models[0]["license_hint_permissive"] is True
    assert models[0]["verified_license"] is False
    assert models[0]["download_enabled"] is False
    assert models[0]["install_state"] == "not_installed"


def test_hf_discovery_rejects_unknown_task():
    import pytest
    with pytest.raises(ValueError):
        model_discovery.discover_models(task="random-task")


def test_hf_discovery_caps_result_count(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            return None
        def json(self):
            return []
    captured = {}
    def fake_get(*args, **kwargs):
        captured.update(kwargs["params"])
        return FakeResponse()
    monkeypatch.setattr(model_discovery.httpx, "get", fake_get)
    model_discovery.discover_models(task="text-generation", limit=999)
    assert captured["limit"] == 30
