# This is a sample Python script.

# Press Double Shift to search everywhere for classes, files, tool windows, actions, and settings.

"""
FOS Graph Analysis Tool - Entry Point
Lädt und vergleicht Fiber-Optic Sensor Daten.

Usage:
    python main.py
"""
from gui import FOSMainWindow


def main():
    """Haupteinstieg."""
    app = FOSMainWindow()
    app.build()
    app.run()


if __name__ == "__main__":
    main()
