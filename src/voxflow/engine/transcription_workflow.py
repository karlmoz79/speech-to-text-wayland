from __future__ import annotations

from collections.abc import Callable
from threading import Lock, Thread

from .audio_capture import AudioBuffer, SoundDeviceRecorder
from .stt_engine import FasterWhisperEngine, TranscriptionResult

ResultCallback = Callable[[TranscriptionResult], None]
ErrorCallback = Callable[[Exception], None]
BackgroundRunner = Callable[[Callable[[], None]], None]


def threaded_runner(task: Callable[[], None]) -> None:
    """Run a transcription task in a daemon thread."""
    Thread(target=task, daemon=True).start()


class TranscriptionWorkflow:
    """Coordinate recording lifecycle and background transcription."""

    def __init__(
        self,
        *,
        recorder: SoundDeviceRecorder | None = None,
        engine: FasterWhisperEngine | None = None,
        background_runner: BackgroundRunner | None = None,
    ) -> None:
        self._recorder = recorder or SoundDeviceRecorder()
        self._engine = engine or FasterWhisperEngine()
        self._background_runner = background_runner or threaded_runner
        self._lock = Lock()
        self._is_recording = False
        self._is_transcribing = False

    @property
    def is_recording(self) -> bool:
        with self._lock:
            return self._is_recording

    @property
    def is_transcribing(self) -> bool:
        with self._lock:
            return self._is_transcribing

    def set_engine_model(self, model_name: str) -> None:
        self._engine.set_model(model_name)

    def set_input_device(self, device: str | int | None) -> None:
        self._recorder.set_device(device)

    def set_language(self, language: str | None) -> None:
        self._engine.set_language(language)

    def start_recording(self) -> None:
        self._recorder.start()
        with self._lock:
            self._is_recording = True

    def stop_recording(
        self,
        *,
        on_result: ResultCallback,
        on_error: ErrorCallback,
    ) -> None:
        try:
            audio = self._recorder.stop()
        except Exception as exc:
            self._mark_recording_stopped()
            on_error(exc)
            return

        self._mark_recording_stopped()
        if audio.is_empty:
            on_error(ValueError("No se capturo audio para transcribir."))
            return

        with self._lock:
            self._is_transcribing = True

        def task() -> None:
            try:
                result = self._engine.transcribe(audio)
            except Exception as exc:
                on_error(exc)
            else:
                on_result(result)
            finally:
                with self._lock:
                    self._is_transcribing = False

        self._background_runner(task)

    def cancel_recording(self) -> None:
        self._recorder.cancel()
        self._mark_recording_stopped()

    def _mark_recording_stopped(self) -> None:
        with self._lock:
            self._is_recording = False
