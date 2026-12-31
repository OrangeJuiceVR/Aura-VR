"""Safe extraction of pinned offline Vosk models bundled in the Android APK."""

from __future__ import annotations

from pathlib import Path, PurePosixPath
import shutil
import zipfile

MODEL_NAMES = {
    "en-US": "vosk-model-small-en-us-0.15",
    "de-DE": "vosk-model-small-de-0.15",
}


def extract_model_from_apk(apk_path: str | Path, destination: str | Path,
                           language: str) -> Path:
    if language not in MODEL_NAMES:
        raise ValueError(f"Unsupported offline recognition language: {language}")
    expected_root = MODEL_NAMES[language]
    asset_name = f"assets/models/{language}.zip"
    destination = Path(destination)
    model_path = destination / expected_root
    if (model_path / "am" / "final.mdl").is_file() and (model_path / "conf" / "model.conf").is_file():
        return model_path

    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(apk_path) as apk:
        with apk.open(asset_name) as packaged_model:
            with zipfile.ZipFile(packaged_model) as model_archive:
                entries = model_archive.infolist()
                if not entries:
                    raise ValueError(f"Bundled {language} speech model is empty")
                for entry in entries:
                    member = PurePosixPath(entry.filename)
                    if member.is_absolute() or ".." in member.parts:
                        raise ValueError("Speech model archive contains an unsafe path")
                    if not member.parts or member.parts[0] != expected_root:
                        raise ValueError("Speech model archive has an unexpected layout")
                    if (entry.external_attr >> 16) & 0o170000 == 0o120000:
                        raise ValueError("Speech model archive contains a symbolic link")

                for entry in entries:
                    member = PurePosixPath(entry.filename)
                    target = destination.joinpath(*member.parts)
                    if entry.is_dir():
                        target.mkdir(parents=True, exist_ok=True)
                    else:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        with model_archive.open(entry) as source, target.open("wb") as output:
                            shutil.copyfileobj(source, output, length=1024 * 1024)

    if not (model_path / "am" / "final.mdl").is_file() or not (
            model_path / "conf" / "model.conf").is_file():
        raise ValueError(f"The bundled {language} speech model is incomplete")
    return model_path
