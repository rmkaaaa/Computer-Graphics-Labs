from threading import Event
from PySide6.QtCore import QObject, Signal, Slot
from algorithms.processing import process


class Cancelled(Exception):
    pass


class ProcessingWorker(QObject):
    finished = Signal(object, str)
    failed = Signal(str)
    done = Signal()

    def __init__(self, rgb, method, size, sigma, window, c):
        super().__init__()
        self.rgb = rgb
        self.method = method
        self.size = size
        self.sigma = sigma
        self.window = window
        self.c = c
        self._cancelled = Event()

    def cancel(self):
        self._cancelled.set()

    def _check_cancel(self):
        if self._cancelled.is_set():
            raise Cancelled()

    @Slot()
    def run(self):
        try:
            result, info = process(self.rgb, self.method, self.size, self.sigma,
                                   self.window, self.c, self._check_cancel)
            self._check_cancel()
            self.finished.emit(result, info)
        except Cancelled:
            self.failed.emit("Обработка остановлена")
        except Exception as exc:
            self.failed.emit(f"Ошибка обработки: {exc}")
        finally:
            self.done.emit()
