"""Download pinned Apache-2.0 Vosk small models for Android app assets."""

from __future__ import annotations

import hashlib
from pathlib import Path
import urllib.request

MODELS = {
    "en-US": (
        "vosk-model-small-en-us-0.15.zip",
        "https://github.com/SEPIA-Framework/sepia-stt-server/releases/download/"
        "v0.9.5/vosk-model-small-en-us-0.15.zip",
        "30f26242c4eb449f948e42cb302dd7a686cb29a3423a8367f99ff41780942498",
    ),
    "de-DE": (
        "vosk-model-small-de-0.15.zip",
        "https://github.com/SEPIA-Framework/sepia-stt-server/releases/download/"
        "v0.9.5/vosk-model-small-de-0.15.zip",
        "b7e53c90b1f0a38456f4cd62b366ecd58803cd97cd42b06438e2c131713d5e43",
    ),
}


def fetch(destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    for language, (filename, url, expected_sha256) in MODELS.items():
        target = destination / f"{language}.zip"
        temporary = target.with_suffix(".zip.part")
        digest = hashlib.sha256()
        try:
            request = urllib.request.Request(
                url, headers={"User-Agent": "Aura-VR-build/1.0"})
            with urllib.request.urlopen(request, timeout=60) as response:
                with temporary.open("wb") as output:
                    while chunk := response.read(1024 * 1024):
                        digest.update(chunk)
                        output.write(chunk)
            actual_sha256 = digest.hexdigest()
            if actual_sha256 != expected_sha256:
                raise ValueError(
                    f"SHA-256 mismatch for {filename}: expected "
                    f"{expected_sha256}, got {actual_sha256}")
            temporary.replace(target)
            print(f"{language}: verified {filename} ({target.stat().st_size} bytes)")
        finally:
            temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    fetch(Path("assets/vosk_models"))
