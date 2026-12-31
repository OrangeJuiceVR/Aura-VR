from kivy.graphics import Color, RoundedRectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label

BG = (0.025, 0.027, 0.035, 1)
PANEL = (0.09, 0.095, 0.11, 1)
RED = (0.9, 0.08, 0.17, 1)
WHITE = (0.96, 0.96, 0.98, 1)
MUTED = (0.66, 0.68, 0.72, 1)


def button(text, callback, *, danger=False, height=64):
    widget = Button(text=text, size_hint_y=None, height=height,
                    font_size="20sp", bold=True,
                    background_normal="", background_down="",
                    background_color=RED if danger else PANEL,
                    color=WHITE)
    widget.bind(on_release=callback)
    return widget


def title(text):
    return Label(text=text, size_hint_y=None, height=58, font_size="30sp",
                 bold=True, color=WHITE, halign="left", valign="middle")


def panel_background(widget, color=PANEL):
    with widget.canvas.before:
        Color(*color)
        widget._panel = RoundedRectangle(pos=widget.pos, size=widget.size, radius=[18])
    widget.bind(pos=lambda instance, value: setattr(instance._panel, "pos", value),
                size=lambda instance, value: setattr(instance._panel, "size", value))


class Page(BoxLayout):
    def __init__(self, app, heading, **kwargs):
        super().__init__(orientation="vertical", spacing=16, padding=24, **kwargs)
        self.app = app
        self.add_widget(title(heading))

    def add_navigation(self):
        row = BoxLayout(size_hint_y=None, height=58, spacing=12)
        for label, screen in (("DASHBOARD", "dashboard"), ("KEYWORDS", "keywords"),
                              ("AUDIO", "audio"), ("SETTINGS", "settings"),
                              ("ABOUT", "about")):
            row.add_widget(button(label, lambda instance, name=screen:
                                  setattr(self.app.root, "current", name), height=56))
        self.add_widget(row)
