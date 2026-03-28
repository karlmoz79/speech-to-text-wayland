from __future__ import annotations

import gi

gi.require_version("Gio", "2.0")
gi.require_version("GLib", "2.0")

from gi.repository import Gio, GLib

from voxflow.application import APPLICATION_ID, VoxFlowApplication
from voxflow.engine.recording_controller import RecordingController, RecordingStatus
from voxflow.engine.stt_engine import TranscriptionResult


class InspectableVoxFlowApplication(VoxFlowApplication):
    def __init__(
        self,
        controller: RecordingController | None = None,
        workflow: object | None = None,
    ) -> None:
        super().__init__(controller=controller, workflow=workflow)
        self.present_calls = 0

    def present_primary_window(self) -> None:
        self.present_calls += 1


class FakeCommandLine:
    def __init__(self, options: GLib.VariantDict) -> None:
        self._options = options

    def get_options_dict(self) -> GLib.VariantDict:
        return self._options


class FakeMainWindow:
    def __init__(self) -> None:
        self.present_calls = 0
        self.statuses: list[RecordingStatus] = []

    def present(self) -> None:
        self.present_calls += 1

    def set_recording_status(self, status: RecordingStatus) -> None:
        self.statuses.append(status)


class FakePopup:
    def __init__(self) -> None:
        self.present_calls = 0
        self.hide_calls = 0
        self.statuses: list[RecordingStatus] = []

    def present(self) -> None:
        self.present_calls += 1

    def hide(self) -> None:
        self.hide_calls += 1

    def set_recording_status(self, status: RecordingStatus) -> None:
        self.statuses.append(status)


class FakeWorkflow:
    def __init__(self) -> None:
        self.start_calls = 0
        self.stop_calls = 0
        self.cancel_calls = 0
        self.result = TranscriptionResult(text="hola mundo", language="es", duration_seconds=1.2)

    def start_recording(self) -> None:
        self.start_calls += 1

    def stop_recording(self, *, on_result, on_error) -> None:
        del on_error
        self.stop_calls += 1
        on_result(self.result)

    def cancel_recording(self) -> None:
        self.cancel_calls += 1


def build_options(*, toggle_record: bool = False) -> GLib.VariantDict:
    options = GLib.VariantDict.new(None)
    if toggle_record:
        options.insert_value("toggle-record", GLib.Variant.new_boolean(True))
    return options


def test_application_uses_single_instance_friendly_configuration() -> None:
    app = VoxFlowApplication()

    assert app.get_application_id() == APPLICATION_ID
    assert app.get_flags() & Gio.ApplicationFlags.HANDLES_COMMAND_LINE
    assert not app.get_flags() & Gio.ApplicationFlags.NON_UNIQUE


def test_handle_local_options_marks_pending_toggle_request() -> None:
    app = VoxFlowApplication()

    result = app.emit("handle-local-options", build_options(toggle_record=True))

    assert result == -1
    assert app.has_pending_toggle_request() is True


def test_command_line_toggle_uses_controller_without_forcing_real_window() -> None:
    controller = RecordingController()
    workflow = FakeWorkflow()
    app = InspectableVoxFlowApplication(controller=controller, workflow=workflow)

    exit_code = app.do_command_line(FakeCommandLine(build_options(toggle_record=True)))

    assert exit_code == 0
    assert app.present_calls == 1
    assert controller.is_recording is True
    assert app.has_pending_toggle_request() is False
    assert workflow.start_calls == 1


def test_cancel_recording_hides_existing_popup_and_resets_state() -> None:
    controller = RecordingController()
    workflow = FakeWorkflow()
    app = InspectableVoxFlowApplication(controller=controller, workflow=workflow)
    fake_main_window = FakeMainWindow()
    fake_popup = FakePopup()
    app._main_window = fake_main_window
    app._recording_popup = fake_popup

    start_status = app.toggle_record(origin="command-line")
    cancel_status = app.cancel_recording(origin="popup-cancel")

    assert start_status.is_recording is True
    assert cancel_status.is_recording is False
    assert controller.is_recording is False
    assert workflow.cancel_calls == 1
    assert fake_main_window.present_calls == 1
    assert fake_main_window.statuses == [start_status, cancel_status]
    assert fake_popup.present_calls == 1
    assert fake_popup.hide_calls == 1
    assert fake_popup.statuses == [start_status, cancel_status]
