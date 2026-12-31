from kivy.uix.boxlayout import BoxLayout
from kivy.uix.checkbox import CheckBox
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.gridlayout import GridLayout

from .common import Page, WHITE, MUTED, button


class KeywordScreen(Screen):
    def __init__(self, app, **kwargs):
        super().__init__(name="keywords", **kwargs)
        self.app = app
        self.page = Page(app, "KEYWORD MANAGER")
        self.page.add_navigation()
        self.page.add_widget(button("ADD KEYWORD", self.add_keyword, danger=True))
        self.listing = GridLayout(cols=1, spacing=8, size_hint_y=None)
        self.listing.bind(minimum_height=self.listing.setter("height"))
        scroll = ScrollView()
        scroll.add_widget(self.listing)
        self.page.add_widget(scroll)
        self.add_widget(self.page)
        self.refresh()

    def refresh(self):
        self.listing.clear_widgets()
        library = {item["id"]: self.app.audio.files.display_name(item)
                   for item in self.app.audio.files.list_files()}
        for record in self.app.keyword_manager.keywords:
            assigned = [library[item] for item in record["audio_ids"] if item in library]
            row = BoxLayout(size_hint_y=None, height=66, spacing=8)
            row.add_widget(Label(text=f"{record['phrase']}  ·  {', '.join(assigned) or 'No audio assigned'}",
                                 color=WHITE, font_size="19sp", halign="left"))
            row.add_widget(button("EDIT", lambda instance, item=record: self.edit_keyword(item),
                                  height=58))
            row.add_widget(button("DELETE", lambda instance, item=record: self.delete_keyword(item),
                                  danger=True, height=58))
            self.listing.add_widget(row)

    def add_keyword(self, *_):
        self._edit_popup(None)

    def edit_keyword(self, record):
        self._edit_popup(record)

    def _edit_popup(self, record):
        popup_body = BoxLayout(orientation="vertical", spacing=12, padding=18)
        phrase = TextInput(text=record["phrase"] if record else "", multiline=False,
                           hint_text="Keyword or short phrase", font_size="22sp",
                           size_hint_y=None, height=60)
        popup_body.add_widget(phrase)
        popup_body.add_widget(Label(text="Choose one or more audio files:",
                                    color=MUTED, size_hint_y=None, height=34))
        selected = set(record["audio_ids"] if record else [])
        rows = GridLayout(cols=1, spacing=4, size_hint_y=None)
        rows.bind(minimum_height=rows.setter("height"))
        for item in self.app.audio.files.list_files():
            row = BoxLayout(size_hint_y=None, height=46)
            check = CheckBox(active=item["id"] in selected, size_hint_x=None, width=56)
            check.bind(active=lambda widget, value, identifier=item["id"]:
                       selected.add(identifier) if value else selected.discard(identifier))
            row.add_widget(check)
            row.add_widget(Label(text=self.app.audio.files.display_name(item),
                                 color=WHITE, halign="left"))
            rows.add_widget(row)
        scroll = ScrollView()
        scroll.add_widget(rows)
        popup_body.add_widget(scroll)
        popup = Popup(title="Edit keyword" if record else "Add keyword",
                      content=popup_body, size_hint=(0.78, 0.8))

        def save(*_):
            try:
                if record:
                    self.app.keyword_manager.edit(record["id"], phrase.text, list(selected))
                else:
                    self.app.keyword_manager.add(phrase.text, list(selected))
                popup.dismiss()
                self.refresh()
                self.app.root.get_screen("dashboard").refresh()
            except Exception as exc:
                self.app.notify(str(exc))

        popup_body.add_widget(button("SAVE KEYWORD", save, danger=True))
        popup.open()

    def delete_keyword(self, record):
        try:
            self.app.keyword_manager.delete(record["id"])
            self.refresh()
            self.app.root.get_screen("dashboard").refresh()
        except Exception as exc:
            self.app.notify(str(exc))

    def on_pre_enter(self, *_):
        self.refresh()
