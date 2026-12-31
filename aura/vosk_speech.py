"""Explicitly controlled offline recognition with the bundled Vosk Android SDK."""

from __future__ import annotations

import json
from pathlib import Path
import threading


class VoskSpeech:
    SESSION_TIMEOUT_MS = 60_000
    SAMPLE_RATE = 16_000.0
    RESTART_DELAY_SECONDS = 0.6

    def __init__(self, on_state, on_result, on_error):
        self.on_state = on_state
        self.on_result = on_result
        self.on_error = on_error
        self._lock = threading.RLock()
        self._active = False
        self._generation = 0
        self._language = None
        self._activity = None
        self._model = None
        self._recognizer = None
        self._service = None
        self._listener = None
        self._restart_event = None

    def start(self, language: str) -> None:
        if language not in {"en-US", "de-DE"}:
            raise ValueError(f"Unsupported offline recognition language: {language}")
        from kivy.utils import platform
        if platform != "android":
            raise RuntimeError("Bundled offline recognition is available on Android only")

        from jnius import autoclass
        self._activity = autoclass("org.kivy.android.PythonActivity").mActivity
        with self._lock:
            if self._active:
                return
            self._generation += 1
            generation = self._generation
            self._language = language
            self._active = True
        self._emit_state("PROCESSING")
        threading.Thread(
            target=self._load_model,
            args=(generation, language),
            name="Aura-Vosk-model-loader",
            daemon=True,
        ).start()

    def _load_model(self, generation: int, language: str) -> None:
        model = None
        try:
            from jnius import autoclass
            from .vosk_models import extract_model_from_apk

            model_path = extract_model_from_apk(
                str(self._activity.getPackageCodePath()),
                Path(str(self._activity.getFilesDir().getAbsolutePath())) / "vosk-models",
                language,
            )
            model = autoclass("org.vosk.Model")(str(model_path))
            with self._lock:
                if not self._active or generation != self._generation:
                    model.close()
                    return
                self._model = model
            self._begin_session(generation)
        except Exception as exc:
            with self._lock:
                model_is_owned = model is not None and self._model is model
            if model is not None and not model_is_owned:
                try:
                    model.close()
                except Exception:
                    pass
            self._fail(generation, f"Could not load the bundled offline speech model: {exc}")

    def _begin_session(self, generation: int) -> None:
        from jnius import PythonJavaClass, autoclass, java_method

        with self._lock:
            if not self._active or generation != self._generation:
                return
            model = self._model
            language = self._language
        if model is None:
            self._fail(generation, "Offline speech model was not loaded.")
            return

        owner = self

        class Listener(PythonJavaClass):
            __javainterfaces__ = ["org/vosk/android/RecognitionListener"]
            __javacontext__ = "app"

            @java_method("(Ljava/lang/String;)V")
            def onPartialResult(self, hypothesis):
                pass

            @java_method("(Ljava/lang/String;)V")
            def onResult(self, hypothesis):
                _schedule(lambda dt: owner._deliver_result(generation, hypothesis))

            @java_method("(Ljava/lang/String;)V")
            def onFinalResult(self, hypothesis):
                _schedule(lambda dt: owner._deliver_result(generation, hypothesis))

            @java_method("(Ljava/lang/Exception;)V")
            def onError(self, exception):
                _schedule(lambda dt: owner._fail(
                    generation, f"Offline speech recognition failed: {exception}"))

            @java_method("()V")
            def onTimeout(self):
                _schedule(lambda dt: owner._schedule_restart(generation))

        recognizer = None
        service = None
        listener = None
        try:
            recognizer = autoclass("org.vosk.Recognizer")(model, self.SAMPLE_RATE)
            service = autoclass("org.vosk.android.SpeechService")(
                recognizer, self.SAMPLE_RATE)
            listener = Listener()
            with self._lock:
                if not self._active or generation != self._generation:
                    service.shutdown()
                    recognizer.close()
                    return
                self._recognizer = recognizer
                self._service = service
                self._listener = listener
                if not service.startListening(listener, self.SESSION_TIMEOUT_MS):
                    raise RuntimeError("Vosk did not start a microphone recognition session")
            self._emit_state("LISTENING")
        except Exception as exc:
            with self._lock:
                session_is_owned = (
                    (service is not None and self._service is service)
                    or (recognizer is not None and self._recognizer is recognizer))
            if not session_is_owned:
                self._release_session(service, recognizer)
            self._fail(generation, f"Could not start offline microphone recognition: {exc}")

    def _deliver_result(self, generation: int, hypothesis: str) -> None:
        with self._lock:
            if not self._active or generation != self._generation:
                return
        try:
            data = json.loads(str(hypothesis))
            text = data.get("text", "")
            if isinstance(text, str) and text.strip():
                self.on_result(text)
        except (json.JSONDecodeError, TypeError, AttributeError) as exc:
            self.on_error(f"Offline recognizer returned an invalid result: {exc}")

    def _schedule_restart(self, generation: int) -> None:
        with self._lock:
            if not self._active or generation != self._generation:
                return
            service, recognizer = self._detach_session()
        self._emit_state("PROCESSING")
        threading.Thread(
            target=self._restart_after_timeout,
            args=(generation, service, recognizer),
            name="Aura-Vosk-session-restart",
            daemon=True,
        ).start()

    def _restart_after_timeout(self, generation, service, recognizer) -> None:
        self._release_session(service, recognizer)
        with self._lock:
            if not self._active or generation != self._generation:
                return
            self._restart_event = threading.Timer(
                self.RESTART_DELAY_SECONDS, self._begin_session, args=(generation,))
            self._restart_event.daemon = True
            self._restart_event.start()

    def _fail(self, generation: int, message: str) -> None:
        with self._lock:
            if not self._active or generation != self._generation:
                return
            self._active = False
            self._generation += 1
            self._cancel_restart()
            service, recognizer = self._detach_session()
            model, self._model = self._model, None
        self._release_session(service, recognizer)
        self._close_model(model)
        self._emit_state("ERROR")
        self._emit_error(message)

    def stop(self) -> None:
        with self._lock:
            self._active = False
            self._generation += 1
            self._cancel_restart()
            service, recognizer = self._detach_session()
            model, self._model = self._model, None
        self._release_session(service, recognizer)
        self._close_model(model)
        self._emit_state("STOPPED")

    def _emit_state(self, state: str) -> None:
        _schedule(lambda dt: self.on_state(state))

    def _emit_error(self, message: str) -> None:
        _schedule(lambda dt: self.on_error(message))

    def _detach_session(self):
        service, self._service = self._service, None
        recognizer, self._recognizer = self._recognizer, None
        self._listener = None
        return service, recognizer

    def _cancel_restart(self) -> None:
        if self._restart_event is not None:
            self._restart_event.cancel()
            self._restart_event = None

    def _release_session(self, service, recognizer) -> None:
        if service is not None:
            try:
                service.cancel()
            except Exception as exc:
                self._emit_error(f"Could not stop the offline microphone session: {exc}")
            try:
                service.shutdown()
            except Exception as exc:
                self._emit_error(f"Could not release the offline microphone: {exc}")
        if recognizer is not None:
            try:
                recognizer.close()
            except Exception as exc:
                self._emit_error(f"Could not release the offline recognizer: {exc}")

    def _close_model(self, model) -> None:
        if model is not None:
            try:
                model.close()
            except Exception as exc:
                self._emit_error(f"Could not release the offline speech model: {exc}")


def _schedule(callback) -> None:
    from kivy.clock import Clock
    Clock.schedule_once(callback)
