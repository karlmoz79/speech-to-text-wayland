from __future__ import annotations

import gi
import json
from pathlib import Path

gi.require_version("Adw", "1")
gi.require_version("Gtk", "4.0")

from gi.repository import Adw, Gio, GLib

from .engine.recording_controller import RecordingController, RecordingStatus
from .engine.stt_engine import TranscriptionResult
from .engine.transcription_workflow import TranscriptionWorkflow
from .data.history import HistoryManager
from .ui.main_window import MainWindow
from .ui.recording_popup import RecordingPopup
from .ui.styles import apply_stylesheet

APPLICATION_ID = "com.voxflow.App"
TOGGLE_RECORD_OPTION = "toggle-record"


class VoxFlowApplication(Adw.Application):
    """Primary GTK application for the VoxFlow desktop client."""

    def __init__(
        self,
        controller: RecordingController | None = None,
        workflow: TranscriptionWorkflow | None = None,
    ) -> None:
        super().__init__(
            application_id=APPLICATION_ID,
            flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE,
        )
        self._controller = controller or RecordingController()
        self._workflow = workflow or TranscriptionWorkflow()
        self._controller.add_listener(self._sync_recording_state)
        self._history_manager = HistoryManager()
        self._main_window: MainWindow | None = None
        self._recording_popup: RecordingPopup | None = None
        self._pending_toggle_request = False
        self._styles_applied = False

        config_dir = Path(GLib.get_user_config_dir()) / "voxflow"
        config_dir.mkdir(parents=True, exist_ok=True)
        self._settings_path = config_dir / "settings.json"
        self._current_model = "tiny"
        self._current_language = "es"
        self._current_device = None
        self._load_settings()

        self.add_main_option(
            TOGGLE_RECORD_OPTION,
            ord("t"),
            GLib.OptionFlags.NONE,
            GLib.OptionArg.NONE,
            "Toggle the recording workflow.",
            None,
        )
        self.connect("handle-local-options", self._on_handle_local_options)
        self.connect("startup", self._on_startup)

    def _on_startup(self, app: Gio.Application) -> None:
        self._apply_stylesheet()

    def do_activate(self) -> None:
        self._apply_stylesheet()
        window = self._ensure_main_window()
        window.update_history(self._history_manager.get_recent_entries())
        window.present()

    def do_command_line(self, command_line: Gio.ApplicationCommandLine) -> int:
        options = command_line.get_options_dict()
        self.present_primary_window()
        if self._consume_toggle_request(options):
            self.toggle_record(origin="command-line")
        return 0

    @property
    def current_model(self) -> str:
        return self._current_model

    def set_stt_model(self, model_name: str) -> None:
        self._current_model = model_name
        self._workflow.set_engine_model(model_name)
        self._save_settings()

    @property
    def current_language(self) -> str:
        return self._current_language

    def set_stt_language(self, language: str | None) -> None:
        self._current_language = language or "auto"
        self._workflow.set_language(language)
        self._save_settings()

    @property
    def current_device(self) -> str | int | None:
        return self._current_device

    def set_input_device(self, device: str | int | None) -> None:
        self._current_device = device
        self._workflow.set_input_device(device)
        self._save_settings()

    def delete_history_entry(self, entry_id: int) -> None:
        self._history_manager.delete_entry(entry_id)
        if self._main_window:
            self._main_window.update_history(self._history_manager.get_recent_entries())

    def _load_settings(self) -> None:
        try:
            if self._settings_path.exists():
                with open(self._settings_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self._current_model = data.get("model", "tiny")
                    self._current_language = data.get("language", "es")
                    self._current_device = data.get("device")
            
            self._workflow.set_engine_model(self._current_model)
            self._workflow.set_language(None if self._current_language == "auto" else self._current_language)
            self._workflow.set_input_device(self._current_device)
        except Exception as e:
            print(f"Warning: Could not load settings: {e}")

    def _save_settings(self) -> None:
        try:
            with open(self._settings_path, "w", encoding="utf-8") as f:
                json.dump({
                    "model": self._current_model,
                    "language": self._current_language,
                    "device": self._current_device
                }, f)
        except Exception as e:
            print(f"Warning: Could not save settings: {e}")


    def present_primary_window(self) -> None:
        """Present the application's primary window.

        Extracted for tests so command-line behaviour can be verified without
        opening a real GTK window.
        """
        self.activate()

    def toggle_record(self, *, origin: str) -> RecordingStatus:
        """Flip the current recording state and update every visible surface."""
        if self._controller.is_recording:
            return self.stop_recording(origin=origin)
        return self.start_recording(origin=origin)

    def start_recording(self, *, origin: str) -> RecordingStatus:
        """Start microphone capture and reflect the new UI state."""
        try:
            self._workflow.start_recording()
        except Exception as exc:
            self._handle_pipeline_error(exc)
            return RecordingStatus(is_recording=False, origin=origin)

        status = self._controller.start(origin=origin)
        print("Iniciando grabacion...")
        return status

    def stop_recording(self, *, origin: str) -> RecordingStatus:
        """Stop recording explicitly from a UI action."""
        status = self._controller.stop(origin=origin)
        if self._main_window is not None:
            self._main_window.set_status_message("Estado: Transcribiendo audio...")
        self._workflow.stop_recording(
            on_result=self._queue_transcription_result,
            on_error=self._queue_pipeline_error,
        )
        print("Deteniendo grabacion...")
        return status

    def cancel_recording(self, *, origin: str) -> RecordingStatus:
        """Cancel the active recording and dismiss transient UI."""
        self._workflow.cancel_recording()
        status = self._controller.cancel(origin=origin)
        print("Grabacion cancelada.")
        return status

    def has_pending_toggle_request(self) -> bool:
        """Expose pending local options for focused infrastructure tests."""
        return self._pending_toggle_request

    def _consume_toggle_request(self, options: GLib.VariantDict | None) -> bool:
        should_toggle = self._pending_toggle_request or self._options_request_toggle(options)
        self._pending_toggle_request = False
        return should_toggle

    def _ensure_main_window(self) -> MainWindow:
        if self._main_window is None:
            self._main_window = MainWindow(application=self)
        return self._main_window

    def _ensure_recording_popup(self) -> RecordingPopup:
        if self._recording_popup is None:
            self._recording_popup = RecordingPopup(
                application=self,
                on_stop=lambda: self.stop_recording(origin="popup-stop"),
                on_cancel=lambda: self.cancel_recording(origin="popup-cancel"),
            )
        return self._recording_popup

    def _sync_recording_state(self, status: RecordingStatus) -> None:
        if self._main_window is not None:
            self._main_window.set_recording_status(status)
            if status.is_recording:
                self._main_window.present()

        if status.is_recording:
            if self._main_window is None:
                return
            popup = self._ensure_recording_popup()
            popup.set_recording_status(status)
            popup.present()
            return

        if self._recording_popup is not None:
            self._recording_popup.set_recording_status(status)
            self._recording_popup.hide()

    def _on_handle_local_options(self, _app: Gio.Application, options: GLib.VariantDict) -> int:
        self._pending_toggle_request = self._options_request_toggle(options)
        return -1

    def _apply_stylesheet(self) -> None:
        if self._styles_applied:
            return
        self._styles_applied = apply_stylesheet()

    def _queue_transcription_result(self, result: TranscriptionResult) -> None:
        GLib.idle_add(self._apply_transcription_result, result)

    def _apply_transcription_result(self, result: TranscriptionResult) -> bool:
        transcript = result.text or "No se detecto texto en el audio grabado."
        
        if result.text and result.text.strip():
            self._history_manager.add_entry(result.text.strip())
            
        window = self._ensure_main_window()
        window.set_transcript(transcript)
        window.update_history(self._history_manager.get_recent_entries())
        language = result.language or "desconocido"
        window.set_status_message(
            f"Transcripcion lista en {language}. Duracion aproximada: {result.duration_seconds:.1f}s."
        )
        return False

    def _queue_pipeline_error(self, error: Exception) -> None:
        GLib.idle_add(self._apply_pipeline_error, str(error))

    def _handle_pipeline_error(self, error: Exception) -> None:
        self._apply_pipeline_error(str(error))

    def _apply_pipeline_error(self, message: str) -> bool:
        window = self._ensure_main_window()
        window.set_status_message(f"Error: {message}")
        return False

    @staticmethod
    def _options_request_toggle(options: GLib.VariantDict | None) -> bool:
        if options is None:
            return False
        return options.contains(TOGGLE_RECORD_OPTION)
