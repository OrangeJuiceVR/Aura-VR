from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen

from .common import Page, WHITE, MUTED, RED, button, panel_background


class Dashboard(Screen):
    def __init__(self, app, **kwargs):
        super().__init__(name="dashboard", **kwargs)
        self.app = app
        page = Page(app, "AURA VR")
        page.add_navigation()
        card = BoxLayout(orientation="vertical", spacing=12, padding=22)
        panel_background(card)
        self.status = Label(text="MICROPHONE STATUS: STOPPED", font_size="26sp",
                            bold=True, color=WHITE, halign="left")
        self.status.bind(size=lambda obj, value: setattr(obj, "text_size", value))
        self.details = Label(text="", font_size="20sp", color=MUTED, halign="left")
        self.details.bind(size=lambda obj, value: setattr(obj, "text_size", value))
        card.add_widget(self.status)
        card.add_widget(self.details)
        page.add_widget(card)
        actions = BoxLayout(spacing=16, size_hint_y=None, height=82)
        actions.add_widget(button("START LISTENING", self.start, danger=True, height=82))
        actions.add_widget(button("STOP LISTENING", self.stop, height=82))
        actions.add_widget(button("STOP AUDIO", self.stop_audio, height=82))
        page.add_widget(actions)
        self.add_widget(page)
        self.refresh()

    def refresh(self):
        count = len(self.app.keyword_manager.keywords)
        self.details.text = f"Configured keywords: {count}\nOnly spoken triggers play your imported audio."

    def start(self, *_):
        settings = self.app.storage.settings
        self.app.speech.start(settings.language, settings.cooldown_seconds)

    def stop(self, *_):
        self.app.speech.stop()

    def stop_audio(self, *_):
        self.app.audio.stop()

    def set_status(self, state):
        self.status.text = f"MICROPHONE STATUS: {state}"
        self.status.color = RED if state == "ERROR" else WHITE

    def on_pre_enter(self, *_):
        self.refresh()
