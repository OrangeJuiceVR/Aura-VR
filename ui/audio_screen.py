from pathlib import Path

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.utils import platform

from aura.file_manager import AndroidSAFPicker
from .common import Page, WHITE, MUTED, button


class AudioScreen(Screen):
    def __init__(self, app, **kwargs):
        super().__init__(name="audio", **kwargs)
        self.app = app
        self.page = Page(app, "AUDIO LIBRARY")
        self.page.add_navigation()
        self.page.add_widget(button("IMPORT AUDIO FILE", self.import_audio, danger=True))
        self.listing = GridLayout(cols=1, spacing=8, size_hint_y=None)
        self.listing.bind(minimum_height=self.listing.setter("height"))
        scroll = ScrollView()
        scroll.add_widget(self.listing)
        self.page.add_widget(scroll)
        self.add_widget(self.page)
        self.refresh()

    def refresh(self):
        self.listing.clear_widgets()
        for item in self.app.audio.files.list_files():
            row = BoxLayout(size_hint_y=None, height=66, spacing=8)
            row.add_widget(Label(text=f"{self.app.audio.files.display_name(item)}  ·  {item['format'].upper()}",
                                 color=WHITE, font_size="19sp", halign="left"))
            row.add_widget(button("PREVIEW", lambda instance, ident=item["id"]:
                                  self.play_preview(ident), height=58))
            row.add_widget(button("RENAME", lambda instance, audio=item:
                                  self.rename(audio), height=58))
            row.add_widget(button("DELETE", lambda instance, ident=item["id"]:
                                  self.delete(ident), danger=True, height=58))
            self.listing.add_widget(row)

    def import_audio(self, *_):
        if platform == "android":
            try:
                AndroidSAFPicker(self.app.audio.files, self._import_result).open()
            except Exception as exc:
                self.app.notify(f"Unable to open Android's audio picker: {exc}")
            return
        chooser = FileChooserListView(filters=["*.mp3", "*.wav", "*.ogg", "*.m4a"],
                                      path=str(Path.home()))
        body = BoxLayout(orientation="vertical", spacing=8, padding=12)
        popup = Popup(title="Choose an audio file", content=body,
                      size_hint=(0.86, 0.86))
        body.add_widget(chooser)
        body.add_widget(button("IMPORT SELECTED FILE", lambda *_:
                               self._import_local(chooser, popup), danger=True))
        popup.open()

    def _import_local(self, chooser, popup):
        if not chooser.selection:
            self.app.notify("Select an audio file first.")
            return
        try:
            imported = self.app.audio.files.import_file(chooser.selection[0])
            popup.dismiss()
            self._import_result(imported, None)
        except Exception as exc:
            self.app.notify(str(exc))

    def _import_result(self, imported, error):
        if error:
            self.app.notify(error)
        elif imported:
            self.refresh()
            self.app.notify(f"Imported {imported['name']}.")

    def play_preview(self, identifier):
        try:
            self.app.audio.play(identifier)
        except Exception as exc:
            self.app.notify(f"Could not play audio: {exc}")

    def rename(self, item):
        body = BoxLayout(orientation="vertical", spacing=10, padding=14)
        name = TextInput(text=self.app.audio.files.display_name(item), multiline=False,
                         size_hint_y=None, height=58, font_size="22sp")
        body.add_widget(name)
        popup = Popup(title="Rename audio", content=body, size_hint=(0.65, 0.35))

        def save(*_):
            try:
                self.app.audio.files.rename(item["id"], name.text)
                popup.dismiss()
                self.refresh()
            except Exception as exc:
                self.app.notify(str(exc))

        body.add_widget(button("SAVE NAME", save, danger=True))
        popup.open()

    def delete(self, identifier):
        self.app.audio.stop()
        try:
            self.app.audio.files.delete(identifier)
            self.refresh()
            self.app.root.get_screen("keywords").refresh()
        except Exception as exc:
            self.app.notify(str(exc))

    def on_pre_enter(self, *_):
        self.refresh()
