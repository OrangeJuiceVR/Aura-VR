from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen

from aura import __version__
from .common import Page, WHITE, MUTED


class AboutScreen(Screen):
    def __init__(self, app, **kwargs):
        super().__init__(name="about", **kwargs)
        page = Page(app, "ABOUT AURA")
        page.add_navigation()
        page.add_widget(Label(text=f"Aura VR  ·  Version {__version__}\n\n"
                                   "A user-controlled voice-triggered audio player.\n"
                                   "Designed as a landscape 2D dashboard for Android-based\n"
                                   "Meta Quest environments. Aura is not an immersive VR app.\n\n"
                                   "Microphone recognition uses the Android system provider.\n"
                                   "Audio and settings remain in this app's private storage.",
                              color=WHITE, font_size="23sp", halign="left",
                              valign="top"))
        self.add_widget(page)
