"""Private audio-library file management and Android SAF integration."""

from __future__ import annotations

from pathlib import Path
import re
import shutil
import uuid

from .storage import SUPPORTED_AUDIO


def validate_audio_file(path: str | Path) -> Path:
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(f"Audio file does not exist: {source}")
    if source.suffix.lower() not in SUPPORTED_AUDIO:
        raise ValueError(f"Unsupported audio format: {source.suffix or '(none)'}")
    if source.stat().st_size <= 0:
        raise ValueError("Audio file is empty")
    return source


class AudioFileManager:
    def __init__(self, storage):
        self.storage = storage

    def list_files(self) -> list[dict[str, str]]:
        result = []
        for path in sorted(self.storage.audio_dir.iterdir(), key=lambda p: p.name.casefold()):
            if path.is_file() and path.suffix.lower() in SUPPORTED_AUDIO:
                result.append({"id": path.name, "name": path.stem,
                               "path": str(path), "format": path.suffix.lower()[1:]})
        return result

    def import_file(self, source: str | Path, display_name: str | None = None) -> dict[str, str]:
        source = validate_audio_file(source)
        name = display_name if display_name is not None else source.stem
        name = re.sub(r"[^\w .()'-]", "_", name, flags=re.UNICODE).strip(" .")
        if not name:
            name = "Audio"
        identifier = f"{uuid.uuid4().hex}{source.suffix.lower()}"
        destination = self.storage.audio_dir / identifier
        shutil.copyfile(source, destination)
        if destination.stat().st_size != source.stat().st_size:
            destination.unlink(missing_ok=True)
            raise OSError("Audio file copy was incomplete")
        (self.storage.audio_dir / f"{identifier}.name").write_text(name, encoding="utf-8")
        return {"id": identifier, "name": name, "path": str(destination),
                "format": source.suffix.lower()[1:]}

    def import_uri(self, uri: str, content_resolver, display_name: str) -> dict[str, str]:
        extension = Path(display_name).suffix.lower()
        if extension not in SUPPORTED_AUDIO:
            raise ValueError(f"Unsupported audio format: {extension or '(none)'}")
        temporary = self.storage.audio_dir / f".import-{uuid.uuid4().hex}{extension}"
        try:
            import_content_uri(uri, temporary, content_resolver)
            return self.import_file(temporary, Path(display_name).stem)
        finally:
            temporary.unlink(missing_ok=True)

    def rename(self, identifier: str, display_name: str) -> None:
        if not self._path(identifier).is_file():
            raise FileNotFoundError(identifier)
        safe = re.sub(r"[^\w .()'-]", "_", display_name, flags=re.UNICODE).strip(" .")
        if not safe:
            raise ValueError("name cannot be empty")
        # Display names are kept in a sidecar to preserve opaque, stable audio IDs.
        sidecar = self.storage.audio_dir / f"{identifier}.name"
        sidecar.write_text(safe, encoding="utf-8")

    def delete(self, identifier: str) -> None:
        path = self._path(identifier)
        if not path.is_file():
            raise FileNotFoundError(identifier)
        path.unlink()
        (self.storage.audio_dir / f"{identifier}.name").unlink(missing_ok=True)
        records = []
        for item in self.storage.keywords:
            records.append({**item, "audio_ids": [audio_id for audio_id in item["audio_ids"]
                                                   if audio_id != identifier]})
        self.storage.set_keywords(records)

    def _path(self, identifier: str) -> Path:
        if Path(identifier).name != identifier or Path(identifier).suffix.lower() not in SUPPORTED_AUDIO:
            raise ValueError("invalid audio identifier")
        return self.storage.audio_dir / identifier

    def display_name(self, item: dict[str, str]) -> str:
        sidecar = self.storage.audio_dir / f"{item['id']}.name"
        return sidecar.read_text(encoding="utf-8") if sidecar.exists() else item["name"]


def import_content_uri(uri: str, destination: str | Path, content_resolver) -> Path:
    """Copy a SAF content URI into private storage without relying on URI paths."""
    destination = Path(destination)
    stream = content_resolver.openInputStream(uri)
    if stream is None:
        raise OSError("Android could not open the selected audio file")
    source = stream
    try:
        with destination.open("wb") as target:
            buffer = bytearray(64 * 1024)
            while True:
                count = source.read(buffer)
                if count <= 0:
                    break
                target.write(buffer[:count])
    finally:
        source.close()
    validate_audio_file(destination)
    return destination


class AndroidSAFPicker:
    """Open Android's system document picker and import the selected audio privately."""

    REQUEST_CODE = 0xA713

    def __init__(self, audio_files: AudioFileManager, callback):
        self.audio_files = audio_files
        self.callback = callback
        self._listener = None

    def open(self) -> None:
        from jnius import autoclass, PythonJavaClass, java_method
        from android.runnable import run_on_ui_thread

        owner = self
        PythonActivity = autoclass("org.kivy.android.PythonActivity")

        class ResultListener(PythonJavaClass):
            __javainterfaces__ = ["org/kivy/android/PythonActivity$ActivityResultListener"]
            __javacontext__ = "app"

            @java_method("(IILandroid/content/Intent;)V")
            def onActivityResult(self, request_code, result_code, data):
                if request_code != owner.REQUEST_CODE:
                    return
                PythonActivity.unregisterActivityResultListener(owner._listener)
                owner._listener = None
                if data is None or result_code != -1:
                    owner.callback(None, "No audio file was selected.")
                    return
                try:
                    resolver = PythonActivity.mActivity.getContentResolver()
                    uri = data.getData()
                    cursor = resolver.query(uri, None, None, None, None)
                    display_name = None
                    if cursor is not None:
                        try:
                            if cursor.moveToFirst():
                                column = cursor.getColumnIndex("_display_name")
                                if column >= 0:
                                    display_name = str(cursor.getString(column))
                        finally:
                            cursor.close()
                    if not display_name:
                        display_name = str(uri.getLastPathSegment() or "")
                    imported = owner.audio_files.import_uri(
                        str(uri.toString()), resolver, display_name)
                    owner.callback(imported, None)
                except Exception as exc:
                    owner.callback(None, str(exc))
                return

        self._listener = ResultListener()

        @run_on_ui_thread
        def launch():
            PythonActivity.registerActivityResultListener(self._listener)
            Intent = autoclass("android.content.Intent")
            intent = Intent(Intent.ACTION_OPEN_DOCUMENT)
            intent.addCategory(Intent.CATEGORY_OPENABLE)
            intent.setType("audio/*")
            PythonActivity.mActivity.startActivityForResult(intent, self.REQUEST_CODE)
        launch()
