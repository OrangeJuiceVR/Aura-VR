from pathlib import Path

import pytest

from aura.file_manager import AudioFileManager, validate_audio_file
from aura.storage import Storage


def test_audio_validation_accepts_supported_nonempty_files(tmp_path):
    source = tmp_path / "tone.MP3"
    source.write_bytes(b"fixture")
    assert validate_audio_file(source) == source


@pytest.mark.parametrize("filename,contents,error", [
    ("track.txt", b"data", ValueError),
    ("empty.wav", b"", ValueError),
    ("missing.ogg", None, FileNotFoundError),
])
def test_audio_validation_rejects_bad_files(tmp_path, filename, contents, error):
    path = tmp_path / filename
    if contents is not None:
        path.write_bytes(contents)
    with pytest.raises(error):
        validate_audio_file(path)


def test_audio_import_copies_into_private_library_and_delete_unassigns(tmp_path):
    storage = Storage(tmp_path / "app")
    source = tmp_path / "hello.wav"
    source.write_bytes(b"audio bytes")
    files = AudioFileManager(storage)
    imported = files.import_file(source)
    assert Path(imported["path"]).read_bytes() == b"audio bytes"
    assert files.display_name(imported) == "hello"
    files.rename(imported["id"], "Greeting track")
    assert files.display_name(imported) == "Greeting track"
    storage.set_keywords([{"id": "k1", "phrase": "Hello",
                           "audio_ids": [imported["id"]]}])
    files.delete(imported["id"])
    assert not Path(imported["path"]).exists()
    assert storage.keywords[0]["audio_ids"] == []
