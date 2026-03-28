from __future__ import annotations

from dataclasses import dataclass

from faster_whisper import WhisperModel

from .audio_capture import AudioBuffer


@dataclass(frozen=True, slots=True)
class TranscriptionResult:
    """Normalized output returned by the speech-to-text engine."""

    text: str
    language: str | None
    duration_seconds: float


class FasterWhisperEngine:
    """Lazy wrapper around faster-whisper for local transcription."""

    def __init__(
        self,
        *,
        model_name: str = "tiny",
        device: str = "cpu",
        compute_type: str = "int8",
        language: str = "es",
        cpu_threads: int = 6,
    ) -> None:
        self._model_name = model_name
        self._device = device
        self._compute_type = compute_type
        self._language = language
        self._cpu_threads = cpu_threads
        self._model: WhisperModel | None = None

    def set_model(self, model_name: str) -> None:
        if self._model_name != model_name:
            self._model_name = model_name
            self._model = None  # Forzar recarga en la siguiente transcripción

    def set_language(self, language: str | None) -> None:
        self._language = language

    def transcribe(self, audio: AudioBuffer) -> TranscriptionResult:
        if audio.is_empty:
            raise ValueError("No se capturo audio para transcribir.")

        segments, info = self._get_model().transcribe(
            audio.mono_samples(),
            language=self._language,
            vad_filter=True,
            beam_size=1,
        )
        text = " ".join(segment.text.strip() for segment in segments if segment.text.strip())
        return TranscriptionResult(
            text=text,
            language=getattr(info, "language", self._language),
            duration_seconds=audio.duration_seconds,
        )

    def _get_model(self) -> WhisperModel:
        if self._model is None:
            self._model = WhisperModel(
                self._model_name,
                device=self._device,
                compute_type=self._compute_type,
                cpu_threads=self._cpu_threads,
            )
        return self._model
