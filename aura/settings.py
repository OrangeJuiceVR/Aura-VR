"""Validated user preferences for Aura."""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any


@dataclass
class AppSettings:
    language: str = "en-US"
    volume: float = 0.8
    cooldown_seconds: float = 3.0
    random_playback: bool = False
    playback_behavior: str = "replace"

    def validate(self) -> None:
        if self.language not in {"en-US", "de-DE"}:
            raise ValueError("language must be en-US or de-DE")
        if isinstance(self.volume, bool) or not isinstance(self.volume, (int, float)):
            raise ValueError("volume must be a number")
        if not 0.0 <= float(self.volume) <= 1.0:
            raise ValueError("volume must be between 0 and 1")
        if (isinstance(self.cooldown_seconds, bool)
                or not isinstance(self.cooldown_seconds, (int, float))):
            raise ValueError("cooldown_seconds must be a number")
        if not 0.0 <= float(self.cooldown_seconds) <= 3600.0:
            raise ValueError("cooldown_seconds must be between 0 and 3600")
        if not isinstance(self.random_playback, bool):
            raise ValueError("random_playback must be a boolean")
        if self.playback_behavior not in {"replace", "ignore"}:
            raise ValueError("playback_behavior must be replace or ignore")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AppSettings":
        if not isinstance(data, dict):
            raise ValueError("settings must be an object")
        allowed = {field for field in cls.__dataclass_fields__}
        if set(data) - allowed:
            raise ValueError("settings contain unknown fields")
        result = cls(**data)
        result.validate()
        return result

    def to_dict(self) -> dict[str, Any]:
        self.validate()
        return asdict(self)
