from pathlib import Path
import zipfile

import pytest

from aura.vosk_models import extract_model_from_apk
from aura.vosk_speech import VoskSpeech


def make_model_apk(path: Path, model_name="vosk-model-small-en-us-0.15"):
    model_bytes = Path(path).with_suffix(".model.zip")
    with zipfile.ZipFile(model_bytes, "w") as model:
        model.writestr(f"{model_name}/am/final.mdl", b"model")
        model.writestr(f"{model_name}/conf/model.conf", b"configuration")
    with zipfile.ZipFile(path, "w") as apk:
        apk.write(model_bytes, "assets/models/en-US.zip")
    model_bytes.unlink()


def test_extracts_bundled_model_into_private_storage(tmp_path):
    apk = tmp_path / "application.apk"
    destination = tmp_path / "private-models"
    make_model_apk(apk)

    extracted = extract_model_from_apk(apk, destination, "en-US")

    assert extracted == destination / "vosk-model-small-en-us-0.15"
    assert (extracted / "am/final.mdl").read_bytes() == b"model"
    assert (extracted / "conf/model.conf").read_bytes() == b"configuration"
    assert extract_model_from_apk(apk, destination, "en-US") == extracted


def test_extraction_rejects_archive_path_traversal(tmp_path):
    apk = tmp_path / "malicious.apk"
    model_bytes = tmp_path / "model.zip"
    with zipfile.ZipFile(model_bytes, "w") as model:
        model.writestr("../outside.txt", b"no")
    with zipfile.ZipFile(apk, "w") as package:
        package.write(model_bytes, "assets/models/en-US.zip")

    with pytest.raises(ValueError, match="unsafe path"):
        extract_model_from_apk(apk, tmp_path / "private", "en-US")
    assert not (tmp_path / "outside.txt").exists()


def test_extraction_rejects_wrong_language_model(tmp_path):
    apk = tmp_path / "wrong-language.apk"
    make_model_apk(apk, "vosk-model-small-de-0.15")

    with pytest.raises(ValueError, match="unexpected layout"):
        extract_model_from_apk(apk, tmp_path / "private", "en-US")


def test_unknown_language_is_rejected_before_apk_access(tmp_path):
    with pytest.raises(ValueError, match="Unsupported"):
        extract_model_from_apk(tmp_path / "not-found.apk", tmp_path / "private", "fr-FR")


def test_offline_recognizer_delivers_only_active_final_results():
    transcripts = []
    speech = VoskSpeech(lambda state: None, transcripts.append, lambda error: None)
    speech._active = True
    speech._generation = 2

    speech._deliver_result(2, '{"text": "hello there"}')
    speech._deliver_result(1, '{"text": "stale result"}')
    speech._deliver_result(2, '{"partial": "still speaking"}')

    assert transcripts == ["hello there"]
