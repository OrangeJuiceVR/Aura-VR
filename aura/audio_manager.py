"""Private audio library and Android-native playback."""

from __future__ import annotations

import random

from .file_manager import AudioFileManager


class AudioManager:
    def __init__(self, storage, volume=0.8, random_playback=False,
                 playback_behavior="replace", on_error=None):
        self.files = AudioFileManager(storage)
        self.volume = volume
        self.random_playback = random_playback
        self.playback_behavior = playback_behavior
        self.on_error = on_error or (lambda message: None)
        self._player = None
        self._desktop_sound = None
        self._current_id = None
        self._prepared_listener = None
        self._error_listener = None
        self._completion_listener = None

    def play_for_keyword(self, keyword):
        files = [item for item in self.files.list_files()
                 if item["id"] in keyword["audio_ids"]]
        if not files:
            raise FileNotFoundError(f"No available audio is assigned to “{keyword['phrase']}”.")
        if self.random_playback:
            selected = random.choice(files)
        else:
            selected = files[0]
        self.play(selected["id"])
        return selected

    def play(self, identifier: str) -> None:
        item = next((entry for entry in self.files.list_files()
                     if entry["id"] == identifier), None)
        if item is None:
            raise FileNotFoundError(identifier)
        if self.playback_behavior == "ignore" and self._is_playing():
            return
        self.stop()
        try:
            from kivy.utils import platform
            if platform == "android":
                from jnius import autoclass
                from android.runnable import run_on_ui_thread
                from pathlib import Path
                Uri = autoclass("android.net.Uri")
                File = autoclass("java.io.File")
                MediaPlayer = autoclass("android.media.MediaPlayer")
                AudioAttributes = autoclass("android.media.AudioAttributes")
                PythonActivity = autoclass("org.kivy.android.PythonActivity")
                player = MediaPlayer()
                attributes = (AudioAttributes.Builder()
                              .setUsage(AudioAttributes.USAGE_MEDIA)
                              .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC)
                              .build())
                player.setAudioAttributes(attributes)
                player.setDataSource(PythonActivity.mActivity,
                                     Uri.fromFile(File(str(Path(item["path"]).resolve()))))
                player.setVolume(float(self.volume), float(self.volume))
                self._player = player
                self._prepared_listener = _prepared_listener()
                self._error_listener = _error_listener(self)
                self._completion_listener = _completion_listener(self)

                @run_on_ui_thread
                def prepare_and_start():
                    try:
                        player.setOnPreparedListener(self._prepared_listener)
                        player.setOnErrorListener(self._error_listener)
                        player.setOnCompletionListener(self._completion_listener)
                        player.prepareAsync()
                    except Exception as exc:
                        try:
                            player.release()
                        finally:
                            self.on_error(f"Could not prepare audio for playback: {exc}")
                        self._player = None
                        self._current_id = None
                prepare_and_start()
            else:
                from kivy.core.audio import SoundLoader
                self._desktop_sound = SoundLoader.load(item["path"])
                if self._desktop_sound is None:
                    raise RuntimeError("No compatible audio decoder is available.")
                self._desktop_sound.volume = float(self.volume)
                self._desktop_sound.play()
            self._current_id = identifier
        except Exception:
            self._player = None
            self._desktop_sound = None
            self._current_id = None
            raise

    def _is_playing(self) -> bool:
        if self._player is not None:
            try:
                return bool(self._player.isPlaying())
            except Exception:
                self._player = None
                return False
        return bool(self._desktop_sound is not None
                    and getattr(self._desktop_sound, "state", None) == "play")

    def stop(self) -> None:
        if self._player is not None:
            try:
                self._player.stop()
            except Exception as exc:
                self.on_error(f"Audio playback could not be stopped cleanly: {exc}")
            try:
                self._player.release()
            except Exception as exc:
                self.on_error(f"Audio player resources could not be released: {exc}")
            self._player = None
        if self._desktop_sound is not None:
            try:
                self._desktop_sound.stop()
            except Exception as exc:
                self.on_error(f"Audio playback could not be stopped cleanly: {exc}")
            finally:
                self._desktop_sound = None
        self._current_id = None
        self._prepared_listener = None
        self._error_listener = None
        self._completion_listener = None

    def set_volume(self, value: float) -> None:
        if not 0 <= float(value) <= 1:
            raise ValueError("volume must be between 0 and 1")
        self.volume = float(value)
        if self._player is not None:
            self._player.setVolume(self.volume, self.volume)
        if self._desktop_sound is not None:
            self._desktop_sound.volume = self.volume

    def _playback_error(self, player, what, extra):
        self._player = None
        self._current_id = None
        try:
            player.release()
        except Exception as exc:
            self.on_error(f"Audio player resources could not be released: {exc}")
        finally:
            self._prepared_listener = None
            self._error_listener = None
            self._completion_listener = None
        self.on_error(f"Android audio playback failed (error {what}, detail {extra}).")
        return True

    def _playback_complete(self, player):
        self._player = None
        self._current_id = None
        try:
            player.release()
        except Exception as exc:
            self.on_error(f"Audio player resources could not be released: {exc}")
        self._prepared_listener = None
        self._error_listener = None
        self._completion_listener = None


def _prepared_listener():
    from jnius import PythonJavaClass, java_method

    class PreparedListener(PythonJavaClass):
        __javainterfaces__ = ["android/media/MediaPlayer$OnPreparedListener"]
        __javacontext__ = "app"

        @java_method("(Landroid/media/MediaPlayer;)V")
        def onPrepared(self, player):
            player.start()
    return PreparedListener()


def _error_listener(manager):
    from jnius import PythonJavaClass, java_method

    class ErrorListener(PythonJavaClass):
        __javainterfaces__ = ["android/media/MediaPlayer$OnErrorListener"]
        __javacontext__ = "app"

        @java_method("(Landroid/media/MediaPlayer;II)Z")
        def onError(self, player, what, extra):
            return manager._playback_error(player, what, extra)
    return ErrorListener()


def _completion_listener(manager):
    from jnius import PythonJavaClass, java_method

    class CompletionListener(PythonJavaClass):
        __javainterfaces__ = ["android/media/MediaPlayer$OnCompletionListener"]
        __javacontext__ = "app"

        @java_method("(Landroid/media/MediaPlayer;)V")
        def onCompletion(self, player):
            manager._playback_complete(player)
    return CompletionListener()
