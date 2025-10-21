"""
File-Selection Tab - Import von Daten-Ordnern.
"""
import dearpygui.dearpygui as dpg
from typing import TYPE_CHECKING
from config import BUTTON_WIDTH, COLOR_WARNING, COLOR_REF

if TYPE_CHECKING:
    from .main_window import FOSMainWindow


class FileSelectorView:
    """File-Selection UI."""

    def __init__(self, parent_window: 'FOSMainWindow'):
        self.window = parent_window
        self.callbacks = parent_window.callbacks

    def build(self, parent_tag: str):
        """Erstellt File-Selection Tab."""
        with dpg.tab(label='Dateien auswählen', parent=parent_tag):
            with dpg.group(horizontal=True):
                for graph_id in range(1, 4):
                    self._build_file_selector(graph_id)

    def _build_file_selector(self, graph_id: int):
        """Erstellt File-Selector für einen Graph."""
        with dpg.group(horizontal=False):
            # Select Button
            dpg.add_button(
                label=f'CSV-Datei wählen (Graph {graph_id})',
                callback=lambda: dpg.show_item('file_dialog'),
                width=BUTTON_WIDTH
            )
            with dpg.tooltip(dpg.last_item()):
                dpg.add_text(
                    "Wähle Referenz-CSV (Deformations-Datei)\n"
                    "aus Ordner mit:\n"
                    "- spec01/02.csv\n"
                    "- inn01/02.csv\n"
                    "- out01/02.csv"
                )

            # Selected File Display
            dpg.add_text(
                'Keine Datei gewählt',
                color=COLOR_WARNING,
                tag=f'text_selected_file_{graph_id}'
            )

            # Import Button - WICHTIG: Label muss mit _N enden
            dpg.add_button(
                label=f'Daten importieren_{graph_id}',
                callback=self.callbacks.on_import_file,
                width=BUTTON_WIDTH
            )

            # Status Display
            dpg.add_text(
                'Bereit',
                color=COLOR_WARNING,
                tag=f'text_import_file_{graph_id}'
            )
