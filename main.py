"""Aura VR entry point."""

from kivy.app import App
from kivy.config import Config
from kivy.core.window import Window
from kivy.uix.screenmanager import FadeTransition, ScreenManager

from aura import __version__
from aura.audio_manager import AudioManager
from aura.keyword_manager import KeywordManager
from aura.speech_manager import SpeechManager
from aura.storage import Storage
from ui.about_screen import AboutScreen
from ui.audio_screen import AudioScreen
from ui.dashboard import Dashboard
from ui.keyword_screen import KeywordScreen
from ui.settings_screen import SettingsScreen
from ui.common import BG

Config.set("graphics", "orientation", "landscape")
Window.clearcolor = BG


class AuraApp(App):
    title = "Aura VR"

    def build(self):
        self.storage = Storage(self.user_data_dir)
        settings = self.storage.settings
        self.keyword_manager = KeywordManager(self.storage)
        self.audio = AudioManager(self.storage, volume=settings.volume,
                                  random_playback=settings.random_playback,
                                  playback_behavior=settings.playback_behavior,
                                  on_error=self.notify)
        self.speech = SpeechManager(self.keyword_manager, self._speech_state,
                                    self._trigger, self.notify)
        manager = ScreenManager(transition=FadeTransition(duration=0.15))
        manager.add_widget(Dashboard(self))
        manager.add_widget(KeywordScreen(self))
        manager.add_widget(AudioScreen(self))
        manager.add_widget(SettingsScreen(self))
        manager.add_widget(AboutScreen(self))
        self.root = manager
        return manager

    def _speech_state(self, state):
        if self.root is not None and self.root.has_screen("dashboard"):
            self.root.get_screen("dashboard").set_status(state)

    def _trigger(self, keyword):
        try:
            self.audio.play_for_keyword(keyword)
        except Exception as exc:
            self.notify(f"{keyword['phrase']}: {exc}")

    def notify(self, message, action=None):
        from kivy.clock import Clock
        from kivy.uix.boxlayout import BoxLayout
        from kivy.uix.label import Label
        from kivy.uix.popup import Popup
        from ui.common import button

        def show(_dt):
            body = BoxLayout(orientation="vertical", padding=16, spacing=12)
            label = Label(text=str(message), halign="center", valign="middle")
            label.bind(size=lambda widget, size: setattr(widget, "text_size", size))
            body.add_widget(label)
            popup = Popup(title="Aura VR", content=body, size_hint=(0.75, 0.65))
            if action is not None:
                body.add_widget(button(
                    "OPEN VOICE INPUT SETTINGS",
                    lambda *_: self._run_popup_action(action, popup),
                    height=54))
            body.add_widget(button("OK", lambda *_: popup.dismiss(), height=54))
            popup.open()
        Clock.schedule_once(show)

    def _run_popup_action(self, action, popup):
        popup.dismiss()
        try:
            action()
        except Exception as exc:
            self.notify(f"Could not open Android voice input settings: {exc}")

    def on_pause(self):
        # Background microphone use is intentionally disabled; returning never restarts it.
        self.speech.stop()
        return True

    def on_stop(self):
        self.speech.stop()
        self.audio.stop()


if __name__ == "__main__":
    AuraApp().run()
