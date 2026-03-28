from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable


@dataclass(frozen=True, slots=True)
class RecordingStatus:
    """Small immutable payload used to notify the UI about recording changes."""

    is_recording: bool
    origin: str


RecordingListener = Callable[[RecordingStatus], None]


@dataclass(slots=True)
class RecordingController:
    """Own the recording state independently from GTK widgets."""

    _listeners: list[RecordingListener] = field(default_factory=list)
    _is_recording: bool = False

    @property
    def is_recording(self) -> bool:
        return self._is_recording

    def add_listener(self, listener: RecordingListener) -> None:
        self._listeners.append(listener)

    def start(self, *, origin: str) -> RecordingStatus:
        return self._set_recording_state(is_recording=True, origin=origin)

    def stop(self, *, origin: str) -> RecordingStatus:
        return self._set_recording_state(is_recording=False, origin=origin)

    def cancel(self, *, origin: str) -> RecordingStatus:
        return self._set_recording_state(is_recording=False, origin=origin)

    def toggle(self, *, origin: str) -> RecordingStatus:
        if self._is_recording:
            return self.stop(origin=origin)
        return self.start(origin=origin)

    def _set_recording_state(self, *, is_recording: bool, origin: str) -> RecordingStatus:
        self._is_recording = is_recording
        status = RecordingStatus(is_recording=is_recording, origin=origin)
        for listener in tuple(self._listeners):
            listener(status)
        return status
