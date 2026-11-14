import csv
import json
import platform
import random
import statistics
import sys
from pathlib import Path
from time import perf_counter

from raster_engine import LINE_ALGORITHMS, bresenham_circle
from virtual_grid import VirtualGrid


def make_lines(count, length, seed=42):


    rng = random.Random(seed)
    result = []
    for i in range(count):
        x, y = length, rng.randint(1, length - 1)
        octant = i % 8
        if octant % 2:
            x, y = y, x
        if octant in (2, 3, 4, 5):
            x = -x
        if octant in (4, 5, 6, 7):
            y = -y
        result.append((0, 0, x, y))
    rng.shuffle(result)
    return result


def make_circles(count, max_radius, seed=42):
    rng = random.Random(seed)
    return [(0, 0, rng.randint(1, max_radius)) for _ in range(count)]


def run_benchmark(progress=lambda message: None, repeats=3):
    rows = []
    grid = VirtualGrid(100)

    line_cases = [(10000, 48), (50000, 48), (100000, 48),
                  (100000, 16), (100000, 96)]
    circle_cases = [(5000, 24), (25000, 24), (50000, 24),
                    (50000, 8), (50000, 48)]
    for kind, cases in [('line', line_cases), ('circle', circle_cases)]:
        algorithms = (list(LINE_ALGORITHMS.items()) if kind == 'line'
                      else [('Брезенхем — окружность', bresenham_circle)])
        for count, size in cases:
            data = (make_lines(count, size) if kind == 'line'
                    else make_circles(count, size))
            samples = {name: [] for name, _ in algorithms}
            for name, algorithm in algorithms:
                for args in data[:100]:
                    algorithm(grid, *args)
            for repeat in range(repeats):

                order = algorithms[repeat % len(algorithms):] + algorithms[:repeat % len(algorithms)]
                for name, algorithm in order:
                    progress('{}: {}, размер {}, {} шт., повтор {}/{}'.format(
                        kind, name, size, count, repeat + 1, repeats))
                    grid.clear()
                    start = perf_counter()
                    for args in data:
                        algorithm(grid, *args)
                    elapsed = perf_counter() - start
                    samples[name].append(elapsed)
            for name, _ in algorithms:
                values = samples[name]
                rows.append({'kind': kind, 'algorithm': name, 'count': count,
                             'size': size, 'seconds': statistics.median(values),
                             'samples': values})
    return rows


def save_results(rows, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / 'benchmark.csv').open('w', encoding='utf-8-sig', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['kind', 'algorithm', 'count', 'size', 'median_seconds', 'samples_seconds'])
        for row in rows:
            writer.writerow([row['kind'], row['algorithm'], row['count'], row['size'],
                             row['seconds'], ';'.join(map(str, row['samples']))])
    info = {'python': sys.version, 'platform': platform.platform(),
            'processor': platform.processor(), 'seed': 42,
            'timer': 'time.perf_counter', 'grid': '201 x 201',
            'method': 'Median of 3 runs; input generation, clear and UI excluded',
            'rows': rows}
    (directory / 'benchmark.json').write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding='utf-8')


def make_figure(rows):
    from matplotlib.figure import Figure
    figure = Figure(figsize=(12, 8), layout='constrained')
    axes = figure.subplots(2, 2)
    settings = [('line', 'count', 48, 'Отрезки: зависимость от количества', 'Количество отрезков'),
                ('line', 'size', 100000, 'Отрезки: зависимость от длины', 'Длина по ведущей оси'),
                ('circle', 'count', 24, 'Окружности: зависимость от количества', 'Количество окружностей'),
                ('circle', 'size', 50000, 'Окружности: зависимость от радиуса', 'Максимальный радиус')]
    for ax, (kind, key, fixed, title, xlabel) in zip(axes.flat, settings):
        other = 'size' if key == 'count' else 'count'
        selected = [r for r in rows if r['kind'] == kind and r[other] == fixed]
        names = list(dict.fromkeys(r['algorithm'] for r in selected))
        for name in names:
            values = sorted([r for r in selected if r['algorithm'] == name], key=lambda r: r[key])
            ax.plot([r[key] for r in values], [r['seconds'] for r in values], 'o-', label=name)
        ax.set(title=title, xlabel=xlabel, ylabel='Время, с (медиана 3 запусков)')
        ax.grid(True, alpha=0.3)
        ax.legend(fontsize=7)
        ax.ticklabel_format(style='plain', axis='x')
    return figure


def save_figure(rows, directory):
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    figure = make_figure(rows)
    FigureCanvasAgg(figure)
    figure.savefig(Path(directory) / 'benchmark.png', dpi=150)
    return figure


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Полный бенчмарк ЛР4')
    parser.add_argument('--output', default='results')
    args = parser.parse_args()
    results = run_benchmark(lambda message: print(message, flush=True))
    save_results(results, args.output)
    save_figure(results, args.output)
    print('Результаты сохранены:', args.output)
