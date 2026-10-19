from pathlib import Path
import numpy as np
from PIL import Image, ImageOps
from PySide6.QtCore import Qt, QThread
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QComboBox, QSpinBox, QDoubleSpinBox, QFileDialog,
    QMessageBox, QGroupBox, QScrollArea, QFormLayout)
from worker import ProcessingWorker


METHODS = ["Усредняющий фильтр", "Гауссов фильтр", "Оцу (глобальный порог)",
           "Isodata (глобальный порог)", "Адаптивный порог (локальное среднее)"]


class OddSpinBox(QSpinBox):
    def stepBy(self, steps):
        value = self.value() + 2 * steps
        self.setValue(max(self.minimum(), min(self.maximum(), value)))

    def valueFromText(self, text):
        value = super().valueFromText(text)
        if value % 2 == 0:
            value += 1 if value < self.maximum() else -1
        return value

    def fixup(self, text):
        return str(self.valueFromText(text))


class ImageView(QScrollArea):
    def __init__(self, title):
        super().__init__()
        self.label = QLabel("Изображение не загружено")
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setMinimumSize(300, 250)
        self.label.setStyleSheet("background: #202530; color: #ddd;")
        self.setWidget(self.label)
        self.setWidgetResizable(True)
        self.title = title
        self.image = None

    def set_array(self, arr):
        self.image = np.ascontiguousarray(arr)
        self.refresh()

    def refresh(self):
        if self.image is None:
            return
        a = self.image
        h, w = a.shape[:2]
        if a.ndim == 2:
            q = QImage(a.data, w, h, a.strides[0], QImage.Format_Grayscale8).copy()
        else:
            q = QImage(a.data, w, h, a.strides[0], QImage.Format_RGB888).copy()
        pix = QPixmap.fromImage(q)
        self.label.setPixmap(pix.scaled(self.viewport().size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.refresh()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ПКГ — Лабораторная №3 — Вариант 7")
        self.resize(1200, 760)
        self.original = None
        self.result = None
        self.thread = None
        self.worker = None
        self.file_path = None

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setSpacing(10)
        header = QLabel("Обработка изображений: сглаживание и пороговые методы")
        header.setStyleSheet("font-size: 20px; font-weight: bold;")
        root.addWidget(header)

        toolbar = QHBoxLayout()
        self.open_btn = QPushButton("Открыть изображение")
        self.open_btn.clicked.connect(self.open_image)
        self.apply_btn = QPushButton("Применить")
        self.apply_btn.clicked.connect(self.apply)
        self.stop_btn = QPushButton("Остановить")
        self.stop_btn.clicked.connect(self.stop)
        self.stop_btn.setEnabled(False)
        self.save_btn = QPushButton("Сохранить результат")
        self.save_btn.clicked.connect(self.save_image)
        self.save_btn.setEnabled(False)
        for btn in (self.open_btn, self.apply_btn, self.stop_btn, self.save_btn):
            toolbar.addWidget(btn)
        toolbar.addStretch()
        root.addLayout(toolbar)

        options = QGroupBox("Параметры")
        form = QFormLayout(options)
        self.method = QComboBox()
        self.method.addItems(METHODS)
        self.method.currentIndexChanged.connect(self.update_controls)
        self.size = OddSpinBox()
        self.size.setRange(3, 51)
        self.size.setSingleStep(2)
        self.size.setValue(5)
        self.sigma = QDoubleSpinBox()
        self.sigma.setRange(0.1, 20.0)
        self.sigma.setSingleStep(0.1)
        self.sigma.setValue(1.2)
        self.window = OddSpinBox()
        self.window.setRange(3, 51)
        self.window.setSingleStep(2)
        self.window.setValue(21)
        self.c = QDoubleSpinBox()
        self.c.setRange(-100, 100)
        self.c.setValue(7)
        self.c.setSingleStep(1)
        form.addRow("Метод:", self.method)
        form.addRow("Размер ядра:", self.size)
        form.addRow("Sigma:", self.sigma)
        form.addRow("Окно адаптивного порога:", self.window)
        form.addRow("Константа C:", self.c)
        root.addWidget(options)

        pictures = QHBoxLayout()
        self.before = ImageView("Оригинал")
        self.after = ImageView("Результат")
        for title, widget in (("Оригинал", self.before), ("Результат", self.after)):
            col = QVBoxLayout()
            label = QLabel(title)
            label.setAlignment(Qt.AlignCenter)
            label.setStyleSheet("font-size: 15px; font-weight: bold;")
            col.addWidget(label)
            col.addWidget(widget)
            pictures.addLayout(col, 1)
        root.addLayout(pictures, 1)
        self.status = QLabel("Откройте изображение")
        root.addWidget(self.status)
        self.update_controls()

    def update_controls(self):
        method = self.method.currentText()
        smooth = method in METHODS[:2]
        self.size.setEnabled(smooth)
        self.sigma.setEnabled(method == METHODS[1])
        adaptive = method == METHODS[4]
        self.window.setEnabled(adaptive)
        self.c.setEnabled(adaptive)

    def open_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Открыть изображение", "",
                                               "Изображения (*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.gif *.webp);;Все файлы (*)")
        if not path:
            return
        try:
            with Image.open(path) as im:
                rgb = np.asarray(ImageOps.exif_transpose(im).convert("RGB"), dtype=np.uint8).copy()
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка", f"Не удалось открыть файл:\n{exc}")
            return
        self.file_path = path
        self.original = rgb
        self.result = None
        self.before.set_array(rgb)
        self.after.image = None
        self.after.label.clear()
        self.after.label.setText("Нажмите «Применить»")
        self.save_btn.setEnabled(False)
        self.status.setText(f"{Path(path).name}: {rgb.shape[1]}×{rgb.shape[0]}")

    def apply(self):
        if self.original is None:
            QMessageBox.information(self, "Нет изображения", "Сначала откройте изображение")
            return
        if self.thread is not None:
            return
        self.size.interpretText()
        self.window.interpretText()
        self.thread = QThread(self)
        self.worker = ProcessingWorker(self.original.copy(), self.method.currentText(),
                                       self.size.value(), self.sigma.value(),
                                       self.window.value(), self.c.value())
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(self.on_result)
        self.worker.failed.connect(self.on_error)
        self.worker.done.connect(self.thread.quit)
        self.worker.done.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)
        self.thread.finished.connect(self.on_thread_finished)
        self.apply_btn.setEnabled(False)
        self.open_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.method.setEnabled(False)
        self.size.setEnabled(False)
        self.sigma.setEnabled(False)
        self.window.setEnabled(False)
        self.c.setEnabled(False)
        self.save_btn.setEnabled(False)
        self.status.setText("Обработка выполняется...")
        self.thread.start()

    def on_result(self, arr, info):
        self.result = arr
        self.after.set_array(arr)
        self.save_btn.setEnabled(True)
        self.status.setText(f"Готово. {info}")

    def on_error(self, message):
        self.status.setText(message)

    def on_thread_finished(self):
        self.thread = None
        self.worker = None
        self.open_btn.setEnabled(True)
        self.apply_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.method.setEnabled(True)
        self.update_controls()

    def stop(self):
        if self.worker is not None:
            self.worker.cancel()
            self.stop_btn.setEnabled(False)
            self.status.setText("Остановка после текущего этапа...")

    def save_image(self):
        if self.result is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить результат", "result.png",
                                               "PNG (*.png);;JPEG (*.jpg);;BMP (*.bmp)")
        if not path:
            return
        try:
            Image.fromarray(self.result).save(path)
            self.status.setText(f"Сохранено: {path}")
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка", str(exc))

    def closeEvent(self, event):
        if self.thread is not None:
            self.stop()
            QMessageBox.information(self, "Идёт обработка", "Дождитесь остановки обработки")
            event.ignore()
        else:
            event.accept()
