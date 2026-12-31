"""Atomic, recoverable JSON persistence for application data."""

from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
from typing import Any

from .settings import AppSettings

SUPPORTED_AUDIO = {".mp3", ".wav", ".ogg", ".m4a"}


class Storage:
    def __init__(self, root: str | Path):
        self.root = Path(root)
        self.audio_dir = self.root / "audio"
        self.config_path = self.root / "config.json"
        self.audio_dir.mkdir(parents=True, exist_ok=True)
        self._data: dict[str, Any] = {"keywords": [], "settings": AppSettings().to_dict()}
        self.load()

    def load(self) -> dict[str, Any]:
        if not self.config_path.exists():
            return self._data
        try:
            loaded = json.loads(self.config_path.read_text(encoding="utf-8"))
            if not isinstance(loaded, dict) or set(loaded) != {"keywords", "settings"}:
                raise ValueError("configuration must contain keywords and settings")
            if not isinstance(loaded["keywords"], list):
                raise ValueError("keywords must be a list")
            from .keyword_manager import validate_keyword_records
            validate_keyword_records(loaded["keywords"])
            settings = AppSettings.from_dict(loaded["settings"])
            self._data = {"keywords": loaded["keywords"], "settings": settings.to_dict()}
        except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError):
            backup = self.config_path.with_name("config.json.corrupt")
            try:
                os.replace(self.config_path, backup)
            except OSError:
                pass
            self._data = {"keywords": [], "settings": AppSettings().to_dict()}
            self.save()
        return self._data

    def save(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix=".config-", suffix=".tmp", dir=self.root)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(self._data, stream, indent=2, ensure_ascii=False)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.config_path)
        except OSError:
            try:
                os.unlink(temporary)
            except OSError:
                pass
            raise

    @property
    def keywords(self) -> list[dict[str, Any]]:
        return self._data["keywords"]

    def set_keywords(self, records: list[dict[str, Any]]) -> None:
        from .keyword_manager import validate_keyword_records
        validate_keyword_records(records)
        self._data["keywords"] = records
        self.save()

    @property
    def settings(self) -> AppSettings:
        return AppSettings.from_dict(self._data["settings"])

    def set_settings(self, settings: AppSettings) -> None:
        self._data["settings"] = settings.to_dict()
        self.save()
