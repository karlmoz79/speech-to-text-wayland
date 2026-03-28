from __future__ import annotations

from dataclasses import dataclass, field
from threading import Lock

import numpy as np
import sounddevice as sd


@dataclass(frozen=True, slots=True)
class AudioBuffer:
    """In-memory audio payload captured from the microphone."""

    samples: np.ndarray
    sample_rate: int
    channels: int

    @property
    def duration_seconds(self) -> float:
        if self.samples.size == 0:
            return 0.0
        total_frames = self.samples.shape[0]
        return total_frames / self.sample_rate

    @property
    def is_empty(self) -> bool:
        return self.samples.size == 0

    def mono_samples(self) -> np.ndarray:
        if self.samples.ndim == 1:
            return self.samples.astype(np.float32, copy=False)
        return self.samples.mean(axis=1, dtype=np.float32)


@dataclass(slots=True)
class SoundDeviceRecorder:
    """Capture microphone audio through sounddevice without blocking GTK."""

    sample_rate: int = 16_000
    channels: int = 1
    dtype: str = "float32"
    device: str | int | None = None
    _frames: list[np.ndarray] = field(default_factory=list)
    _lock: Lock = field(default_factory=Lock)
    _stream: sd.InputStream | None = None

    def set_device(self, device: str | int | None) -> None:
        self.device = device

    def start(self) -> None:
        if self._stream is not None:
            raise RuntimeError("Ya existe una grabacion activa.")

        self._frames.clear()
        self._stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=self.channels,
            dtype=self.dtype,
            device=self.device,
            callback=self._on_audio_chunk,
        )
        self._stream.start()

    def stop(self) -> AudioBuffer:
        stream = self._detach_stream()
        stream.stop()
        stream.close()

        with self._lock:
            frames = list(self._frames)
            self._frames.clear()

        if not frames:
            empty_audio = np.array([], dtype=np.float32)
            return AudioBuffer(samples=empty_audio, sample_rate=self.sample_rate, channels=self.channels)

        samples = np.concatenate(frames, axis=0)
        return AudioBuffer(samples=samples, sample_rate=self.sample_rate, channels=self.channels)

    def cancel(self) -> None:
        stream = self._stream
        if stream is None:
            return

        self._stream = None
        stream.stop()
        stream.close()

        with self._lock:
            self._frames.clear()

    def _detach_stream(self) -> sd.InputStream:
        stream = self._stream
        if stream is None:
            raise RuntimeError("No hay una grabacion activa para detener.")
        self._stream = None
        return stream

    def _on_audio_chunk(
        self,
        indata: np.ndarray,
        _frames: int,
        _time: object,
        status: sd.CallbackFlags,
    ) -> None:
        if status:
            raise RuntimeError(f"Error de captura de audio: {status}")

        with self._lock:
            self._frames.append(indata.copy())
