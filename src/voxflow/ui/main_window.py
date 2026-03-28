from __future__ import annotations

import gi

gi.require_version("Adw", "1")
gi.require_version("Gtk", "4.0")

from gi.repository import Adw, Gtk, Gio, GLib

from ..engine.recording_controller import RecordingStatus
from ..data.history import TranscriptionEntry


class MainWindow(Adw.ApplicationWindow):
    """Primary application window matching the new design mockups."""

    def __init__(self, application: Adw.Application) -> None:
        super().__init__(application=application, title="VoxFlow")
        self._app = application
        self.set_default_size(1150, 720)
        self.add_css_class("voxflow-main-window")

        self._transcript_buffer = Gtk.TextBuffer()
        self._transcript_buffer.set_text("La transcripción actual o más reciente aparecerá aquí...")

        self._toast_overlay = Adw.ToastOverlay()
        
        self._stack = Gtk.Stack()
        self._stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self._stack.set_hexpand(True)
        self._stack.set_vexpand(True)

        split_view = Adw.OverlaySplitView()
        split_view.set_show_sidebar(True)
        split_view.set_sidebar_width_fraction(0.28)
        split_view.set_min_sidebar_width(260)
        split_view.set_max_sidebar_width(340)

        # Build Sidebar
        split_view.set_sidebar(self._build_sidebar())
        
        # Build Content Area
        content_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        header = Adw.HeaderBar()
        header.set_show_title(False)
        header.add_css_class("flat")
        content_box.append(header)
        content_box.append(self._stack)

        self._toast_overlay.set_child(content_box)
        split_view.set_content(self._toast_overlay)
        
        self.set_content(split_view)

        # Build Pages
        self._build_inicio_page()
        self._build_modelos_page()
        self._build_historial_page()
        self._build_avanzado_page()
        self._build_acerca_de_page()

    def _build_sidebar(self) -> Gtk.Widget:
        sidebar_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        sidebar_box.add_css_class("history-sidebar") 
        
        title_label = Gtk.Label(label="VoxFlow")
        title_label.add_css_class("title-1")
        title_label.set_margin_top(24)
        title_label.set_margin_bottom(24)
        title_label.set_margin_start(24)
        title_label.set_xalign(0.0)
        sidebar_box.append(title_label)

        self.sidebar_list = Gtk.ListBox()
        self.sidebar_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.sidebar_list.add_css_class("navigation-sidebar")
        self.sidebar_list.set_margin_start(16)
        self.sidebar_list.set_margin_end(16)
        self.sidebar_list.connect("row-activated", self._on_tab_switched)
        
        for name, page_id in [("Inicio", "inicio"), ("Modelos", "modelos"), 
                              ("Historial", "historial"), ("Avanzado", "avanzado"), 
                              ("Acerca de", "acercade")]:
            row = Gtk.ListBoxRow()
            lbl = Gtk.Label(label=name)
            lbl.set_xalign(0.0)
            lbl.set_margin_start(14)
            lbl.set_margin_top(12)
            lbl.set_margin_bottom(12)
            row.set_child(lbl)
            row._page_id = page_id
            self.sidebar_list.append(row)
            
        # Select first row by default
        self.sidebar_list.select_row(self.sidebar_list.get_row_at_index(0))

        sidebar_box.append(self.sidebar_list)
        
        # Spacer
        spacer = Gtk.Box(vexpand=True)
        sidebar_box.append(spacer)

        # Bottom left "Listo" status
        status_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        status_box.set_valign(Gtk.Align.END)
        status_box.set_margin_bottom(24)
        status_box.set_margin_start(24)
        
        self._status_dot = Gtk.Box()
        self._status_dot.set_size_request(8, 8)
        self._status_dot.set_valign(Gtk.Align.CENTER)
        self._status_dot.add_css_class("mic-badge") 
        
        self._status_label = Gtk.Label(label="Listo")
        self._status_label.add_css_class("dim-label")
        status_box.append(self._status_dot)
        status_box.append(self._status_label)
        sidebar_box.append(status_box)
        
        return sidebar_box

    def _on_tab_switched(self, listbox: Gtk.ListBox, row: Gtk.ListBoxRow) -> None:
        if hasattr(row, "_page_id"):
            self._stack.set_visible_child_name(row._page_id)

    def _build_inicio_page(self) -> None:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        box.set_margin_start(32)
        box.set_margin_end(32)
        box.set_margin_bottom(32)

        header = Gtk.Label(label="INICIO")
        header.add_css_class("caption-heading") # or dim-label
        header.set_xalign(0.0)
        box.append(header)

        model_label = Gtk.Label(label="Modelo en uso: Whisper Medium (Multilenguaje • Preciso • ~ 760 MB)")
        model_label.add_css_class("accent")
        model_label.set_xalign(0.0)
        box.append(model_label)

        sep1 = Gtk.Separator()
        box.append(sep1)

        tv = Gtk.TextView(buffer=self._transcript_buffer)
        tv.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        tv.set_hexpand(True)
        tv.set_vexpand(True)
        tv.set_margin_top(12)
        tv.set_margin_bottom(12)
        tv.set_margin_start(12)
        tv.set_margin_end(12)
        tv.set_editable(False)
        tv.add_css_class("transcript-view")
        
        scroller = Gtk.ScrolledWindow()
        scroller.set_child(tv)
        scroller.set_min_content_height(180)
        scroller.add_css_class("transcript-frame") # Using existing css
        scroller.add_css_class("frame")
        box.append(scroller)

        bottom_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        bottom_label = Gtk.Label(label="Este texto es temporal. Se borra tras iniciar nueva grabación.")
        bottom_label.add_css_class("dim-label")
        bottom_row.append(bottom_label)

        self._copy_button = Gtk.Button(label="Copiar texto")
        self._copy_button.connect("clicked", self._on_copy_clicked)
        spacer = Gtk.Box(hexpand=True)
        bottom_row.append(spacer)
        bottom_row.append(self._copy_button)
        box.append(bottom_row)

        pref_group = Adw.PreferencesGroup()
        box.append(pref_group)

        row_mic = Adw.ActionRow(title="Micrófono")
        
        try:
            import sounddevice as sd
            devices = sd.query_devices()
            self._mic_devices = [(None, "Sistema Predeterminado")]
            self._mic_devices.extend([(d['name'], d['name']) for d in devices if d['max_input_channels'] > 0])
            # Eliminar duplicados manteniendo orden
            seen = set()
            self._mic_devices = [x for x in self._mic_devices if not (x[1] in seen or seen.add(x[1]))][:15]
        except Exception:
            self._mic_devices = [(None, "Sistema Predeterminado")]
            
        mic_names = [name for _, name in self._mic_devices]
        self._drop_mic = Gtk.DropDown.new_from_strings(mic_names)
        self._drop_mic.set_valign(Gtk.Align.CENTER)
        self._drop_mic.connect("notify::selected-item", self._on_mic_changed)
        row_mic.add_suffix(self._drop_mic)
        pref_group.add(row_mic)

        row_lang = Adw.ActionRow(title="Forzar Idioma (Whisper)")
        self._language_options = [
            ("es", "Español"),
            ("auto", "Auto-detectar"),
            ("en", "Inglés"),
        ]
        lang_names = [name for _, name in self._language_options]
        self._drop_lang = Gtk.DropDown.new_from_strings(lang_names)
        self._drop_lang.set_valign(Gtk.Align.CENTER)
        self._drop_lang.connect("notify::selected-item", self._on_lang_changed)
        
        # Sincronizar estado inicial (español por defecto)
        curr_lang = getattr(self._app, 'current_language', 'es')
        for i, (code, _) in enumerate(self._language_options):
            if code == curr_lang or (curr_lang == 'auto' and code == 'auto'):
                self._drop_lang.set_selected(i)
                break

        row_lang.add_suffix(self._drop_lang)
        pref_group.add(row_lang)

        row_native = Adw.ActionRow(title="Dictado Nativo")
        sw_native = Gtk.Switch()
        sw_native.set_valign(Gtk.Align.CENTER)
        sw_native.set_active(True)
        row_native.add_suffix(sw_native)
        pref_group.add(row_native)

        # Updated row as requested!
        row_dictate = Adw.ActionRow(title="Atajo de Transcripción")
        self._record_button = Gtk.Button(label="Empezar a dictar")
        self._record_button.set_valign(Gtk.Align.CENTER)
        self._record_button.connect("clicked", self._on_record_clicked)
        row_dictate.add_suffix(self._record_button)
        pref_group.add(row_dictate)

        self._stack.add_named(box, "inicio")

    def _build_modelos_page(self) -> None:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        box.set_margin_start(32)
        box.set_margin_end(32)
        box.set_margin_bottom(32)

        header = Gtk.Label(label="MODELOS")
        header.add_css_class("caption-heading") # or dim-label
        header.set_xalign(0.0)
        box.append(header)

        group = Adw.PreferencesGroup()
        box.append(group)

        row1 = Adw.ActionRow(title="Modelos Disponibles")
        row1.set_title_lines(1)
        model_options = [
            "Whisper Medium (Multilenguaje • Preciso • ~ 760 MB)",
            "Whisper Base (Multilenguaje • Rápido • ~ 142 MB)",
            "Whisper Tiny (Multilenguaje • Muy Rápido • ~ 75 MB)"
        ]
        drop1 = Gtk.DropDown.new_from_strings(model_options)
        drop1.set_valign(Gtk.Align.CENTER)
        btn1 = Gtk.Button(label="Descargar / Usar")
        btn1.add_css_class("suggested-action")
        btn1.set_valign(Gtk.Align.CENTER)
        box1 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        box1.append(drop1)
        box1.append(btn1)
        row1.add_suffix(box1)
        group.add(row1)

        row2 = Adw.ActionRow(title="Modelo Activo")
        row2.set_title_lines(1)
        self._model_selector = Gtk.DropDown.new_from_strings(model_options)
        self._model_selector.set_valign(Gtk.Align.CENTER)
        self._model_selector.connect("notify::selected-item", self._on_model_changed)
        row2.add_suffix(self._model_selector)
        group.add(row2)

        row3 = Adw.ActionRow(title="Almacenamiento Local")
        btn3 = Gtk.Button(label="Eliminar modelo de la PC")
        btn3.add_css_class("destructive-action")
        btn3.set_valign(Gtk.Align.CENTER)
        row3.add_suffix(btn3)
        group.add(row3)

        self._stack.add_named(box, "modelos")

    def _build_historial_page(self) -> None:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        box.set_margin_start(32)
        box.set_margin_end(32)
        box.set_margin_bottom(32)

        header = Gtk.Label(label="HISTORIAL")
        header.add_css_class("caption-heading")
        header.set_xalign(0.0)
        box.append(header)

        self._history_list = Gtk.ListBox()
        self._history_list.add_css_class("content")
        self._history_list.connect("row-activated", self._on_history_row_activated)

        scroller = Gtk.ScrolledWindow()
        scroller.set_child(self._history_list)
        scroller.set_vexpand(True)
        scroller.set_hexpand(True)
        scroller.add_css_class("frame")
        box.append(scroller)

        b_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        btn_clear = Gtk.Button(label="Borrar historial")
        btn_clear.add_css_class("suggested-action") 
        btn_clear.set_halign(Gtk.Align.START)

        self._export_button = Gtk.Button(label="Exportar texto")
        self._export_button.add_css_class("suggested-action")
        self._export_button.set_halign(Gtk.Align.END)
        self._export_button.connect("clicked", self._on_export_clicked)
        
        b_box.append(btn_clear)
        b_box.append(Gtk.Box(hexpand=True))
        b_box.append(self._export_button)

        box.append(b_box)
        
        # Copy footer version
        footer = Gtk.Label(label="© 2026 VoxFlow. Todos los derechos reservados. • v0.1.0")
        footer.add_css_class("dim-label")
        footer.set_margin_top(12)
        footer.set_xalign(1.0)
        box.append(footer)

        self._stack.add_named(box, "historial")

    def _build_avanzado_page(self) -> None:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        box.set_margin_start(32)
        box.set_margin_end(32)
        box.set_margin_bottom(32)
        
        header = Gtk.Label(label="AVANZADO")
        header.add_css_class("caption-heading")
        header.set_xalign(0.0)
        box.append(header)

        group = Adw.PreferencesGroup()
        row = Adw.ActionRow(title="Iniciar con la sesión")
        sw = Gtk.Switch()
        sw.set_valign(Gtk.Align.CENTER)
        row.add_suffix(sw)
        group.add(row)
        box.append(group)

        footer = Gtk.Label(label="© 2026 VoxFlow. Todos los derechos reservados. • v0.1.0")
        footer.add_css_class("dim-label")
        footer.set_vexpand(True)
        footer.set_valign(Gtk.Align.END)
        footer.set_xalign(1.0)
        box.append(footer)

        self._stack.add_named(box, "avanzado")

    def _build_acerca_de_page(self) -> None:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        box.set_margin_start(32)
        box.set_margin_end(32)
        box.set_margin_bottom(32)
        
        header = Gtk.Label(label="ACERCA DE")
        header.add_css_class("caption-heading")
        header.set_xalign(0.0)
        box.append(header)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        lab1 = Gtk.Label(label="VoxFlow\nVersión 0.1.0")
        lab1.set_xalign(0.0)
        lab2 = Gtk.Label(label="Diseñado con mentalidad local y alta estética.")
        lab2.set_xalign(0.0)
        vbox.append(lab1)
        vbox.append(lab2)
        box.append(vbox)

        footer = Gtk.Label(label="© 2026 VoxFlow. Todos los derechos reservados. • v0.1.0")
        footer.add_css_class("dim-label")
        footer.set_vexpand(True)
        footer.set_valign(Gtk.Align.END)
        footer.set_xalign(1.0)
        box.append(footer)

        self._stack.add_named(box, "acercade")

    def set_recording_status(self, status: RecordingStatus) -> None:
        state_label = "Grabando" if status.is_recording else "Listo"
        self._status_label.set_label(f"{state_label}")
        if status.is_recording:
            self._record_button.set_label("Detener Grabación")
            self._record_button.remove_css_class("suggested-action")
            self._record_button.add_css_class("destructive-action")
            self._status_dot.add_css_class("recording-badge")
        else:
            self._record_button.set_label("Empezar a dictar")
            self._record_button.remove_css_class("destructive-action")
            self._record_button.add_css_class("suggested-action")
            self._status_dot.remove_css_class("recording-badge")

    def set_status_message(self, message: str) -> None:
        self._status_label.set_label(message)

    def set_transcript(self, transcript: str) -> None:
        self._transcript_buffer.set_text(transcript)

    def update_history(self, entries: list[TranscriptionEntry]) -> None:
        while (child := self._history_list.get_first_child()) is not None:
            self._history_list.remove(child)
        
        if not entries:
            row = Gtk.ListBoxRow()
            row.set_child(Gtk.Label(label="Historial vacío", xalign=0.0, margin_top=8, margin_bottom=8, margin_start=8))
            row.set_sensitive(False)
            self._history_list.append(row)
            return
            
        for entry in entries:
            row = Gtk.ListBoxRow()
            row._transcript_content = entry.content
            
            hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            vbox.set_hexpand(True)
            vbox.set_margin_top(8)
            vbox.set_margin_bottom(8)
            vbox.set_margin_start(8)
            
            date_label = Gtk.Label(label=entry.timestamp.strftime("%Y-%m-%d %H:%M"), xalign=0.0)
            date_label.add_css_class("dim-label")
            
            excerpt = entry.content[:30] + "..." if len(entry.content) > 30 else entry.content
            content_label = Gtk.Label(label=excerpt, xalign=0.0)
            
            vbox.append(date_label)
            vbox.append(content_label)
            
            del_button = Gtk.Button(icon_name="user-trash-symbolic")
            del_button.add_css_class("flat")
            del_button.set_valign(Gtk.Align.CENTER)
            del_button.set_margin_end(8)
            del_button.connect("clicked", lambda btn, eid=entry.id: self._on_delete_history_clicked(eid))
            
            hbox.append(vbox)
            hbox.append(del_button)
            
            row.set_child(hbox)
            self._history_list.append(row)

    def _on_model_changed(self, dropdown: Gtk.DropDown, _pspec: object) -> None:
        selected_item = dropdown.get_selected_item()
        if selected_item:
            model_name = selected_item.get_string()
            if hasattr(self._app, 'set_stt_model'):
                self._app.set_stt_model(model_name)
            self._toast_overlay.add_toast(Adw.Toast.new(f"Modelo cambiado a: {model_name}"))

    def _on_record_clicked(self, button: Gtk.Button) -> None:
        if hasattr(self._app, 'toggle_record'):
            self._app.toggle_record(origin="main-window-btn")

    def _on_copy_clicked(self, button: Gtk.Button) -> None:
        text = self._transcript_buffer.get_text(
            self._transcript_buffer.get_start_iter(),
            self._transcript_buffer.get_end_iter(),
            False
        )
        self.get_clipboard().set(text)
        self._toast_overlay.add_toast(Adw.Toast.new("Texto copiado al portapapeles"))

    def _on_export_clicked(self, button: Gtk.Button) -> None:
        dialog = Gtk.FileDialog()
        dialog.set_title("Exportar transcripción")
        dialog.set_initial_name("transcripcion.txt")
        dialog.save(self, None, self._on_export_dialog_finish)

    def _on_export_dialog_finish(self, dialog: Gtk.FileDialog, result: gi.repository.Gio.AsyncResult) -> None:
        try:
            file = dialog.save_finish(result)
            if file:
                text = self._transcript_buffer.get_text(
                    self._transcript_buffer.get_start_iter(),
                    self._transcript_buffer.get_end_iter(),
                    False
                )
                from gi.repository import Gio
                file.replace_contents(
                    text.encode('utf-8'),
                    None,
                    False,
                    Gio.FileCreateFlags.NONE,
                    None
                )
                self._toast_overlay.add_toast(Adw.Toast.new("Archivo exportado exitosamente"))
        except gi.repository.GLib.Error as e:
            self._toast_overlay.add_toast(Adw.Toast.new(f"Error exportando: {e.message}"))

    def _on_history_row_activated(self, listbox: Gtk.ListBox, row: Gtk.ListBoxRow) -> None:
        if hasattr(row, "_transcript_content"):
            self.set_transcript(row._transcript_content)

    def _on_delete_history_clicked(self, entry_id: int) -> None:
        if hasattr(self._app, 'delete_history_entry'):
            self._app.delete_history_entry(entry_id)
            self._toast_overlay.add_toast(Adw.Toast.new("Conversación eliminada del historial"))

    def _on_mic_changed(self, dropdown: Gtk.DropDown, _pspec: object) -> None:
        selected_index = dropdown.get_selected()
        if hasattr(self, "_mic_devices") and 0 <= selected_index < len(self._mic_devices):
            device_id, _ = self._mic_devices[selected_index]
            if hasattr(self._app, 'set_input_device'):
                self._app.set_input_device(device_id)

    def _on_lang_changed(self, dropdown: Gtk.DropDown, _pspec: object) -> None:
        selected_index = dropdown.get_selected()
        if hasattr(self, "_language_options") and 0 <= selected_index < len(self._language_options):
            lang_code, _ = self._language_options[selected_index]
            if hasattr(self._app, 'set_stt_language'):
                self._app.set_stt_language(lang_code)
