"""
Session-Management: Tool-Zustand speichern und laden.
"""
import json
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime


class SessionManager:
    """
    Speichert/Lädt kompletten Tool-Zustand als JSON.
    - Geladene Dateipfade
    - Aktuelles Sample
    - Filter-Einstellungen
    - Checkbox-Zustände
    """

    def __init__(self, session_dir: Path = Path("./sessions")):
        self.session_dir = session_dir
        session_dir.mkdir(exist_ok=True)

    def save_session(
        self,
        session_name: str,
        state: Dict[str, Any]
    ) -> Path:
        """
        Speichert aktuellen Zustand als JSON.

        Args:
            session_name: Name der Session (z.B. "versuch_PP01")
            state: Dictionary mit Tool-Zustand

        Returns:
            Pfad zur gespeicherten Datei
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{session_name}_{timestamp}.json"
        filepath = self.session_dir / filename

        # Paths zu Strings konvertieren
        state_serializable = self._make_serializable(state)

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(state_serializable, f, indent=2)

        print(f"Session gespeichert: {filepath}")
        return filepath

    def load_session(self, filepath: Path) -> Dict[str, Any]:
        """
        Lädt Session aus JSON-Datei.

        Args:
            filepath: Pfad zur Session-Datei

        Returns:
            Dictionary mit Tool-Zustand
        """
        with open(filepath, 'r', encoding='utf-8') as f:
            state = json.load(f)

        print(f"Session geladen: {filepath}")
        return state

    def list_sessions(self) -> list:
        """
        Listet alle verfügbaren Session-Dateien.

        Returns:
            Liste von Path-Objekten
        """
        return sorted(self.session_dir.glob("*.json"), reverse=True)

    def _make_serializable(self, obj: Any) -> Any:
        """Konvertiert Paths zu Strings rekursiv."""
        if isinstance(obj, Path):
            return str(obj)
        elif isinstance(obj, dict):
            return {k: self._make_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, (list, tuple)):
            return [self._make_serializable(item) for item in obj]
        return obj
