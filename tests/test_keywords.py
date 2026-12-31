import pytest

from aura.keyword_manager import KeywordManager
from aura.storage import Storage


def test_keyword_create_delete_and_duplicate_detection(tmp_path):
    manager = KeywordManager(Storage(tmp_path))
    created = manager.add("Hello")
    assert manager.keywords == [created]
    with pytest.raises(ValueError, match="already exists"):
        manager.add("hello")
    manager.delete(created["id"])
    assert manager.keywords == []


def test_matching_is_case_insensitive_and_requires_whole_words(tmp_path):
    manager = KeywordManager(Storage(tmp_path))
    hello = manager.add("Hello")
    assert manager.match("Well, HELLO there!") == [hello]
    assert manager.match("shelloworld") == []


def test_multiple_keyword_matches_and_cooldown(tmp_path):
    now = [10.0]
    manager = KeywordManager(Storage(tmp_path), clock=lambda: now[0])
    hello = manager.add("Hello")
    manager.add("Good morning")
    assert [item["id"] for item in manager.match("hello, GOOD MORNING")] == [
        hello["id"], manager.keywords[1]["id"]]
    assert manager.match("hello", cooldown_seconds=2) == []
    now[0] += 2
    assert manager.match("hello", cooldown_seconds=2) == [hello]
    with pytest.raises(ValueError, match="non-negative"):
        manager.match("hello", cooldown_seconds=-1)


def test_keyword_audio_association_and_edit(tmp_path):
    manager = KeywordManager(Storage(tmp_path))
    record = manager.add("Hello", ["audio-a", "audio-a", "audio-b"])
    assert record["audio_ids"] == ["audio-a", "audio-b"]
    edited = manager.edit(record["id"], "Hi there", ["audio-b"])
    assert edited["phrase"] == "Hi there"
    assert edited["audio_ids"] == ["audio-b"]
