import pytest

from aura.settings import AppSettings


def test_supported_languages_and_settings_round_trip():
    settings = AppSettings.from_dict({"language": "de-DE", "volume": 0.25,
                                      "cooldown_seconds": 10,
                                      "random_playback": True,
                                      "playback_behavior": "ignore"})
    assert settings.to_dict()["language"] == "de-DE"
    assert settings.to_dict()["random_playback"] is True


@pytest.mark.parametrize("data", [
    {"language": "fr-FR"},
    {"volume": 1.1},
    {"volume": True},
    {"cooldown_seconds": -1},
    {"random_playback": "yes"},
    {"playback_behavior": "queue"},
    {"unknown": True},
])
def test_invalid_settings_are_rejected(data):
    with pytest.raises(ValueError):
        AppSettings.from_dict(data)
