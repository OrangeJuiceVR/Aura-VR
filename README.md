# Aura VR

Aura is a user-controlled, voice-triggered audio player with a large landscape 2D dashboard for Android-based Meta Quest devices. Add your own audio, associate one or more tracks with custom words or phrases, and explicitly start or stop Android speech recognition. Aura is **not** an immersive VR application.

## Features

- Bundled Vosk offline recognition through the Android Vosk SDK and PyJNIus, English (`en-US`) and German (`de-DE`); no Quest speech provider or network recognition service is needed.
- Explicit microphone permission request and visible STOP control; backgrounding the app stops listening and never restarts it automatically.
- Controlled 60-second microphone sessions with explicit restart while enabled, complete-word matching, and per-keyword cooldown. Aura never restarts after the user presses Stop or backgrounds the app.
- Import MP3, WAV, OGG, and M4A using Android's system document picker (Storage Access Framework). Selected files are copied to app-private storage.
- Assign multiple tracks to each keyword; optional random selection, preview, rename, delete, volume, and stop playback.
- Android `MediaPlayer` playback using media audio attributes; desktop preview uses Kivy's audio provider.
- JSON preferences, atomic saves, and recovery of malformed configuration.

## Requirements and Quest compatibility

- Meta Quest 3 running a supported Meta Quest OS / Android version (minimum API 26); this project targets Android API 35 and ARM64.
- English and German Vosk small models are bundled into each APK (approximately 85 MB of compressed model data combined) and copied into app-private storage on first use. APK download size is correspondingly larger; first model extraction may take several seconds and needs sufficient free storage.
- Microphone permission must be granted in Android's runtime prompt and can be changed later in system app settings.
- The application requests only `RECORD_AUDIO`. Audio import uses the SAF document picker, not broad storage access.
- The user should test installation and actual audio routing on the headset. Quest-specific store policy, OS behavior, runtime recognition provider, and speaker routing cannot be certified by desktop tests.

## Installation

Download a signed `Aura-VR-v<version>.apk` from the repository's GitHub Releases. Sideload it using the Meta Quest Developer Hub or another trusted ADB-based installer while developer mode is enabled. Open Aura from the Quest app library, grant microphone access when prompted, import audio, configure keywords, then press **START LISTENING**. Press **STOP LISTENING** to end recognition; the microphone is not restarted unless you explicitly start it again.

## Configuration and privacy

Keywords, audio associations, preferences, extracted models, and imported files are kept in Aura's private app storage. No audio or configuration is uploaded to this project or GitHub. Aura does not save raw microphone recordings. Speech recognition runs on-device using the bundled Vosk models; network access is not used for speech recognition. Recognition sessions are bounded and may end or fail because of Android microphone contention, permissions, resource pressure, or Quest OS restrictions.

## Architecture

| Path | Responsibility |
| --- | --- |
| `main.py` | Kivy application lifecycle, state wiring, and navigation |
| `aura/storage.py` | Atomic local JSON persistence and recovery |
| `aura/keyword_manager.py` | Keyword CRUD, matching, and cooldown |
| `aura/vosk_speech.py` | Bundled offline Vosk model and Android microphone sessions |
| `aura/vosk_models.py` | Safe extraction of bundled models into app-private storage |
| `scripts/fetch_vosk_models.py` | Fetches pinned models and verifies SHA-256 for builds |
| `aura/speech_manager.py` | Permission-gated, explicitly enabled listening |
| `aura/file_manager.py` | Validated private library, Android SAF import, stable associations |
| `aura/audio_manager.py` | Android MediaPlayer and Kivy desktop preview |
| `aura/settings.py` | Validated user preferences |
| `ui/` | Landscape dashboard, keyword, library, settings, and about screens |
| `.github/workflows/` | Debug artifact build and signed tag release |

## Development

Python 3.11 is recommended for the Android build. Install test dependencies and run the platform-independent tests:

```bash
python -m pip install -r requirements.txt
python -m pytest -q
```

For desktop UI work, install Kivy 2.3.1 as well. Speech recognition and SAF import are Android-only.

## Build a debug APK

Install Java 17, Apache Ant, Android SDK/NDK tooling, Buildozer 1.5.0, and Cython 0.29.36. Buildozer will install the configured Android build tools on first run:

```bash
python -m pip install buildozer==1.5.0 cython==0.29.36
buildozer -v android debug
```

The workflow `.github/workflows/build-apk.yml` builds the same ARM64 debug APK on pushes to `main` and on manual dispatch, then uploads it as an Actions artifact.

The build workflow fetches the two Apache-2.0 Vosk model archives from a versioned upstream mirror, verifies their pinned SHA-256 hashes, and bundles them into the APK. After every successful build, it also publishes a prerelease named `Aura VR v1.0.0 - First Build` with a unique tag such as `v1.0.0-debug.123` and an APK named `Aura-VR-v1.0.0-debug.apk`. This is a debug first build, not a production release.

Third-party license and attribution details are in [`NOTICE`](NOTICE).

## Signed GitHub Releases

Create a private Android signing keystore and add these **repository Actions secrets**: `AURA_KEYSTORE_BASE64` (base64-encoded keystore), `AURA_KEYSTORE_PASSWORD`, `AURA_KEY_ALIAS`, and `AURA_KEY_PASSWORD`. Keep the keystore and passwords private and make a secure offline backup; never commit them. Push a version tag such as `v1.0.0`. The release workflow tests the project, builds a debug artifact, builds a release APK, signs it with `apksigner`, verifies the signature, and only then creates a GitHub Release with generated notes and `Aura-VR-v1.0.0.apk`. Missing secrets or failed signature verification fail the workflow before release publication.

## Tests and hardware validation

`pytest` covers keyword creation/deletion, duplicate and case-insensitive complete-word matching, cooldown, audio association and validation, settings validation, JSON persistence, and invalid-config recovery. These are automated host-side tests; they do not prove Android microphone operation, recognition-provider availability, APK installation, Quest OS compliance, or headset-speaker routing. Before general distribution, install the signed APK on a Quest 3 and verify permission prompts, English/German recognition, STOP behavior, SAF import, supported codecs, playback volume, speaker routing, and audio/microphone interruptions.

## Troubleshooting

- **Offline model fails to load:** ensure the APK came from a successful model-bundling build, allow some time on first launch for extraction, and check free app storage. Reinstall the APK if the bundled assets were incomplete.
- **Permission denied:** grant Microphone permission in Quest app settings, then press Start again.
- **No sound or unsupported file:** test another MP3/WAV/OGG/M4A file, increase the in-app volume, stop and replay, and confirm the headset's media volume. Decoder and routing behavior vary by OS; report hardware issues with the Quest OS version and file codec.
- **Keyword does not trigger:** check the selected recognition language, phrase spelling, assignment, and cooldown. Matching requires the complete keyword or phrase in a recognized result.
- **Build fails locally:** confirm Java 17, accepted Android SDK licenses, enough disk space for Buildozer's SDK/NDK downloads, and the versions above. CI build logs are attached to the Actions run.

## Screenshots

Screenshots from a physical Quest 3 should be added after hardware testing. No hardware screenshots are claimed by this repository yet.
