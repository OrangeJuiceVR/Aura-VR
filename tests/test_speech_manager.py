from aura.speech_manager import SpeechManager
from aura.android_speech import SpeechProviderUnavailable


class FakeSpeech:
    def __init__(self, error):
        self.error = error

    def start(self, language):
        raise self.error

    def open_voice_input_settings(self):
        pass


def test_missing_android_provider_reports_error_and_offers_settings():
    states = []
    messages = []
    manager = SpeechManager(
        keywords=None,
        on_state=states.append,
        on_trigger=lambda keyword: None,
        on_message=lambda message, **kwargs: messages.append((message, kwargs)))
    manager._language = "en-US"
    manager._speech = FakeSpeech(SpeechProviderUnavailable("Provider missing."))

    manager._begin()

    assert states == ["ERROR"]
    assert "Provider missing." in messages[0][0]
    assert callable(messages[0][1]["action"])


def test_unexpected_recognition_error_does_not_offer_settings():
    states = []
    messages = []
    manager = SpeechManager(
        keywords=None,
        on_state=states.append,
        on_trigger=lambda keyword: None,
        on_message=lambda message, **kwargs: messages.append((message, kwargs)))
    manager._language = "en-US"
    manager._speech = FakeSpeech(RuntimeError("Recognizer failed."))

    manager._begin()

    assert states == ["ERROR"]
    assert messages == [("Recognizer failed.", {})]
