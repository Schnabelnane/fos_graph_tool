import numpy as np
import dearpygui.dearpygui as dpg
from datetime import datetime
from pathlib import Path
from config import OUTPUT_PATH


class ExportManager:
    """
    Verwaltet Screenshot-Export.
    """

    def __init__(self, out_dir: Path = OUTPUT_PATH):
        self.out_dir = out_dir
        out_dir.mkdir(exist_ok=True)
        self._file = ""
        self._x_left = self._y_left = self._x_span = self._y_span = 0


    def save_plot_only(self, plot_tag, filename, target_folder):
        """
        Screenshot nur Plot mit PIL.ImageGrab (Windows-nativer Screenshot).
        Vermeidet mss-Koordinatenchaos.
        """
        from datetime import datetime
        from pathlib import Path
        import numpy as np

        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        suffix = f"_{timestamp}.png"
        base = Path(filename).stem if filename else "Plot"
        filepath = Path(target_folder) / (base + suffix)

        try:
            from PIL import ImageGrab

            # Plot-Koordinaten relativ zu Viewport
            start_x, start_y = dpg.get_item_pos(plot_tag)
            width, height = dpg.get_item_rect_size(plot_tag)

            # Viewport absolute Screen-Position
            vp_x, vp_y = dpg.get_viewport_pos()
            vp_w = dpg.get_viewport_client_width()
            vp_h = dpg.get_viewport_client_height()

            # Clipping exakt wie alte Methode
            x_left = max(0, int(start_x))
            y_left = max(0, int(start_y))
            x_r = min(vp_w, int(start_x + width))
            y_r = min(vp_h, int(start_y + height))

            # Absolute Screen-Koordinaten
            screen_x1 = vp_x + x_left
            screen_y1 = vp_y + y_left
            screen_x2 = vp_x + x_r
            screen_y2 = vp_y + y_r

            print(f"DEBUG: Ziel-Datei: {filepath}")
            print(f"DEBUG: Plot relativ Viewport: x={x_left}:{x_r}, y={y_left}:{y_r}")
            print(f"DEBUG: Screen absolut: ({screen_x1},{screen_y1}) -> ({screen_x2},{screen_y2})")
            print(f"DEBUG: Größe: {screen_x2 - screen_x1}x{screen_y2 - screen_y1}")

            # PIL ImageGrab mit absoluten Screen-Koordinaten
            img = ImageGrab.grab(bbox=(screen_x1, screen_y1, screen_x2, screen_y2))
            img.save(str(filepath))

            print(f"Plot-Screenshot gespeichert: {filepath}")

        except ImportError:
            print("ERROR: 'Pillow' nicht installiert. pip install pillow")
        except Exception as e:
            print(f"ERROR Plot-Screenshot: {e}")


    def save_full_gui(self, filename, target_folder):
        """Screenshot gesamtes GUI (Viewport)."""
        from datetime import datetime
        from pathlib import Path

        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        suffix = f"_{timestamp}.png"
        base = Path(filename).stem if filename else "GUI"
        filepath = Path(target_folder) / (base + suffix)

        try:
            import mss
            from PIL import Image

            vp_x, vp_y = dpg.get_viewport_pos()
            vp_w = dpg.get_viewport_client_width()
            vp_h = dpg.get_viewport_client_height()

            with mss.mss() as sct:
                monitor = {
                    "top": vp_y,
                    "left": vp_x,
                    "width": vp_w,
                    "height": vp_h
                }
                screenshot = sct.grab(monitor)
                img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")
                img.save(str(filepath))

            print(f"GUI-Screenshot: {filepath}")
        except Exception as e:
            print(f"ERROR GUI-Screenshot: {e}")
