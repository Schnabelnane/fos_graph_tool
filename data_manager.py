"""
Daten-Management ohne GUI-Abhängigkeiten.
Verwaltet Laden, Caching und Verarbeitung von Graph-Daten.
"""
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Optional, Tuple, List
from bisect import bisect_right
from config import CURVE_TYPES, MAX_GRAPH_COUNT
from utils.filters import (
    apply_gaussian_filter, apply_savgol_filter,
    calculate_mean_over_samples,
    remove_outliers_iqr,
    remove_outliers_zscore
)

class GraphData:
    """Container für einen einzelnen Versuch (Graph)."""

    def __init__(self, graph_id: int):
        self.graph_id = graph_id
        self.name: str = f"Graph_{graph_id}"
        self.folder_path: Optional[Path] = None
        self.ref_data: Optional[pd.DataFrame] = None
        self.curve_data: Dict[str, pd.DataFrame] = {}
        self.is_loaded: bool = False

    def load_from_folder(self, folder_path: Path) -> bool:
        """
        Lädt alle Daten aus Ordner.

        Args:
            folder_path: Pfad mit CSV-Dateien

        Returns:
            True bei Erfolg, False bei Fehler
        """
        try:
            self.folder_path = folder_path
            self.name = folder_path.name  # War: folder_path.parent.name
            if not self.name or self.name == '.':   # Fallback
                self.name = folder_path.parent.name

            # Referenz-Datei finden und laden
            csv_files = list(folder_path.glob("*.csv"))
            if not csv_files:
                raise FileNotFoundError(f"Keine CSV-Dateien in {folder_path}")

            # Erste CSV ohne Curve-Name ist Referenz
            ref_file = None
            for f in csv_files:
                if not any(curve in f.name for curve in CURVE_TYPES):
                    ref_file = f
                    break

            if ref_file is None:
                ref_file = csv_files[0]  # Fallback

            self.ref_data = pd.read_csv(
                ref_file,
                skip_blank_lines=False,
                index_col=0
            )

            # Curve-Dateien laden
            for curve in CURVE_TYPES:
                curve_files = list(folder_path.glob(f"*{curve}.csv"))
                if curve_files:
                    self.curve_data[curve] = pd.read_csv(
                        curve_files[0],
                        skip_blank_lines=False,
                        index_col=0
                    )

            self.is_loaded = True
            return True

        except Exception as e:
            print(f"ERROR loading graph {self.graph_id} from {folder_path}: {e}")
            self.is_loaded = False
            return False


    def get_sample_data(
            self,
            curve: str,
            sample: int,
            mean_samples: int = 1,
            gaussian: bool = False,
            gaussian_params: Optional[dict] = None,
            savgol: bool = False,
            savgol_params: Optional[dict] = None,
            remove_iqr: bool = False,
            iqr_factor: float = 1.5,
            remove_zscore: bool = False,
            zscore_thresh: float = 3.0
    ) -> Tuple[List[float], List[float]]:
        """
        Holt Daten für eine Kurve mit optionaler Mittelung, Glättung und Ausreißer-Filter.
        """

        # 1. Kurve existiert?
        if curve not in self.curve_data:
            return [], []

        df = self.curve_data[curve]
        max_index = len(df) - 1
        idx = max(0, min(sample, max_index))

        # 2. Y-Daten holen (mit Mittelung, falls aktiv)
        if mean_samples > 1:
            y_series = calculate_mean_over_samples(df, idx, mean_samples)
        else:
            y_series = df.iloc[idx]

        # 3. Ausreißer-Filter ANWENDEN (nur auf Series)
        if remove_iqr:
            y_series = remove_outliers_iqr(y_series, factor=iqr_factor)
        if remove_zscore:
            y_series = remove_outliers_zscore(y_series, threshold=zscore_thresh)

        # 4. Glättungs-Filter
        if gaussian and gaussian_params:
            y_array = apply_gaussian_filter(y_series,
                                            window=gaussian_params['window'],
                                            std=gaussian_params['std'])
        elif savgol and savgol_params:
            y_array = apply_savgol_filter(y_series,
                                          window=savgol_params['window'],
                                          polyorder=savgol_params['poly'])
        else:
            # Ohne Glättung als numpy array
            y_array = y_series.values if hasattr(y_series, 'values') else np.array(y_series)

        # 5. X-Daten erzeugen
        x_list = pd.to_numeric(df.columns, errors='coerce').tolist()
        y_list = y_array.tolist() if hasattr(y_array, 'tolist') else list(y_array)

        return x_list, y_list


    def get_ref_value(self, sample: int) -> float:
        """Holt Referenz-Wert für Sample."""
        if self.ref_data is None or sample >= len(self.ref_data):
            return 0.0
        return float(self.ref_data.iloc[sample].iloc[0])

    def get_sample_count(self) -> int:
        """Gibt Anzahl verfügbarer Samples zurück."""
        if not self.curve_data:
            return 0
        first_curve = next(iter(self.curve_data.values()))
        return len(first_curve)


class GraphDataManager:
    """
    Zentrale Verwaltung aller Graph-Daten.
    Thread-safe für spätere GUI-Updates.
    """

    def __init__(self):
        self.graphs: Dict[int, GraphData] = {
            i: GraphData(i) for i in range(1, MAX_GRAPH_COUNT + 1)
        }
        self._alignment_reference: int = 1  # Graph 1 ist immer Referenz

    def load_graph(self, graph_id: int, folder_path: Path) -> Tuple[bool, str]:
        """
        Lädt Graph-Daten aus Ordner.

        Args:
            graph_id: 1-3
            folder_path: Pfad zum Daten-Ordner

        Returns:
            (success, message)
        """
        if graph_id not in self.graphs:
            return False, f"Ungültige Graph-ID: {graph_id}"

        success = self.graphs[graph_id].load_from_folder(folder_path)

        if success:
            return True, f"Graph {graph_id} geladen: {self.graphs[graph_id].name}"
        else:
            return False, f"Fehler beim Laden von Graph {graph_id}"

    def get_graph(self, graph_id: int) -> Optional[GraphData]:
        """Gibt GraphData-Objekt zurück."""
        return self.graphs.get(graph_id)

    def get_aligned_sample(
            self,
            target_graph: int,
            ref_sample: int
    ) -> int:
        """
        Findet Sample in target_graph, das zu ref_sample in Graph 1 passt.

        Args:
            target_graph: Ziel-Graph ID (2 oder 3)
            ref_sample: Sample in Graph 1

        Returns:
            Aligned Sample-Index für target_graph
        """
        ref_graph = self.graphs[self._alignment_reference]
        target = self.graphs[target_graph]

        if not ref_graph.is_loaded or not target.is_loaded:
            return ref_sample  # Fallback

        # Referenz-Wert aus Graph 1
        ref_value = ref_graph.get_ref_value(ref_sample)

        # Finde nächsten Wert in target_graph
        target_values = [
            target.get_ref_value(i)
            for i in range(target.get_sample_count())
        ]

        aligned_idx = bisect_right(target_values, ref_value)
        return min(aligned_idx, target.get_sample_count() - 1)

    def is_graph_loaded(self, graph_id: int) -> bool:
        """Prüft ob Graph geladen ist."""
        graph = self.graphs.get(graph_id)
        return graph is not None and graph.is_loaded
