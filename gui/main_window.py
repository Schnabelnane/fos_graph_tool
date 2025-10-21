"""
Haupt-Fenster - orchestriert alle GUI-Komponenten.
"""
import dearpygui.dearpygui as dpg
from pathlib import Path
from datetime import datetime
from data_manager import GraphDataManager
from utils.export import ExportManager
from utils.session import SessionManager
from .callbacks import CallbackHandler
from .file_selector import FileSelectorView
from .plot_view import PlotView
from config import (
    WINDOW_WIDTH, WINDOW_HEIGHT,
    DEFAULT_DATA_PATH, DEFAULT_SAMPLE
)


class FOSMainWindow:
    """Haupt-Fenster der Anwendung."""

    def __init__(self):
        # Data Layer
        self.data_manager = GraphDataManager()
        self.export_manager = ExportManager()
        self.session_manager = SessionManager()

        # State
        self.current_sample = DEFAULT_SAMPLE
        self._selected_file = None
        self._selected_folder = None
        self.last_import_folder = None  # NEU: Tracking für Export-Zielordner

        # GUI Components (werden in build() initialisiert)
        self.callbacks = None
        self.file_selector = None
        self.plot_view = None


    def build(self):
        """Erstellt komplettes GUI."""
        # DearPyGUI Context
        dpg.create_context()
        # → Light-Theme: weißer Hintergrund, schwarze Schrift
        with dpg.theme() as light_theme:
            with dpg.theme_component(dpg.mvAll):

                # Hintergrundfarbe aller Fenster
                dpg.add_theme_color(dpg.mvThemeCol_WindowBg, (255, 255, 255, 255))
                # Hintergrund aller Widgets
                dpg.add_theme_color(dpg.mvThemeCol_FrameBg, (245, 245, 245, 255))
                dpg.add_theme_color(dpg.mvThemeCol_Header, (230, 230, 230, 255))
                # Textfarbe
                dpg.add_theme_color(dpg.mvThemeCol_Text, (0, 0, 0, 255))
                dpg.add_theme_color(dpg.mvThemeCol_Button, (255, 255, 255, 255))
                dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (220, 220, 220, 255))
                dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (200, 200, 200, 255))
                # "Ref:" Textfarbe (gelblicher Ton)
                dpg.add_theme_color(dpg.mvThemeCol_TextDisabled, (180, 150, 0, 255))
                # Buttons leicht grau wie Textfelder
                dpg.add_theme_color(dpg.mvThemeCol_Button, (245, 245, 245, 255))
                dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (235, 235, 235, 255))
                dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (225, 225, 225, 255))
                # FileDialog Hintergrund & Textfarbe
                dpg.add_theme_color(dpg.mvThemeCol_PopupBg, (245, 245, 245, 255))
                dpg.add_theme_color(dpg.mvThemeCol_Text, (0, 0, 0, 255))
                dpg.add_theme_color(dpg.mvThemeCol_Header, (230, 230, 230, 255))

                # ─── Legenden-Hintergrund & Rahmen ─────────────────────────────
                # Legende ist intern ein Popup → PopupBg liefert den Hintergrund
                dpg.add_theme_color(dpg.mvThemeCol_PopupBg, (255, 255, 255, 200))
                # Rahmen für Legende (Border)
                dpg.add_theme_color(dpg.mvThemeCol_Border, (0, 0, 0, 255))
                # ────────────────────────────────────────────────────────────────

                # „Ref:“-Farbe
                dpg.add_theme_color(dpg.mvThemeCol_TextDisabled, (180, 150, 0, 255))

                # Buttons hellgrau
                dpg.add_theme_color(dpg.mvThemeCol_Button, (245, 245, 245, 255))
                dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (235, 235, 235, 255))
                dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (225, 225, 225, 255))

                # FileDialog Hintergrund & Text (Popup)
                dpg.add_theme_color(dpg.mvThemeCol_PopupBg, (245, 245, 245, 255))
                dpg.add_theme_color(dpg.mvThemeCol_Text, (0, 0, 0, 255))

                # ── „Ref:“ Orange/Rot statt Gelb ─────────────────────────────
                # Disabled-Text (z. B. Ref:) auf Orange/Rot
                dpg.add_theme_color(dpg.mvThemeCol_TextDisabled, (204, 85, 0, 255))

                # ── Datei-Dialog hell gestalten ───────────────────────────────
                # Popup (Dialog) Hintergrund hell
                dpg.add_theme_color(dpg.mvThemeCol_PopupBg, (255, 255, 255, 255))
                # Dialog-Fenster selbst
                dpg.add_theme_color(dpg.mvThemeCol_WindowBg, (255, 255, 255, 255))
                # Liste (TableRow) hell
                dpg.add_theme_color(dpg.mvThemeCol_TableRowBg, (245, 245, 245, 255))
                dpg.add_theme_color(dpg.mvThemeCol_TableRowBgAlt, (240, 240, 240, 255))
                # Tabellen-Header hell
                dpg.add_theme_color(dpg.mvThemeCol_Header, (230, 230, 230, 255))
                dpg.add_theme_color(dpg.mvThemeCol_HeaderHovered, (220, 220, 220, 255))
                dpg.add_theme_color(dpg.mvThemeCol_HeaderActive, (200, 200, 200, 255))

                # ── Dialog-Text Orange/Rot ─────────────────────────────────
                # Alle Texte im Dialog (Popup) schwarz ersetzen:
                dpg.add_theme_color(dpg.mvThemeCol_Text, (0, 0, 0, 255))
                # Für spezielle Dialog-Texte (z. B. FileName Prompt) Orange/Rot:
                dpg.add_theme_color(dpg.mvThemeCol_TextSelectedBg, (204, 85, 0, 255))

        dpg.bind_theme(light_theme)

        # Callback-Handler initialisieren
        self.callbacks = CallbackHandler(self)

        # File Dialog (global, wird von mehreren Views genutzt)
        self._create_file_dialog()

        # NEU: Session-Auswahl-Dialog
        self._create_session_dialog()

        # Main Window
        with dpg.window(
                label='FOS Graph Analysis Tool',
                tag='main_window',
                width=WINDOW_WIDTH,
                height=WINDOW_HEIGHT
        ):
            with dpg.tab_bar(tag='main_tab_bar'):
                # Tab 1: File Selection
                self.file_selector = FileSelectorView(self)
                self.file_selector.build('main_tab_bar')

                # Tab 2: Plot View
                self.plot_view = PlotView(self)
                self.plot_view.build('main_tab_bar')

        # Viewport
        dpg.create_viewport(
            title='FOS Graph Analysis Tool',
            width=WINDOW_WIDTH,
            height=WINDOW_HEIGHT
        )
        dpg.setup_dearpygui()
        dpg.show_viewport()
        dpg.set_primary_window('main_window', True)


    def _create_file_dialog(self):
        """Erstellt File-Dialog für CSV-Auswahl."""
        with dpg.file_dialog(
                directory_selector=False,  # GEÄNDERT: Datei-Auswahl statt Ordner
                show=False,
                callback=self.callbacks.on_file_dialog_callback,
                tag='file_dialog',
                width=800,
                height=500,
                default_path=str(DEFAULT_DATA_PATH)
        ):
            # Standard: Nur CSV
            dpg.add_file_extension(".csv", color=(204,  85,   0, 255), custom_text="[CSV]")
            # Optional: Alle Dateien anzeigen
            dpg.add_file_extension(".*", color=(200, 200, 200, 255), custom_text="[Alle Dateien]")

            # dpg.add_file_extension(".*", color=(150, 255, 150, 255))
            # dpg.add_file_extension("Source files (*.csv){.csv}", color=(0, 255, 255, 255))
            # dpg.add_file_extension(".csv", color=(255, 255, 0, 255),custom_text="[Referenz-Datei]")


    def _create_session_dialog(self):
        """
        Erstellt Popup-Dialog zur Auswahl gespeicherter Sessions.
        Zeigt Liste aller .json-Dateien im sessions/-Ordner.
        """
        with dpg.window(
                label='Session laden',
                tag='session_dialog',
                modal=True,
                show=False,
                width=600,
                height=400,
                pos=(500, 250)
        ):
            dpg.add_text('Verfügbare Sessions (Doppelklick zum Laden):')
            dpg.add_separator()

            # Liste der Sessions (wird dynamisch gefüllt)
            with dpg.table(
                    header_row=True,
                    resizable=True,
                    policy=dpg.mvTable_SizingStretchProp,
                    borders_innerH=True,
                    borders_outerH=True,
                    borders_innerV=True,
                    borders_outerV=True,
                    tag='session_table'
            ):
                dpg.add_table_column(label='Dateiname', width_fixed=False)
                dpg.add_table_column(label='Datum', width_fixed=False)

            dpg.add_separator()

            # Buttons unten
            with dpg.group(horizontal=True):
                dpg.add_button(
                    label='Abbrechen',
                    callback=lambda: dpg.hide_item('session_dialog'),
                    width=100
                )
                dpg.add_button(
                    label='Aktualisieren',
                    callback=self.callbacks.on_refresh_sessions,
                    width=100
                )


    def run(self):
        """Startet Event-Loop."""
        dpg.start_dearpygui()
        dpg.destroy_context()

    def get_current_state(self) -> dict:
        state = {
            'version': '1.0',
            'timestamp': datetime.now().isoformat(),
            'current_sample': self.current_sample,
            # NEU: Export-Ordner mit sichern
            'last_import_folder': str(self.last_import_folder) if self.last_import_folder else None,
            'graphs': {},
            'filter_settings': {},
            'visibility': {}
        }

        # Geladene Graphen
        for graph_id in range(1, 4):
            graph = self.data_manager.get_graph(graph_id)
            if graph and graph.is_loaded:
                state['graphs'][graph_id] = {
                    'folder_path': str(graph.folder_path),
                    'name': graph.name
                }

        # Filter-Einstellungen
        filter_tags = [
            'mean_of_samples', 'samples_for_mean',
            'gausi_of_x', 'gausi_window', 'gausi_std',
            'savgol_of_x', 'savgol_window', 'savgol_poly',
            'remove_iqr', 'iqr_factor',
            'remove_zscore', 'zscore_thresh'
        ]
        for tag in filter_tags:
            if dpg.does_item_exist(tag):
                state['filter_settings'][tag] = dpg.get_value(tag)

        # Sichtbarkeit
        from config import CURVE_TYPES
        for graph_id in range(1, 4):
            for curve in CURVE_TYPES:
                tag = f'{curve}_{graph_id}'
                if dpg.does_item_exist(tag):
                    state['visibility'][tag] = dpg.get_value(tag)

        return state


    def restore_state(self, state: dict):
        # 1) Sample
        if 'current_sample' in state:
            self.current_sample = state['current_sample']
            if dpg.does_item_exist('sample_input_main'):
                dpg.set_value('sample_input_main', self.current_sample)

        # 2) Export-Ordner wiederherstellen
        folder = state.get('last_import_folder')
        if folder:
            self.last_import_folder = Path(folder)
        else:
            self.last_import_folder = None

        # 3) Graphen
        if 'graphs' in state:
            for graph_id_str, graph_info in state['graphs'].items():
                graph_id = int(graph_id_str)
                folder_path = Path(graph_info['folder_path'])
                if folder_path.exists():
                    success, msg = self.data_manager.load_graph(graph_id, folder_path)
                    if success:
                        graph = self.data_manager.get_graph(graph_id)
                        dpg.set_value(f'name_{graph_id}', graph.name)
                        dpg.set_value(f'text_selected_file_{graph_id}', graph.name)
                        self.callbacks._create_line_series_for_graph(graph_id)

        # 4) Filter-Einstellungen
        if 'filter_settings' in state:
            for tag, value in state['filter_settings'].items():
                if dpg.does_item_exist(tag):
                    dpg.set_value(tag, value)

        # 5) Sichtbarkeit
        if 'visibility' in state:
            for tag, is_visible in state['visibility'].items():
                if dpg.does_item_exist(tag):
                    dpg.set_value(tag, is_visible)
                    self.callbacks.on_checkbox_curve(tag, is_visible)

        # 6) Plot aktualisieren
        self.callbacks.update_plot(self.current_sample)
        print("State wiederhergestellt")
