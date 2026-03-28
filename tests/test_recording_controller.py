from __future__ import annotations

from voxflow.engine.recording_controller import RecordingController, RecordingStatus


def test_toggle_switches_recording_state_and_notifies_listeners() -> None:
    controller = RecordingController()
    seen: list[RecordingStatus] = []
    controller.add_listener(seen.append)

    status = controller.toggle(origin="test-suite")

    assert controller.is_recording is True
    assert status == RecordingStatus(is_recording=True, origin="test-suite")
    assert seen == [status]


def test_cancel_moves_controller_back_to_idle() -> None:
    controller = RecordingController()

    controller.start(origin="shortcut")
    status = controller.cancel(origin="cancel-button")

    assert controller.is_recording is False
    assert status == RecordingStatus(is_recording=False, origin="cancel-button")
