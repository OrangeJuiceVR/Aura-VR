import json

from aura.settings import AppSettings
from aura.storage import Storage


def test_configuration_persists_keywords_and_settings(tmp_path):
    storage = Storage(tmp_path)
    record = {"id": "keyword-1", "phrase": "Hello", "audio_ids": ["one.mp3"]}
    storage.set_keywords([record])
    storage.set_settings(AppSettings(language="de-DE", volume=0.4,
                                     cooldown_seconds=7.5))
    reopened = Storage(tmp_path)
    assert reopened.keywords == [record]
    assert reopened.settings.language == "de-DE"
    assert reopened.settings.volume == 0.4
    assert reopened.settings.cooldown_seconds == 7.5


def test_corrupt_json_is_backed_up_and_recovered(tmp_path):
    path = tmp_path / "config.json"
    path.write_text("{not valid json", encoding="utf-8")
    storage = Storage(tmp_path)
    assert storage.keywords == []
    assert storage.config_path.exists()
    assert (tmp_path / "config.json.corrupt").read_text(encoding="utf-8") == "{not valid json"
    assert json.loads(storage.config_path.read_text(encoding="utf-8"))["keywords"] == []


def test_semantically_invalid_configuration_recovers(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"keywords": [{"id": "x", "phrase": "x",
                                              "audio_ids": []}],
                                "settings": {"language": "xx"}}), encoding="utf-8")
    storage = Storage(tmp_path)
    assert storage.keywords == []
    assert storage.settings.language == "en-US"
