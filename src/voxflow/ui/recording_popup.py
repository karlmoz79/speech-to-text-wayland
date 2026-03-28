from __future__ import annotations

from collections.abc import Callable

import gi

gi.require_version("Adw", "1")
gi.require_version("Gtk", "4.0")

from gi.repository import Adw, Gtk

from ..engine.recording_controller import RecordingStatus


class RecordingPopup(Adw.Window):
    """Lightweight floating window used as the future recording overlay."""

    def __init__(
        self,
        application: Adw.Application,
        on_stop: Callable[[], object],
        on_cancel: Callable[[], object],
    ) -> None:
        super().__init__(application=application, title="Grabacion")
        self.set_default_size(320, 140)
        self.set_resizable(False)
        self.set_deletable(False)
        self.set_hide_on_close(True)
        self.set_modal(False)
        self.set_decorated(False)
        self.add_css_class("recording-popup-window")

        self._status_badge = Gtk.Label(label="EN ESPERA")
        self._status_badge.add_css_class("recording-badge")
        self._status_badge.set_xalign(0.0)

        self._headline_label = Gtk.Label(label="Grabacion inactiva")
        self._headline_label.add_css_class("recording-headline")
        self._headline_label.set_xalign(0.0)

        self._detail_label = Gtk.Label(
            label="Usa el atajo global para iniciar el dictado cuando quieras."
        )
        self._detail_label.add_css_class("recording-detail")
        self._detail_label.set_xalign(0.0)
        self._detail_label.set_wrap(True)

        self._spinner = Gtk.Spinner(spinning=True)
        self._spinner.add_css_class("recording-spinner")

        stop_button = Gtk.Button(label="Detener")
        stop_button.add_css_class("recording-primary")
        stop_button.connect("clicked", lambda *_args: on_stop())

        cancel_button = Gtk.Button(label="Cancelar")
        cancel_button.add_css_class("recording-secondary")
        cancel_button.connect("clicked", lambda *_args: on_cancel())

        hero_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        hero_row.append(self._build_microphone_badge())

        headline_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        headline_box.append(self._status_badge)
        headline_box.append(self._headline_label)
        headline_box.append(self._detail_label)
        hero_row.append(headline_box)

        activity_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        activity_row.append(self._spinner)
        activity_row.append(self._build_waveform())

        button_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        button_row.append(cancel_button)
        button_row.append(stop_button)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        content.set_margin_top(18)
        content.set_margin_bottom(18)
        content.set_margin_start(18)
        content.set_margin_end(18)
        content.add_css_class("recording-popup-card")
        content.append(hero_row)
        content.append(activity_row)
        content.append(button_row)

        clamp = Adw.Clamp()
        clamp.set_child(content)
        backdrop = Gtk.Box()
        backdrop.add_css_class("recording-popup-backdrop")
        backdrop.append(clamp)
        self.set_content(backdrop)

    def set_recording_status(self, status: RecordingStatus) -> None:
        if status.is_recording:
            self._status_badge.set_label("GRABANDO")
            self._headline_label.set_label("Capturando tu voz")
            self._detail_label.set_label(
                f"VoxFlow esta escuchando. Origen de activacion: {status.origin}."
            )
            self._spinner.start()
            return

        self._status_badge.set_label("DETENIDO")
        self._headline_label.set_label("Grabacion pausada")
        self._detail_label.set_label(
            f"La sesion se cerro correctamente desde {status.origin}."
        )
        self._spinner.stop()

    def _build_microphone_badge(self) -> Gtk.Widget:
        badge = Gtk.Box()
        badge.add_css_class("mic-badge")
        badge.set_halign(Gtk.Align.CENTER)
        badge.set_valign(Gtk.Align.CENTER)

        icon = Gtk.Image.new_from_icon_name("audio-input-microphone-symbolic")
        icon.set_pixel_size(28)
        badge.append(icon)
        return badge

    def _build_waveform(self) -> Gtk.Widget:
        wave_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        for css_class in [
            "wave-short",
            "wave-medium",
            "wave-tall",
            "wave-medium",
            "wave-short",
        ]:
            bar = Gtk.Box()
            bar.add_css_class("wave-bar")
            bar.add_css_class(css_class)
            bar.set_valign(Gtk.Align.CENTER)
            wave_row.append(bar)
        return wave_row
