"""Explicitly user-controlled microphone and keyword-trigger coordination."""

from __future__ import annotations

from .android_speech import AndroidSpeech
from .permissions import microphone_granted, request_microphone


class SpeechManager:
    def __init__(self, keywords, on_state, on_trigger, on_message):
        self.keywords = keywords
        self.on_state = on_state
        self.on_trigger = on_trigger
        self.on_message = on_message
        self._requested = False
        self._speech = AndroidSpeech(self._set_state, self._recognized, self._error)

    def start(self, language: str, cooldown: float) -> None:
        if self._requested:
            return
        self._language = language
        self._cooldown = cooldown
        if not microphone_granted():
            self._requested = True
            self.on_state("REQUESTING PERMISSION")
            request_microphone(self._permission_result)
            return
        self._begin()

    def _permission_result(self, granted: bool) -> None:
        if not self._requested:
            return
        self._requested = False
        if not granted:
            self.on_state("STOPPED")
            self.on_message("Microphone permission was not granted.")
            return
        self._begin()

    def _begin(self) -> None:
        try:
            self._speech.start(self._language)
        except Exception as exc:
            self.on_state("ERROR")
            if getattr(exc, "offer_settings", False):
                self.on_message(str(exc), action=self._speech.open_voice_input_settings)
            else:
                self.on_message(str(exc))

    def stop(self) -> None:
        self._requested = False
        self._speech.stop()

    def _set_state(self, state: str) -> None:
        self.on_state(state)

    def _recognized(self, transcript: str) -> None:
        for keyword in self.keywords.match(transcript, self._cooldown):
            self.on_trigger(keyword)

    def _error(self, message: str) -> None:
        self.on_state("ERROR")
        self.on_message(message)
