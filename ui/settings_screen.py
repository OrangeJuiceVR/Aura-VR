from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import Screen
from kivy.uix.slider import Slider

from .common import Page, WHITE, MUTED, button


class SettingsScreen(Screen):
    def __init__(self, app, **kwargs):
        super().__init__(name="settings", **kwargs)
        self.app = app
        self.page = Page(app, "SETTINGS")
        self.page.add_navigation()
        self.controls = GridLayout(cols=1, spacing=8, size_hint_y=None)
        self.controls.bind(minimum_height=self.controls.setter("height"))
        scroll = ScrollView()
        scroll.add_widget(self.controls)
        self.page.add_widget(scroll)
        self.language = "en-US"
        self.behavior = "replace"
        self.random_playback = False
        self.volume = Slider(min=0, max=1, value=0.8, step=0.01,
                             size_hint_y=None, height=48)
        self.cooldown = Slider(min=0, max=30, value=3, step=0.5,
                               size_hint_y=None, height=48)
        self.language_button = button("", self.toggle_language)
        self.behavior_button = button("", self.toggle_behavior)
        self.random_button = button("", self.toggle_random)
        self.volume_label = Label(color=WHITE, font_size="20sp", size_hint_y=None, height=42)
        self.cooldown_label = Label(color=WHITE, font_size="20sp", size_hint_y=None, height=42)
        self.volume.bind(value=lambda widget, value: self.update_labels())
        self.cooldown.bind(value=lambda widget, value: self.update_labels())
        self.controls.add_widget(self._label("Recognition language"))
        self.controls.add_widget(self.language_button)
        self.controls.add_widget(self.volume_label)
        self.controls.add_widget(self.volume)
        self.controls.add_widget(self.cooldown_label)
        self.controls.add_widget(self.cooldown)
        self.controls.add_widget(self._label("Playback behavior"))
        self.controls.add_widget(self.behavior_button)
        self.controls.add_widget(self._label("Audio selection"))
        self.controls.add_widget(self.random_button)
        self.controls.add_widget(button("SAVE SETTINGS", self.save, danger=True))
        self.add_widget(self.page)
        self.load()

    def load(self):
        settings = self.app.storage.settings
        self.language = settings.language
        self.volume.value = settings.volume
        self.cooldown.value = settings.cooldown_seconds
        self.behavior = settings.playback_behavior
        self.random_playback = settings.random_playback
        self.update_labels()

    @staticmethod
    def _label(text):
        return Label(text=text, color=MUTED, font_size="18sp",
                     size_hint_y=None, height=32)

    def update_labels(self):
        self.language_button.text = "English (United States)" if self.language == "en-US" else "Deutsch (Deutschland)"
        self.behavior_button.text = "Replace current audio" if self.behavior == "replace" else "Ignore while audio plays"
        self.random_button.text = "Random selection: ON" if self.random_playback else "Random selection: OFF"
        self.volume_label.text = f"Playback volume: {self.volume.value:.0%}"
        self.cooldown_label.text = f"Keyword cooldown: {self.cooldown.value:g} seconds"

    def toggle_language(self, *_):
        self.language = "de-DE" if self.language == "en-US" else "en-US"
        self.update_labels()

    def toggle_behavior(self, *_):
        self.behavior = "ignore" if self.behavior == "replace" else "replace"
        self.update_labels()

    def toggle_random(self, *_):
        self.random_playback = not self.random_playback
        self.update_labels()

    def save(self, *_):
        from aura.settings import AppSettings
        try:
            settings = AppSettings(language=self.language, volume=float(self.volume.value),
                                   cooldown_seconds=float(self.cooldown.value),
                                   random_playback=self.random_playback,
                                   playback_behavior=self.behavior)
            self.app.storage.set_settings(settings)
            self.app.audio.volume = settings.volume
            self.app.audio.random_playback = settings.random_playback
            self.app.audio.playback_behavior = settings.playback_behavior
            self.app.notify("Settings saved.")
        except Exception as exc:
            self.app.notify(f"Could not save settings: {exc}")

    def on_pre_enter(self, *_):
        self.load()
