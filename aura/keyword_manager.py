"""Keyword creation, association and complete-word matching."""

from __future__ import annotations

import re
import time
import uuid
from typing import Any, Callable


def normalize_keyword(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError("keyword must be text")
    normalized = " ".join(value.strip().split())
    if not normalized or len(normalized) > 80:
        raise ValueError("keyword must contain 1 to 80 characters")
    if any(not (char.isalnum() or char.isspace() or char in "'’-") for char in normalized):
        raise ValueError("keyword may contain letters, numbers, spaces, apostrophes, or hyphens")
    return normalized


def validate_keyword_records(records: list[dict[str, Any]]) -> None:
    if not isinstance(records, list):
        raise ValueError("keywords must be a list")
    identifiers: set[str] = set()
    names: set[str] = set()
    for record in records:
        if not isinstance(record, dict) or set(record) != {"id", "phrase", "audio_ids"}:
            raise ValueError("invalid keyword record")
        if not isinstance(record["id"], str) or not record["id"] or record["id"] in identifiers:
            raise ValueError("keyword IDs must be unique non-empty strings")
        identifiers.add(record["id"])
        phrase = normalize_keyword(record["phrase"])
        folded = phrase.casefold()
        if folded in names:
            raise ValueError("keywords must be unique ignoring case")
        names.add(folded)
        if (not isinstance(record["audio_ids"], list)
                or any(not isinstance(item, str) or not item for item in record["audio_ids"])
                or len(record["audio_ids"]) != len(set(record["audio_ids"]))):
            raise ValueError("audio_ids must be unique non-empty strings")


class KeywordManager:
    def __init__(self, storage: Any, clock: Callable[[], float] = time.monotonic):
        self.storage = storage
        self.clock = clock
        self._last_trigger: dict[str, float] = {}

    @property
    def keywords(self) -> list[dict[str, Any]]:
        return self.storage.keywords

    def add(self, phrase: str, audio_ids: list[str] | None = None) -> dict[str, Any]:
        phrase = normalize_keyword(phrase)
        if any(item["phrase"].casefold() == phrase.casefold() for item in self.keywords):
            raise ValueError("that keyword already exists")
        record = {"id": uuid.uuid4().hex, "phrase": phrase,
                  "audio_ids": list(dict.fromkeys(audio_ids or []))}
        self.storage.set_keywords([*self.keywords, record])
        return record

    def edit(self, identifier: str, phrase: str, audio_ids: list[str]) -> dict[str, Any]:
        phrase = normalize_keyword(phrase)
        for item in self.keywords:
            if item["id"] != identifier and item["phrase"].casefold() == phrase.casefold():
                raise ValueError("that keyword already exists")
        updated = []
        found = None
        for item in self.keywords:
            if item["id"] == identifier:
                found = {"id": identifier, "phrase": phrase,
                         "audio_ids": list(dict.fromkeys(audio_ids))}
                updated.append(found)
            else:
                updated.append(item)
        if found is None:
            raise KeyError(identifier)
        self.storage.set_keywords(updated)
        return found

    def delete(self, identifier: str) -> None:
        updated = [item for item in self.keywords if item["id"] != identifier]
        if len(updated) == len(self.keywords):
            raise KeyError(identifier)
        self.storage.set_keywords(updated)
        self._last_trigger.pop(identifier, None)

    def match(self, transcript: str, cooldown_seconds: float = 3.0) -> list[dict[str, Any]]:
        if not isinstance(transcript, str):
            return []
        if (isinstance(cooldown_seconds, bool)
                or not isinstance(cooldown_seconds, (int, float))
                or cooldown_seconds < 0):
            raise ValueError("cooldown_seconds must be a non-negative number")
        now = self.clock()
        matches = []
        for item in self.keywords:
            phrase = re.escape(item["phrase"])
            pattern = re.compile(rf"(?<!\w){phrase}(?!\w)", re.IGNORECASE | re.UNICODE)
            if pattern.search(transcript) and now - self._last_trigger.get(item["id"], float("-inf")) >= cooldown_seconds:
                self._last_trigger[item["id"]] = now
                matches.append(item)
        return matches
