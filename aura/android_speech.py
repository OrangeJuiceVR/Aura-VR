"""Android SpeechRecognizer bridge using the public Android recognition API."""

from __future__ import annotations


class SpeechProviderUnavailable(RuntimeError):
    """Raised when Android cannot find any configured recognition service."""

    offer_settings = True


class AndroidSpeech:
    """Runs bounded, one-shot Android recognition sessions while explicitly enabled."""

    def __init__(self, on_state, on_result, on_error, restart_delay=0.8):
        self.on_state = on_state
        self.on_result = on_result
        self.on_error = on_error
        self.restart_delay = restart_delay
        self._active = False
        self._generation = 0
        self._recognizer = None
        self._listener = None
        self._activity = None
        self._language = "en-US"
        self._restart_event = None

    @property
    def available(self) -> bool:
        try:
            from jnius import autoclass
            return bool(autoclass("android.speech.SpeechRecognizer")
                        .isRecognitionAvailable(self._activity))
        except Exception:
            return False

    def start(self, language: str) -> None:
        if self._active:
            return
        from jnius import autoclass, PythonJavaClass, java_method
        from android.runnable import run_on_ui_thread
        from kivy.utils import platform
        if platform != "android":
            raise RuntimeError("Android speech recognition is available only on Android")
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        self._activity = PythonActivity.mActivity
        SpeechRecognizer = autoclass("android.speech.SpeechRecognizer")
        if not SpeechRecognizer.isRecognitionAvailable(self._activity):
            providers = self._recognition_providers()
            if providers:
                details = "Detected provider(s): " + ", ".join(providers) + "."
            else:
                details = (
                    "Android reports no installed SpeechRecognizer service. "
                    "Quest system voice commands are not automatically an Android "
                    "speech-recognition provider."
                )
            raise SpeechProviderUnavailable(
                "Aura cannot start voice triggers because this headset has no "
                "available Android speech-recognition provider. "
                f"{details} Check Voice input settings for a compatible provider. "
                "If Quest OS does not offer one, this feature cannot work on this "
                "headset until a provider is installed or enabled."
            )
        self._language = language
        self._generation += 1
        self._active = True
        owner = self

        class Listener(PythonJavaClass):
            __javainterfaces__ = ["android/speech/RecognitionListener"]
            __javacontext__ = "app"

            @java_method("(Landroid/os/Bundle;)V")
            def onReadyForSpeech(self, params):
                _schedule(lambda dt: owner._state_if_active("LISTENING"))

            @java_method("()V")
            def onBeginningOfSpeech(self):
                pass

            @java_method("(F)V")
            def onRmsChanged(self, rms_db):
                pass

            @java_method("([B)V")
            def onBufferReceived(self, buffer):
                pass

            @java_method("()V")
            def onEndOfSpeech(self):
                _schedule(lambda dt: owner._state_if_active("PROCESSING"))

            @java_method("(I)V")
            def onError(self, error):
                _schedule(lambda dt: owner._failed(error))

            @java_method("(Landroid/os/Bundle;)V")
            def onResults(self, results):
                matches = results.getStringArrayList(
                    autoclass("android.speech.SpeechRecognizer").RESULTS_RECOGNITION)
                transcript = str(matches.get(0)) if matches is not None and matches.size() else ""
                _schedule(lambda dt: owner._recognized(transcript))

            @java_method("(Landroid/os/Bundle;)V")
            def onPartialResults(self, results):
                pass

            @java_method("(ILandroid/os/Bundle;)V")
            def onEvent(self, event_type, params):
                pass

        self._listener = Listener()

        @run_on_ui_thread
        def create_and_listen():
            if not self._active:
                return
            try:
                self._recognizer = SpeechRecognizer.createSpeechRecognizer(self._activity)
                self._recognizer.setRecognitionListener(self._listener)
                self._launch()
            except Exception as exc:
                self.stop()
                self.on_error(f"Unable to start Android speech recognition: {exc}")

        create_and_listen()
        self.on_state("PROCESSING")

    def _recognition_providers(self) -> list[str]:
        from jnius import autoclass

        try:
            intent = autoclass("android.content.Intent")(
                "android.speech.RecognitionService")
            package_manager = self._activity.getPackageManager()
            services = package_manager.queryIntentServices(intent, 0)
            if services is None:
                return []
            providers = []
            for index in range(services.size()):
                service = services.get(index).serviceInfo
                package_name = str(service.packageName)
                if package_name not in providers:
                    providers.append(package_name)
            return providers
        except Exception as exc:
            return [f"Provider lookup failed: {exc}"]

    def open_voice_input_settings(self) -> None:
        from jnius import autoclass
        from android.runnable import run_on_ui_thread

        @run_on_ui_thread
        def launch():
            try:
                Intent = autoclass("android.content.Intent")
                Settings = autoclass("android.provider.Settings")
                self._activity.startActivity(Intent(Settings.ACTION_VOICE_INPUT_SETTINGS))
            except Exception as exc:
                self.on_error(f"Could not open voice input settings: {exc}")

        launch()

    def _launch(self):
        from jnius import autoclass
        Intent = autoclass("android.content.Intent")
        RecognizerIntent = autoclass("android.speech.RecognizerIntent")
        intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,
                        RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, self._language)
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, self._language)
        intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, True)
        intent.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 3)
        self._recognizer.startListening(intent)

    def _state_if_active(self, state):
        if self._active:
            self.on_state(state)

    def _recognized(self, transcript):
        if not self._active:
            return
        if transcript:
            self.on_result(transcript)
        self._schedule_restart()

    def _failed(self, error_code):
        if not self._active:
            return
        if error_code == 9:  # ERROR_INSUFFICIENT_PERMISSIONS
            self.stop()
            self.on_error("Microphone permission was revoked.")
            return
        if error_code == 5:  # ERROR_CLIENT; recognizer/session is no longer usable
            self.stop()
            self.on_error("The Android recognition session ended. Start listening again.")
            return
        self.on_error(f"Speech recognition error {error_code}; retrying while listening is enabled.")
        self._schedule_restart()

    def _schedule_restart(self):
        if not self._active:
            return
        self.on_state("PROCESSING")
        if self._restart_event is not None:
            self._restart_event.cancel()
        generation = self._generation
        from kivy.clock import Clock
        self._restart_event = Clock.schedule_once(
            lambda dt: self._restart(generation), self.restart_delay)

    def _restart(self, generation):
        if not self._active or generation != self._generation:
            return
        try:
            self._launch()
        except Exception as exc:
            self.stop()
            self.on_error(f"Unable to restart speech recognition: {exc}")

    def stop(self) -> None:
        from kivy.utils import platform
        self._active = False
        self._generation += 1
        if self._restart_event is not None:
            self._restart_event.cancel()
            self._restart_event = None
        recognizer = self._recognizer
        self._recognizer = None
        if recognizer is not None:
            try:
                if platform == "android":
                    from android.runnable import run_on_ui_thread

                    @run_on_ui_thread
                    def cancel():
                        recognizer.cancel()
                        recognizer.destroy()
                    cancel()
                else:
                    recognizer.destroy()
            except Exception:
                self.on_error("Android speech recognition could not be stopped cleanly.")
        self._listener = None
        self.on_state("STOPPED")


def _schedule(callback):
    from kivy.clock import Clock
    Clock.schedule_once(callback)
