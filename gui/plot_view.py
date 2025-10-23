"""
Plot-View Tab - Hauptansicht mit Graph-Vergleich.
"""
import dearpygui.dearpygui as dpg
from typing import TYPE_CHECKING
from config import (
    PLOT_WIDTH, PLOT_HEIGHT, BUTTON_WIDTH, BUTTON_WIDTH_60, INPUT_WIDTH,
    CURVE_TYPES, DEFAULT_SAMPLE, AXIS_PRESETS,
    GAUSS_WINDOW_DEFAULT, GAUSS_STD_DEFAULT,
    SAVGOL_WINDOW_DEFAULT, SAVGOL_POLY_DEFAULT,
    COLOR_WARNING, DEFAULT_LINE_WEIGHT
)

if TYPE_CHECKING:
    from .main_window import FOSMainWindow


class PlotView:
    """Plot-Ansicht mit Vergleichs-Funktionalität."""

    def __init__(self, parent_window: 'FOSMainWindow'):
        self.window = parent_window
        self.callbacks = parent_window.callbacks

    def build(self, parent_tag: str):
        """Erstellt Plot-Tab UI."""
        with dpg.tab(label='Graphen vergleichen', parent=parent_tag):
            with dpg.group(horizontal=True):
                self._build_plot_area()
                self._build_control_panel()

    def _build_plot_area(self):
        """Erstellt Plot mit Achsen."""
        with dpg.plot(
                label='Vergleichsmessung',
                tag='main_plot',
                height=PLOT_HEIGHT,
                width=PLOT_WIDTH
        ):
            dpg.add_plot_legend()
            dpg.add_plot_axis(dpg.mvXAxis, label='Position [mm]', tag='x_axis_main')
            dpg.add_plot_axis(dpg.mvYAxis, label='Dehnung [µm/m]', tag='y_axis_main')

    def _build_control_panel(self):
        """Erstellt Kontroll-Panel rechts vom Plot."""
        with dpg.group(horizontal=False):
            self._build_general_controls()
            self._build_filter_controls()
            dpg.add_separator()
            dpg.add_separator()
            self._build_graph_controls()
            dpg.add_separator()
            self._build_group_controls()
            dpg.add_separator()
            self._build_axis_controls()
            dpg.add_separator()
            self._build_export_controls()

    def _build_general_controls(self):
        """Plot-Titel und Sample-Auswahl."""
        with dpg.group(horizontal=True):
            dpg.add_input_text(
                tag='filename_text',
                width=BUTTON_WIDTH,
                default_value='Vergleichsmessung',
                hint='Plot-Titel'
            )
            dpg.add_input_int(
                label='Sample #',
                tag='sample_input_main',
                min_value=0,
                width=INPUT_WIDTH,
                default_value=DEFAULT_SAMPLE,
                callback=self.callbacks.on_sample_change
            )

    def _build_filter_controls(self):
        """Filter-Optionen (Mean, Gaussian, Savgol, Ausreißer)."""
        # Mittelwert
        with dpg.group(horizontal=True):
            dpg.add_checkbox(
                label='Mittelwert über # Samples',
                tag='mean_of_samples',
                default_value=False
            )
            dpg.add_input_int(
                label='Anzahl',
                tag='samples_for_mean',
                min_value=1,
                width=INPUT_WIDTH - 29,
                default_value=1
            )
        # Gaussian Filter
        with dpg.group(horizontal=True):
            dpg.add_checkbox(
                label='Gaussian Filter',
                tag='gausi_of_x',
                default_value=False
            )
            dpg.add_input_int(
                label='Window',
                tag='gausi_window',
                min_value=1,
                width=INPUT_WIDTH - 29,
                default_value=GAUSS_WINDOW_DEFAULT
            )
            dpg.add_input_float(
                label='Std',
                tag='gausi_std',
                min_value=0.1,
                width=INPUT_WIDTH - 29,
                default_value=GAUSS_STD_DEFAULT,
                format="%.2f"
            )
        # Savitzky-Golay Filter
        with dpg.group(horizontal=True):
            dpg.add_checkbox(
                label='Savitzky-Golay',
                tag='savgol_of_x',
                default_value=False
            )
            dpg.add_input_int(
                label='Window',
                tag='savgol_window',
                min_value=3,
                width=INPUT_WIDTH - 29,
                default_value=SAVGOL_WINDOW_DEFAULT
            )
            dpg.add_input_int(
                label='Poly',
                tag='savgol_poly',
                min_value=1,
                width=INPUT_WIDTH - 29,
                default_value=SAVGOL_POLY_DEFAULT
            )
        # Neuer Bereich: Ausreißer entfernen
        with dpg.group(horizontal=True):
            dpg.add_checkbox(
                label='IQR-Ausreißer entfernen',
                tag='remove_iqr',
                default_value=False
            )
            dpg.add_input_float(
                label='IQR-Faktor',
                tag='iqr_factor',
                min_value=0.1,
                width=INPUT_WIDTH - 29,
                default_value=1.5,
                format="%.2f"
            )
        with dpg.group(horizontal=True):
            dpg.add_checkbox(
                label='z-Score-Ausreißer entfernen',
                tag='remove_zscore',
                default_value=False
            )
            dpg.add_input_float(
                label='z-Score-Schwelle',
                tag='zscore_thresh',
                min_value=0.1,
                width=INPUT_WIDTH - 29,
                default_value=3.0,
                format="%.2f"
            )

    def _build_graph_controls(self):
        """Controls für jeden der 3 Graphen."""
        for graph_id in range(1, 4):
            # Name Input
            with dpg.group(horizontal=True):
                dpg.add_input_text(
                    label='Name',
                    tag=f'name_{graph_id}',
                    default_value=f'Graph_{graph_id}',
                    width=BUTTON_WIDTH,
                    callback=self.callbacks.on_name_change
                )

                # Auto-Align Checkbox (nur für Graph 2+3)
                if graph_id > 1:
                    dpg.add_checkbox(
                        label='Auto-Align',
                        tag=f'AA_graph_{graph_id}',
                        default_value=True
                    )
                    with dpg.tooltip(dpg.last_item()):
                        dpg.add_text(
                            "Automatische Ausrichtung an Graph 1\n"
                            "basierend auf Referenz-Werten"
                        )

            # Manual Alignment (nur für Graph 2+3)
            if graph_id > 1:
                with dpg.group(horizontal=True):
                    dpg.add_input_int(
                        label='Sample Offset',
                        tag=f'sample_align_{graph_id}',
                        width=INPUT_WIDTH,
                        default_value=0
                    )
                    with dpg.tooltip(dpg.last_item()):
                        dpg.add_text(
                            "Manueller Offset falls Auto-Align deaktiviert"
                        )

            # Curve Checkboxes
            with dpg.group(horizontal=True):
                for curve in CURVE_TYPES:
                    dpg.add_checkbox(
                        label=curve,
                        tag=f'{curve}_{graph_id}',
                        default_value=True,
                        callback=self.callbacks.on_checkbox_curve
                    )

            # Referenz-Wert Anzeige
            with dpg.group(horizontal=True):
                dpg.add_text(
                    default_value='Ref:',
                    color=(200, 200, 200)
                )
                dpg.add_text(
                    default_value='0.00',
                    tag=f'plotted_def_ref_{graph_id}',
                    color=COLOR_WARNING
                )
                dpg.add_text(
                    default_value='µm/m',
                    color=(200, 200, 200)
                )

                # Export-Button für diesen Graph
                dpg.add_button(
                    label=f'Export Graph {graph_id}',
                    tag=f'export_graph_{graph_id}',
                    callback=self.callbacks.on_export_graph,
                    user_data=graph_id,
                    width=BUTTON_WIDTH
                )
            dpg.add_separator()

    def _build_group_controls(self):
        """Gruppen-Kontrolle (alle 3 Graphen gleichzeitig)."""
        dpg.add_text('Gruppen Ein/Aus (alle Graphen)')
        with dpg.group(horizontal=True):
            for curve in CURVE_TYPES:
                dpg.add_checkbox(
                    label=curve,
                    tag=f'{curve}_group',
                    default_value=True,
                    callback=self.callbacks.on_checkbox_curve_group
                )

    def _build_axis_controls(self):
        """Achsen-Presets und Auto-Scale."""
        dpg.add_text('Achsen-Presets')

        for preset_name, limits in AXIS_PRESETS.items():
            dpg.add_button(
                label=f"Preset: {preset_name}",
                callback=self.callbacks.on_set_axis_preset,
                user_data=[
                    limits['x'][0], limits['x'][1],
                    limits['y'][0], limits['y'][1]
                ],
                width=BUTTON_WIDTH
            )

        dpg.add_button(
            label='Auto-Scale',
            callback=self.callbacks.on_free_axes,
            width=BUTTON_WIDTH
        )

    def _build_export_controls(self):
        """Export-Funktionen."""
        dpg.add_text('Export')
        with dpg.group(horizontal=True):

            dpg.add_button(
                label='Screenshot Plot',
                callback=self.callbacks.on_save_screenshot_plot,
                width=BUTTON_WIDTH_60
            )
            dpg.add_button(
                label='Screenshot GUI',
                callback=self.callbacks.on_save_screenshot_full,
                width=BUTTON_WIDTH_60
            )


            # NEU: Matplotlib-Export-Button
            dpg.add_button(
                label='In Matplotlib öffnen',
                callback=self.callbacks.on_open_matplotlib,
                width=BUTTON_WIDTH_60
            )

        dpg.add_separator()
        dpg.add_text('Session Management')


        # Session-Name Input
        dpg.add_input_text(
            label='Session-Name',
            tag='session_name_input',
            default_value='meine_session',
            width=BUTTON_WIDTH
        )

        # Speichern-Button
        dpg.add_button(
            label='Session speichern',
            callback=self.callbacks.on_save_session,
            width=BUTTON_WIDTH
        )

        # Laden-Button
        dpg.add_button(
            label='Session laden',
            callback=self.callbacks.on_load_session,
            width=BUTTON_WIDTH
        )


    def add_line_series(self, graph_id: int, curve: str, x_data, y_data, label: str):
        """
        Fügt Line Series zum Plot hinzu.

        Args:
            graph_id: 1-3
            curve: z.B. 'spec01'
            x_data, y_data: Daten-Listen
            label: Anzeige-Name
        """
        tag = f'line_{graph_id}_{curve}'

        if dpg.does_item_exist(tag):
            dpg.set_value(tag, [x_data, y_data])
        else:
            dpg.add_line_series(
                x_data,
                y_data,
                label=label,
                parent='y_axis_main',
                tag=tag
            )
