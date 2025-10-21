"""
Event-Handler (Callbacks) für GUI-Interaktionen.
Trennt Event-Logik von GUI-Aufbau.
"""
import dearpygui.dearpygui as dpg
from pathlib import Path
from typing import TYPE_CHECKING
from config import CURVE_TYPES, COLOR_SUCCESS, COLOR_ERROR, COLOR_WARNING
import pandas as pd
import numpy as np
import threading
from utils.filters import remove_outliers_iqr, remove_outliers_zscore, apply_gaussian_filter, apply_savgol_filter
from utils.matplotlib_launcher import launch_matplotlib_window

if TYPE_CHECKING:
    from .main_window import FOSMainWindow


class CallbackHandler:
    """Verwaltet alle GUI-Callbacks."""

    def __init__(self, main_window: 'FOSMainWindow'):
        self.window = main_window
        self.data_manager = main_window.data_manager
        self.export_manager = main_window.export_manager

    # === File Selection Callbacks ===

    def on_file_dialog_callback(self, sender, app_data):
        """File-Dialog Auswahl - speichert Datei UND Ordner."""
        self.window._selected_file = app_data['file_path_name']
        self.window._selected_folder = app_data['current_path']

        # Zeige ausgewählte Datei an (wenn Dialog für bestimmten Graph geöffnet)
        filename = Path(self.window._selected_file).name
        print(f"Datei ausgewählt: {filename}")

    def on_import_file(self, sender, app_data):
        """Import-Button für Graph N geklickt."""
        # Graph-ID aus Button-Label extrahieren
        label = dpg.get_item_label(sender)
        graph_id = int(label.split('_')[-1])

        if self.window._selected_file is None:
            self._set_status(graph_id, "Keine Datei ausgewählt", error=True)
            return

        # Ordner aus ausgewählter Datei ableiten
        selected_path = Path(self.window._selected_file)
        folder = selected_path.parent

        # Daten laden
        success, message = self.data_manager.load_graph(graph_id, folder)

        if success:
            graph = self.data_manager.get_graph(graph_id)
            self._set_status(graph_id, "Dateien importiert", success=True)

            # # Dateiname (ohne .csv) als Graph-Name
            # graph_name = selected_path.stem
            # graph.name = graph_name

            # Name kommt jetzt aus übergeordnetem Ordner (bereits in graph.name gesetzt)
            graph_name = graph.name

            dpg.set_value(f'text_selected_file_{graph_id}', graph_name)
            dpg.set_value(f'name_{graph_id}', graph_name)

            # WICHTIG: Speichere Quellordner für Export
            self.window.last_import_folder = folder  # ← Diese Zeile muss da sein
            print(f"DEBUG: Export-Zielordner gesetzt: {folder}")

            # WICHTIG: Erstelle Line Series für diesen Graph
            self._create_line_series_for_graph(graph_id)

            # Plot initial updaten
            self.update_plot(sample=self.window.current_sample)
        else:
            self._set_status(graph_id, message, error=True)

    def _create_line_series_for_graph(self, graph_id: int):
        """
        Erstellt alle Line Series für einen Graph.
        Wird nach Import aufgerufen.
        """
        graph = self.data_manager.get_graph(graph_id)
        if not graph or not graph.is_loaded:
            return

        # Für jede Curve eine Line Series erstellen
        for curve in CURVE_TYPES:
            if curve not in graph.curve_data:
                continue

            line_tag = f'line_{graph_id}_{curve}'

            # Nur erstellen wenn noch nicht existiert
            if dpg.does_item_exist(line_tag):
                continue

            # Initial-Daten holen (Sample 0)
            x_data, y_data = graph.get_sample_data(curve, 0)

            if not x_data or not y_data:
                continue

            # Line Series erstellen
            label = f"{graph.name}_{curve}"
            dpg.add_line_series(
                x_data, y_data,
                label=label,
                parent='y_axis_main',
                tag=line_tag
            )

            print(f"Line Series erstellt: {line_tag}")

    def _set_status(self, graph_id: int, message: str, success=False, error=False):
        tag = f'text_import_file_{graph_id}'
        dpg.set_value(tag, message)
        if success:
            dpg.configure_item(tag, color=COLOR_SUCCESS)
        elif error:
            dpg.configure_item(tag, color=COLOR_ERROR)
        else:
            dpg.configure_item(tag, color=COLOR_WARNING)

    # === Plot Control Callbacks ===

    def on_sample_change(self, sender):
        """Sample-Nummer geändert."""
        new_sample = dpg.get_value(sender)
        self.window.current_sample = new_sample
        self.update_plot(sample=new_sample)

    def on_checkbox_curve(self, sender, is_checked):
        """Einzelne Curve ein/ausblenden."""
        # Format: 'curvename_graphid'
        parts = sender.rsplit('_', 1)  # Von rechts splitten
        curve = parts[0]
        graph_id = int(parts[1])

        line_tag = f'line_{graph_id}_{curve}'
        if dpg.does_item_exist(line_tag):
            dpg.configure_item(line_tag, show=is_checked)

    def on_checkbox_curve_group(self, sender, is_checked):
        """Curve-Gruppe (alle 3 Graphen) ein/ausblenden."""
        # Format: 'curvename_group'
        curve = sender.replace('_group', '')

        for graph_id in range(1, 4):
            checkbox_tag = f'{curve}_{graph_id}'
            if dpg.does_item_exist(checkbox_tag):
                dpg.set_value(checkbox_tag, is_checked)

            line_tag = f'line_{graph_id}_{curve}'
            if dpg.does_item_exist(line_tag):
                dpg.configure_item(line_tag, show=is_checked)

    def on_name_change(self, sender, new_name):
        """Graph-Name geändert."""
        # Format: 'name_N'
        graph_id = int(sender.split('_')[1])

        # Update Graph-Objekt
        graph = self.data_manager.get_graph(graph_id)
        if graph:
            graph.name = new_name

        # Update Labels aller Curves dieses Graphs
        for curve in CURVE_TYPES:
            line_tag = f'line_{graph_id}_{curve}'
            if dpg.does_item_exist(line_tag):
                dpg.set_item_label(line_tag, f"{new_name}_{curve}")

    # === Axis Control Callbacks ===

    def on_set_axis_preset(self, sender, app_data, user_data):
        """Achsen-Preset setzen."""
        x_min, x_max, y_min, y_max = user_data
        dpg.set_axis_limits("x_axis_main", x_min, x_max)
        dpg.set_axis_limits("y_axis_main", y_min, y_max)

    def on_free_axes(self, sender):
        """Achsen Auto-Scale."""
        dpg.set_axis_limits_auto("x_axis_main")
        dpg.set_axis_limits_auto("y_axis_main")


    # === Export Callbacks ===
    def on_save_screenshot(self, sender, app_data):
        if not self.window.last_import_folder:
            print("ERROR: Keine Daten importiert - Export nicht möglich")
            return

        from datetime import datetime
        ts = datetime.now().strftime("%Y%m%d%H%M%S")
        # Obere Ebene nutzen, damit graphOUT direkt unter PP_01 liegt
        out_dir = Path(self.window.last_import_folder).parent / "graphOUT"
        out_dir.mkdir(exist_ok=True, parents=True)
        filename = f"Screenshot_{ts}.png"

        # Original
        self.export_manager.save_plot_screenshot_to_folder(
            'main_plot',
            filename=filename,
            target_folder=out_dir
        )
        print(f"Screenshot exportiert nach: {out_dir}")


    # === Plot Update (Kern-Funktion) ===

    def update_plot(self, sample: int):
        """
        Aktualisiert alle sichtbaren Plot-Linien.

        Args:
            sample: Sample-Nummer (für Graph 1, andere werden aligned)
        """
        # Filter-Parameter holen
        use_mean = dpg.get_value('mean_of_samples')
        mean_count = dpg.get_value('samples_for_mean') if use_mean else 1

        use_gaussian = dpg.get_value('gausi_of_x')
        gaussian_params = {
            'window': dpg.get_value('gausi_window'),
            'std': dpg.get_value('gausi_std')
        } if use_gaussian else None

        use_savgol = dpg.get_value('savgol_of_x')
        savgol_params = {
            'window': dpg.get_value('savgol_window'),
            'poly': dpg.get_value('savgol_poly')
        } if use_savgol else None

        # Neue Outlier-Flags
        remove_iqr = dpg.get_value('remove_iqr')
        iqr_factor = dpg.get_value('iqr_factor')
        remove_zscore = dpg.get_value('remove_zscore')
        zscore_thresh = dpg.get_value('zscore_thresh')

        # Für jeden Graph
        for graph_id in range(1, 4):
            graph = self.data_manager.get_graph(graph_id)
            if not graph or not graph.is_loaded:
                continue

            # Sample-Index bestimmen (Graph 2/3 aligned zu Graph 1)
            if graph_id == 1:
                current_sample = sample
            else:
                # Auto-Align nur wenn Checkbox aktiviert
                aa_tag = f'AA_graph_{graph_id}'
                if dpg.does_item_exist(aa_tag) and dpg.get_value(aa_tag):
                    current_sample = self.data_manager.get_aligned_sample(
                        graph_id, sample
                    )
                else:
                    # Manuelles Alignment
                    offset_tag = f'sample_align_{graph_id}'
                    if dpg.does_item_exist(offset_tag):
                        offset = dpg.get_value(offset_tag)
                        current_sample = sample + offset
                    else:
                        current_sample = sample

            # Sample-Bereich prüfen
            if current_sample >= graph.get_sample_count():
                current_sample = graph.get_sample_count() - 1
            if current_sample < 0:
                current_sample = 0

            # Referenz-Wert anzeigen
            ref_value = graph.get_ref_value(current_sample)
            ref_tag = f'plotted_def_ref_{graph_id}'
            if dpg.does_item_exist(ref_tag):
                dpg.set_value(ref_tag, f"{ref_value:.2f}")

            # Jede Curve updaten
            for curve in CURVE_TYPES:
                line_tag = f'line_{graph_id}_{curve}'
                if not dpg.does_item_exist(line_tag) or not dpg.get_value(f'{curve}_{graph_id}'):
                    continue

                # Daten holen mit Outlier-Optionen
                x_data, y_data = graph.get_sample_data(
                    curve=curve,
                    sample=current_sample,
                    mean_samples=mean_count,
                    gaussian=use_gaussian,
                    gaussian_params=gaussian_params,
                    savgol=use_savgol,
                    savgol_params=savgol_params,
                    remove_iqr=remove_iqr,
                    iqr_factor=iqr_factor,
                    remove_zscore=remove_zscore,
                    zscore_thresh=zscore_thresh
                )

                # Plot updaten
                if x_data and y_data:
                    dpg.set_value(line_tag, [x_data, y_data])


    def on_save_session(self, sender):
        """Session speichern."""
        session_name = dpg.get_value('session_name_input')
        if not session_name:
            session_name = 'unnamed_session'

        state = self.window.get_current_state()
        filepath = self.window.session_manager.save_session(session_name, state)
        print(f"Session gespeichert: {filepath}")

    def on_load_session(self, sender):
        """
        Öffnet Session-Auswahl-Dialog.
        Füllt Tabelle mit verfügbaren Sessions.
        """
        # Dialog öffnen
        dpg.show_item('session_dialog')

        # Sessions auflisten
        self.on_refresh_sessions(None)

    def on_refresh_sessions(self, sender):
        """
        Aktualisiert Session-Liste im Dialog.
        """
        # Tabelle leeren
        if dpg.does_item_exist('session_table'):
            # Alle Rows löschen (behalte Header)
            children = dpg.get_item_children('session_table', slot=1)
            if children:
                for child in children:
                    dpg.delete_item(child)

        # Sessions holen
        sessions = self.window.session_manager.list_sessions()

        if not sessions:
            with dpg.table_row(parent='session_table'):
                dpg.add_text('Keine Sessions gefunden')
                dpg.add_text('-')
            return

        # Jede Session als Zeile einfügen
        from datetime import datetime
        for session_file in sessions:
            filename = session_file.name
            mod_time = datetime.fromtimestamp(session_file.stat().st_mtime)
            date_str = mod_time.strftime('%Y-%m-%d %H:%M:%S')

            with dpg.table_row(parent='session_table'):
                # Klickbarer Text für Dateinamen
                text_item = dpg.add_selectable(
                    label=filename,
                    span_columns=True,
                    callback=self.on_session_row_click,
                    user_data=str(session_file)
                )
                dpg.add_text(date_str)

    def on_session_row_click(self, sender, app_data, user_data):
        """
        Callback wenn Session-Zeile geklickt wird.
        Doppelklick lädt die Session.

        Args:
            user_data: Pfad zur Session-Datei (string)
        """
        from pathlib import Path

        # Bei Doppelklick laden
        if app_data:  # app_data ist True bei Doppelklick
            session_path = Path(user_data)

            try:
                state = self.window.session_manager.load_session(session_path)
                self.window.restore_state(state)

                # Dialog schließen
                dpg.hide_item('session_dialog')

                print(f"Session geladen: {session_path.name}")
            except Exception as e:
                print(f"ERROR beim Laden: {e}")


    def on_export_graph(self, sender, app_data, user_data):
        """
        Exportiert alle Samples jeder sichtbaren Kurve eines Graphen
        in Quelldaten-Ordner/export mit aktueller Filter- und Outlier-Logik.
        """
        graph_id = user_data
        graph = self.window.data_manager.get_graph(graph_id)
        if not graph or not graph.is_loaded:
            print(f"Graph {graph_id} nicht geladen – Export abgebrochen")
            return

        # Zielordner anlegen
        src_folder = graph.folder_path
        export_dir = src_folder / "export"
        export_dir.mkdir(exist_ok=True)

        # Filter-Settings aus UI
        use_iqr = dpg.get_value('remove_iqr')
        iqr_factor = dpg.get_value('iqr_factor')
        use_zscore = dpg.get_value('remove_zscore')
        z_thresh = dpg.get_value('zscore_thresh')
        use_gauss = dpg.get_value('gausi_of_x')
        gauss_params = {'window': dpg.get_value('gausi_window'),
                        'std': dpg.get_value('gausi_std')} if use_gauss else None
        use_savgol = dpg.get_value('savgol_of_x')
        savgol_params = {'window': dpg.get_value('savgol_window'),
                         'poly': dpg.get_value('savgol_poly')} if use_savgol else None

        # Für jede Curve
        from config import CURVE_TYPES
        for curve in CURVE_TYPES:
            checkbox_tag = f"{curve}_{graph_id}"
            if not dpg.get_value(checkbox_tag):
                continue  # ausgeblendet

            # Original-DataFrame mit Samples x x-Positionen
            df = graph.curve_data[curve].copy()
            # Spalten zu numerischen x-Werten
            df.columns = pd.to_numeric(df.columns, errors='coerce')

            # Ergebnis-DF initialisieren
            filtered = pd.DataFrame(index=df.index, columns=df.columns)

            # Jeden Sample (jede Row) verarbeiten
            for idx in df.index:
                y = df.loc[idx]

                # 1) Ausreißer
                if use_iqr:
                    y = remove_outliers_iqr(y, factor=iqr_factor)
                if use_zscore:
                    y = remove_outliers_zscore(y, threshold=z_thresh)

                # 2) Glättung
                if use_gauss and gauss_params:
                    from utils.filters import apply_gaussian_filter
                    y_vals = apply_gaussian_filter(y,
                                                   window=gauss_params['window'],
                                                   std=gauss_params['std'])
                elif use_savgol and savgol_params:
                    from utils.filters import apply_savgol_filter
                    y_vals = apply_savgol_filter(y,
                                                 window=savgol_params['window'],
                                                 polyorder=savgol_params['poly'])
                else:
                    y_vals = y.values

                # In DataFrame schreiben
                filtered.loc[idx] = y_vals

            # Export als CSV
            out_file = export_dir / f"{graph.name}_{curve}.csv"
            filtered.to_csv(out_file, index_label='sample')
            print(f"Exportiert: {out_file}")

        print(f"Graph {graph_id} vollständig exportiert nach: {export_dir}")


    def on_open_matplotlib(self, sender):
        """
        Öffnet Matplotlib-Fenster mit allen aktuell sichtbaren Kurven.
        Überträgt Achsenlimits, Beschriftungen und Daten.
        """
        # 1. Alle aktiven Kurven sammeln
        active_curves = []
        for graph_id in range(1, 4):
            graph = self.window.data_manager.get_graph(graph_id)
            if not graph or not graph.is_loaded:
                continue

            # Sample für diesen Graph ermitteln (mit Alignment)
            if graph_id == 1:
                sample = self.window.current_sample
            else:
                aa_tag = f'AA_graph_{graph_id}'
                if dpg.does_item_exist(aa_tag) and dpg.get_value(aa_tag):
                    sample = self.data_manager.get_aligned_sample(graph_id, self.window.current_sample)
                else:
                    offset_tag = f'sample_align_{graph_id}'
                    offset = dpg.get_value(offset_tag) if dpg.does_item_exist(offset_tag) else 0
                    sample = self.window.current_sample + offset

            # Für jede Kurve prüfen, ob sichtbar
            for curve in CURVE_TYPES:
                checkbox_tag = f'{curve}_{graph_id}'
                if not dpg.does_item_exist(checkbox_tag) or not dpg.get_value(checkbox_tag):
                    continue

                # Daten holen (mit aktuellen Filtern)
                x_data, y_data = graph.get_sample_data(
                    curve=curve,
                    sample=sample,
                    mean_samples=dpg.get_value('samples_for_mean')
                                 if dpg.get_value('mean_of_samples') else 1,
                    gaussian=dpg.get_value('gausi_of_x'),
                    gaussian_params={'window': dpg.get_value('gausi_window'),
                                     'std': dpg.get_value('gausi_std')}
                                   if dpg.get_value('gausi_of_x') else None,
                    savgol=dpg.get_value('savgol_of_x'),
                    savgol_params={'window': dpg.get_value('savgol_window'),
                                   'poly': dpg.get_value('savgol_poly')}
                                  if dpg.get_value('savgol_of_x') else None,
                    remove_iqr=dpg.get_value('remove_iqr'),
                    iqr_factor=dpg.get_value('iqr_factor'),
                    remove_zscore=dpg.get_value('remove_zscore'),
                    zscore_thresh=dpg.get_value('zscore_thresh')
                )
                if not x_data or not y_data:
                    continue

                active_curves.append({
                    'label': f'{graph.name}_{curve}',
                    'x': x_data,
                    'y': y_data
                })

        # 2. Falls keine Kurven aktiv
        if not active_curves:
            print("Keine aktiven Kurven zum Export")
            return

        # 3. Achsenlimits aus DearPyGui holen
        xlim = dpg.get_axis_limits('x_axis_main')
        ylim = dpg.get_axis_limits('y_axis_main')

        # 4. Beschriftungen
        xlabel = "Position [mm]"
        ylabel = "Dehnung [μm/m]"
        title  = "FOS Vergleichsmessung"

        # 5. Matplotlib-Fenster im Main-Thread öffnen
        launch_matplotlib_window(
            active_curves,
            title,
            xlabel,
            ylabel,
            xlim,
            ylim
        )

        print(f"Matplotlib-Fenster geöffnet mit {len(active_curves)} Kurven")

