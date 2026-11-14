import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from time import perf_counter

from benchmark import run_benchmark, save_results, save_figure
from grid_painter import GridPainter
from raster_engine import ALGORITHMS, LINE_ALGORITHMS
from virtual_grid import VirtualGrid


class Application:
    def __init__(self, root):
        self.root = root
        root.title('Лабораторная работа 4 — растровые алгоритмы')
        root.geometry('1100x780')
        root.minsize(900, 650)
        self.grid = VirtualGrid(100)
        self.messages = queue.Queue()
        self.busy = False
        self.rows = None
        self.figure = None
        self.chart = None
        self.result_directory = None
        self.tabs = ttk.Notebook(root)
        self.tabs.pack(fill='both', expand=True)
        drawing = ttk.Frame(self.tabs, padding=8)
        performance = ttk.Frame(self.tabs, padding=8)
        self.tabs.add(drawing, text='Растеризация')
        self.tabs.add(performance, text='Бенчмарк')
        controls = ttk.Frame(drawing)
        controls.pack(fill='x')
        ttk.Label(controls, text='Алгоритм:').pack(side='left')
        self.algorithm = tk.StringVar(value='Брезенхем — отрезок')
        selector = ttk.Combobox(controls, textvariable=self.algorithm,
                               values=list(ALGORITHMS), state='readonly', width=30)
        selector.pack(side='left', padx=6)
        selector.bind('<<ComboboxSelected>>', self.update_fields)
        ttk.Button(controls, text='Построить', command=self.build).pack(side='left', padx=4)
        ttk.Button(controls, text='Очистить', command=self.clear).pack(side='left')
        ttk.Button(controls, text='Весь рисунок', command=self.fit).pack(side='left', padx=4)
        self.field_frame = ttk.Frame(drawing)
        self.field_frame.pack(fill='x', pady=8)
        self.values = {name: tk.StringVar(value=str(value)) for name, value in
                       [('x1', 0), ('y1', 0), ('x2', 12), ('y2', 5),
                        ('r', 8), ('a', 12), ('b', 6)]}
        self.update_fields()
        zoom = ttk.Frame(drawing)
        zoom.pack(fill='x')
        ttk.Label(zoom, text='Масштаб:').pack(side='left')
        self.zoom = tk.DoubleVar(value=18)
        ttk.Scale(zoom, from_=2, to=40, variable=self.zoom,
                  command=self.change_zoom).pack(side='left', fill='x', expand=True, padx=8)
        ttk.Label(zoom, text='Перетаскивание мышью — сдвиг сетки').pack(side='right')
        self.canvas = tk.Canvas(drawing, background='white', highlightthickness=1,
                                highlightbackground='#bbbbbb')
        self.canvas.pack(fill='both', expand=True, pady=8)
        self.painter = GridPainter(self.canvas, self.grid)
        self.canvas.bind('<Configure>', lambda event: self.painter.draw())
        self.canvas.bind('<ButtonPress-1>', self.start_drag)
        self.canvas.bind('<B1-Motion>', self.drag)
        self.canvas.bind('<Motion>', self.inspect_pixel)
        self.status = tk.StringVar(value='Введите координаты и нажмите «Построить».')
        ttk.Label(drawing, textvariable=self.status).pack(anchor='w')
        self.pixel_info = tk.StringVar(value='')
        ttk.Label(drawing, textvariable=self.pixel_info).pack(anchor='w')
        ttk.Label(drawing, text='Целые (x, y) — центры клеток. X направлена вправо, Y вверх. '
                  'Растр: от −100 до 100. Серый цвет показывает интенсивность Ву.').pack(anchor='w')
        toolbar = ttk.Frame(performance)
        toolbar.pack(fill='x')
        self.run_button = ttk.Button(toolbar, text='Запустить полный бенчмарк', command=self.start_benchmark)
        self.run_button.pack(side='left')
        self.save_button = ttk.Button(toolbar, text='Сохранить CSV, JSON и графики',
                                     command=self.export, state='disabled')
        self.save_button.pack(side='left', padx=8)
        ttk.Label(performance, text='До 100 000 отрезков во всех 8 октантах и 50 000 окружностей. '
                  '3 повтора; медиана; без UI и генерации исходных данных.').pack(anchor='w', pady=6)
        self.progress = tk.StringVar(value='Полный тест занимает несколько минут. Во время теста не нагружайте компьютер.')
        ttk.Label(performance, textvariable=self.progress).pack(anchor='w')
        self.chart_frame = ttk.Frame(performance)
        self.chart_frame.pack(fill='both', expand=True)
        root.after(150, self.build)
        root.after(150, self.poll)

    def update_fields(self, event=None):
        for widget in self.field_frame.winfo_children():
            widget.destroy()
        name = self.algorithm.get()
        fields = [('x1', 'x₁'), ('y1', 'y₁'), ('x2', 'x₂'), ('y2', 'y₂')]
        if 'окружность' in name:
            fields = [('x1', 'Центр X'), ('y1', 'Центр Y'), ('r', 'Радиус')]
        elif 'эллипс' in name:
            fields = [('x1', 'Центр X'), ('y1', 'Центр Y'), ('a', 'Полуось a'), ('b', 'Полуось b')]
        self.active_fields = [key for key, _ in fields]
        for key, label in fields:
            ttk.Label(self.field_frame, text=label).pack(side='left', padx=(6, 3))
            ttk.Entry(self.field_frame, textvariable=self.values[key], width=7).pack(side='left')

    def get_parameters(self):
        values = [int(self.values[key].get()) for key in self.active_fields]
        if any(abs(value) > 100 for value in values):
            raise ValueError('Все координаты и размеры должны быть в диапазоне −100…100.')
        if self.algorithm.get() not in LINE_ALGORITHMS:
            x, y = values[:2]
            a, b = (values[2], values[2]) if len(values) == 3 else values[2:]
            if a < 0 or b < 0:
                raise ValueError('Радиус и полуоси должны быть неотрицательными.')
            if abs(x) + a > 100 or abs(y) + b > 100:
                raise ValueError('Фигура должна целиком помещаться в растр −100…100.')
        return values

    def build(self):
        if self.busy:
            return
        try:
            values = self.get_parameters()
        except ValueError as error:
            messagebox.showerror('Проверьте ввод', str(error))
            return
        self.grid.clear()
        start = perf_counter()
        ALGORITHMS[self.algorithm.get()](self.grid, *values)
        elapsed = perf_counter() - start
        self.painter.draw()
        count = sum(value > 0 for row in self.grid.pixels for value in row)
        self.status.set('{}: {} пикселей; один запуск {:.3f} мс. Для сравнения времени используйте бенчмарк.'.format(
            self.algorithm.get(), count, elapsed * 1000))

    def clear(self):
        self.grid.clear()
        self.painter.draw()
        self.status.set('Растр очищен.')

    def change_zoom(self, value):
        if hasattr(self, 'painter'):
            self.painter.scale = float(value)
            self.painter.draw()

    def fit(self):
        points = [(column - 100, 100 - row) for row, values in enumerate(self.grid.pixels)
                  for column, value in enumerate(values) if value > 0]
        if not points:
            return
        xs, ys = zip(*points)
        scale = min(40, (self.canvas.winfo_width() - 70) / (max(xs) - min(xs) + 3),
                    (self.canvas.winfo_height() - 70) / (max(ys) - min(ys) + 3))
        self.painter.offset_x = -(max(xs) + min(xs)) * scale / 2
        self.painter.offset_y = (max(ys) + min(ys)) * scale / 2
        self.zoom.set(scale)
        self.change_zoom(scale)

    def start_drag(self, event):
        self.drag_position = (event.x, event.y)

    def drag(self, event):
        x, y = self.drag_position
        self.painter.offset_x += event.x - x
        self.painter.offset_y += event.y - y
        self.drag_position = (event.x, event.y)
        self.painter.draw()

    def inspect_pixel(self, event):
        x, y = self.painter.coordinates(event.x, event.y)
        if abs(x) <= 100 and abs(y) <= 100:
            alpha = self.grid.pixels[100 - y][x + 100]
            self.pixel_info.set('Пиксель ({}, {}), интенсивность α = {:.4f}'.format(x, y, alpha))

    def start_benchmark(self):
        if self.busy:
            return
        try:
            import matplotlib
        except ImportError:
            messagebox.showerror('Нет Matplotlib', 'Установите зависимости: python -m pip install -r requirements.txt')
            return
        directory = filedialog.askdirectory(title='Папка для результатов бенчмарка')
        if not directory:
            return
        self.result_directory = Path(directory)
        self.busy = True
        self.run_button.configure(state='disabled')
        self.save_button.configure(state='disabled')
        self.progress.set('Подготовка исходных данных…')
        threading.Thread(target=self.worker, daemon=True).start()

    def worker(self):
        try:
            rows = run_benchmark(lambda text: self.messages.put(('progress', text)))
            save_results(rows, self.result_directory)
            self.messages.put(('done', rows))
        except Exception as error:
            self.messages.put(('error', str(error)))

    def poll(self):
        try:
            while True:
                kind, value = self.messages.get_nowait()
                if kind == 'progress':
                    self.progress.set(value)
                else:
                    self.busy = False
                    self.run_button.configure(state='normal')
                    if kind == 'error':
                        self.progress.set('Ошибка: ' + value)
                    else:
                        self.rows = value
                        self.save_button.configure(state='normal')
                        try:
                            self.show_chart()
                            self.progress.set('Готово. CSV, JSON и benchmark.png сохранены в ' + str(self.result_directory))
                        except Exception as error:
                            self.progress.set('CSV и JSON сохранены. Ошибка построения графика: ' + str(error))
        except queue.Empty:
            pass
        self.root.after(150, self.poll)

    def show_chart(self):
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
        for widget in self.chart_frame.winfo_children():
            widget.destroy()
        self.figure = save_figure(self.rows, self.result_directory)
        self.chart = FigureCanvasTkAgg(self.figure, self.chart_frame)
        self.chart.draw()
        self.chart.get_tk_widget().pack(fill='both', expand=True)

    def export(self):
        directory = filedialog.askdirectory(title='Сохранить результаты')
        if directory:
            try:
                save_results(self.rows, directory)
                save_figure(self.rows, directory)
                messagebox.showinfo('Сохранено', 'CSV, JSON и benchmark.png сохранены.')
            except OSError as error:
                messagebox.showerror('Ошибка сохранения', str(error))


if __name__ == '__main__':
    window = tk.Tk()
    Application(window)
    window.mainloop()
