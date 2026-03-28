from __future__ import annotations

import numpy as np

from voxflow.engine.audio_capture import AudioBuffer
from voxflow.engine.stt_engine import TranscriptionResult
from voxflow.engine.transcription_workflow import TranscriptionWorkflow


class FakeRecorder:
    def __init__(self, audio: AudioBuffer) -> None:
        self.audio = audio
        self.start_calls = 0
        self.stop_calls = 0
        self.cancel_calls = 0

    def start(self) -> None:
        self.start_calls += 1

    def stop(self) -> AudioBuffer:
        self.stop_calls += 1
        return self.audio

    def cancel(self) -> None:
        self.cancel_calls += 1


class FakeEngine:
    def __init__(self, result: TranscriptionResult) -> None:
        self.result = result
        self.inputs: list[AudioBuffer] = []

    def transcribe(self, audio: AudioBuffer) -> TranscriptionResult:
        self.inputs.append(audio)
        return self.result


def immediate_runner(task) -> None:
    task()


def test_workflow_transcribes_audio_through_injected_runner() -> None:
    audio = AudioBuffer(samples=np.zeros((16_000, 1), dtype=np.float32), sample_rate=16_000, channels=1)
    recorder = FakeRecorder(audio=audio)
    expected = TranscriptionResult(text="texto generado", language="es", duration_seconds=1.0)
    engine = FakeEngine(result=expected)
    workflow = TranscriptionWorkflow(
        recorder=recorder,
        engine=engine,
        background_runner=immediate_runner,
    )
    results: list[TranscriptionResult] = []
    errors: list[Exception] = []

    workflow.start_recording()
    workflow.stop_recording(on_result=results.append, on_error=errors.append)

    assert recorder.start_calls == 1
    assert recorder.stop_calls == 1
    assert results == [expected]
    assert errors == []
    assert engine.inputs == [audio]
    assert workflow.is_recording is False
    assert workflow.is_transcribing is False


def test_workflow_reports_empty_audio_as_error() -> None:
    empty_audio = AudioBuffer(samples=np.array([], dtype=np.float32), sample_rate=16_000, channels=1)
    recorder = FakeRecorder(audio=empty_audio)
    engine = FakeEngine(
        result=TranscriptionResult(text="ignorado", language="es", duration_seconds=0.0)
    )
    workflow = TranscriptionWorkflow(
        recorder=recorder,
        engine=engine,
        background_runner=immediate_runner,
    )
    errors: list[Exception] = []

    workflow.start_recording()
    workflow.stop_recording(on_result=lambda _result: None, on_error=errors.append)

    assert len(errors) == 1
    assert str(errors[0]) == "No se capturo audio para transcribir."
    assert engine.inputs == []


def test_workflow_cancel_delegates_to_recorder() -> None:
    audio = AudioBuffer(samples=np.zeros((800, 1), dtype=np.float32), sample_rate=16_000, channels=1)
    recorder = FakeRecorder(audio=audio)
    engine = FakeEngine(
        result=TranscriptionResult(text="texto", language="es", duration_seconds=0.05)
    )
    workflow = TranscriptionWorkflow(
        recorder=recorder,
        engine=engine,
        background_runner=immediate_runner,
    )

    workflow.start_recording()
    workflow.cancel_recording()

    assert recorder.cancel_calls == 1
    assert workflow.is_recording is False
