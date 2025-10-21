import numpy as np
import dearpygui.dearpygui as dpg
from datetime import datetime
from pathlib import Path
from config import OUTPUT_PATH


class ExportManager:
    """
    Verwaltet Screenshot-Export.
    Bietet zwei Methoden:
     - save_plot_screenshot(): Export in DEFAULT-Ordner
     - save_plot_screenshot_to_folder(): Export in beliebigen Ordner
    """

    def __init__(self, out_dir: Path = OUTPUT_PATH):
        self.out_dir = out_dir
        out_dir.mkdir(exist_ok=True)
        self._file = ""
        self._x_left = self._y_left = self._x_span = self._y_span = 0

    def save_plot_screenshot(self, plot_tag: str, filename: str = None):
        """
        Exportiert Screenshot in self.out_dir.
        """
        # Zeitstempel und Dateiname
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        suffix = f"_{timestamp}.png"
        base = Path(filename).stem if filename and filename.strip() else "capture"
        self._file = str(self.out_dir / (base + suffix))

        # Debug
        print(f"DEBUG: Ziel-Datei: {self._file}")

        # Plot-Koordinaten
        try:
            start_x, start_y = dpg.get_item_pos(plot_tag)
            width, height = dpg.get_item_rect_size(plot_tag)
        except Exception as e:
            print(f"ERROR: Plot '{plot_tag}' nicht gefunden: {e}")
            return

        vw, vh = dpg.get_viewport_client_width(), dpg.get_viewport_client_height()
        self._x_left = int(np.clip(start_x, 0, vw - 1))
        self._y_left = int(np.clip(start_y, 0, vh - 1))
        x_r = int(np.clip(start_x + width, self._x_left + 1, vw))
        y_r = int(np.clip(start_y + height, self._y_left + 1, vh))
        self._x_span, self._y_span = x_r - self._x_left, y_r - self._y_left

        print(f"DEBUG: Crop: x={self._x_left}:{x_r}, y={self._y_left}:{y_r}")
        print(f"DEBUG: Span: {self._x_span}x{self._y_span}")

        dpg.output_frame_buffer(callback=self._framebuffer_callback)

    def save_plot_screenshot_to_folder(
        self,
        plot_tag: str,
        filename: str = None,
        target_folder: Path = None
    ):
        """
        Exportiert Screenshot in target_folder (oder self.out_dir).
        """
        # Zielordner bestimmen
        dest = Path(target_folder) if target_folder else self.out_dir
        dest.mkdir(exist_ok=True)

        # Zeitstempel und Dateiname
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        suffix = f"_{timestamp}.png"
        base = Path(filename).stem if filename and filename.strip() else "capture"
        self._file = str(dest / (base + suffix))

        # Debug
        print(f"DEBUG: Ziel-Datei: {self._file}")

        # Plot-Koordinaten wie oben
        try:
            start_x, start_y = dpg.get_item_pos(plot_tag)
            width, height = dpg.get_item_rect_size(plot_tag)
        except Exception as e:
            print(f"ERROR: Plot '{plot_tag}' nicht gefunden: {e}")
            return

        vw, vh = dpg.get_viewport_client_width(), dpg.get_viewport_client_height()
        self._x_left = int(np.clip(start_x, 0, vw - 1))
        self._y_left = int(np.clip(start_y, 0, vh - 1))
        x_r = int(np.clip(start_x + width, self._x_left + 1, vw))
        y_r = int(np.clip(start_y + height, self._y_left + 1, vh))
        self._x_span, self._y_span = x_r - self._x_left, y_r - self._y_left

        print(f"DEBUG: Crop: x={self._x_left}:{x_r}, y={self._y_left}:{y_r}")
        print(f"DEBUG: Span: {self._x_span}x{self._y_span}")

        dpg.output_frame_buffer(callback=self._framebuffer_callback)

    def _framebuffer_callback(self, sender, data):
        """
        Callback für beide Export-Methoden:
        Schneidet Framebuffer auf gespeicherte Koordinaten zu.
        """
        try:
            w, h = data.get_width(), data.get_height()
            total = w * h * 4
            img = np.frombuffer(data, dtype=np.float32, count=total).reshape(h, w, 4)

            # Bounds-validiertes Cropping
            y0 = max(0, min(self._y_left, h - 1))
            x0 = max(0, min(self._x_left, w - 1))
            y1 = max(y0 + 1, min(y0 + self._y_span, h))
            x1 = max(x0 + 1, min(x0 + self._x_span, w))
            crop = img[y0:y1, x0:x1, :]

            print(f"DEBUG: Final Crop Size: {crop.shape[1]}x{crop.shape[0]}")

            flat = (crop * 255).astype(np.uint8).flatten()
            dpg.save_image(self._file, crop.shape[1], crop.shape[0], flat)
            print(f"Screenshot gespeichert: {self._file}")
        except Exception as e:
            print(f"ERROR im Callback: {e}")
