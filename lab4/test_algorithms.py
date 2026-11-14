import math
import unittest

from raster_engine import LINE_ALGORITHMS, bresenham_circle, midpoint_ellipse, wu_line
from virtual_grid import VirtualGrid
from benchmark import make_lines


class Target:
    def __init__(self):
        self.points = {}

    def set_pixel(self, x, y, intensity=1.0):
        assert isinstance(x, int) and isinstance(y, int)
        assert 0 <= intensity <= 1
        if intensity > 0:
            self.points[x, y] = max(self.points.get((x, y), 0), intensity)


class RasterTests(unittest.TestCase):
    def test_lines_all_octants_and_degenerate(self):
        for name, algorithm in LINE_ALGORITHMS.items():
            for dx in range(-16, 17):
                for dy in range(-16, 17):
                    target = Target()
                    x0, y0 = -3, 2
                    algorithm(target, x0, y0, x0 + dx, y0 + dy)
                    points = target.points
                    self.assertIn((x0, y0), points, name)
                    self.assertIn((x0 + dx, y0 + dy), points, name)
                    major = max(abs(dx), abs(dy))
                    if major == 0:
                        self.assertEqual(len(points), 1, name)
                        continue
                    if name != 'Ву':
                        self.assertEqual(len(points), major + 1, name)
                    for x, y in points:
                        error = abs(dy * (x - x0) - dx * (y - y0)) / major
                        self.assertLessEqual(error, 1.000001 if name == 'Ву' else 0.500001,
                                             (name, dx, dy, x, y, error))

                    for x, y in points:
                        self.assertTrue(any((x + a, y + b) in points
                                            for a in (-1, 0, 1) for b in (-1, 0, 1)
                                            if a or b), (name, dx, dy))

    def test_wu_intensities(self):
        target = Target()
        wu_line(target, 0, 0, 8, 3)
        self.assertAlmostEqual(target.points[1, 0], 0.625)
        self.assertAlmostEqual(target.points[1, 1], 0.375)
        for x in range(1, 8):
            self.assertAlmostEqual(sum(v for (px, _), v in target.points.items() if px == x), 1)
        reverse = Target()
        wu_line(reverse, 8, 3, 0, 0)
        self.assertEqual(target.points, reverse.points)

    def test_circles(self):
        for radius in range(101):
            target = Target()
            bresenham_circle(target, 3, -2, radius)
            points = {(x - 3, y + 2) for x, y in target.points}
            for x, y in points:
                self.assertLessEqual(abs(math.hypot(x, y) - radius), 0.51)
                for p in ((-x, y), (x, -y), (y, x), (-y, -x)):
                    self.assertIn(p, points)
            self.assertIn((radius, 0), points)
            self.assertIn((0, radius), points)

    def test_ellipses(self):
        for a in range(1, 31):
            for b in range(1, 31):
                target = Target()
                midpoint_ellipse(target, 0, 0, a, b)
                points = target.points
                self.assertIn((a, 0), points, (a, b))
                self.assertIn((0, b), points, (a, b))
                for x, y in points:
                    self.assertIn((-x, y), points)
                    self.assertIn((x, -y), points)

                    nearest = (max(abs(x)-1, 0)/a)**2 + (max(abs(y)-1, 0)/b)**2
                    farthest = ((abs(x)+1)/a)**2 + ((abs(y)+1)/b)**2
                    self.assertLessEqual(nearest, 1.000001)
                    self.assertGreaterEqual(farthest, 0.999999)

    def test_grid(self):
        grid = VirtualGrid(3)
        grid.set_pixel(-3, 3, 0.4)
        self.assertEqual(grid.pixels[0][0], 0.4)
        grid.set_pixel(-3, 3, 0.2)
        self.assertEqual(grid.pixels[0][0], 0.4)
        grid.set_pixel(99, 99)
        grid.clear()
        self.assertFalse(any(any(row) for row in grid.pixels))

    def test_benchmark_octants(self):
        lines = make_lines(100000, 48)
        octants = {}
        for _, _, x, y in lines:
            self.assertEqual(max(abs(x), abs(y)), 48)
            key = (x > 0, y > 0, abs(x) > abs(y))
            octants[key] = octants.get(key, 0) + 1
        self.assertEqual(len(octants), 8)
        self.assertEqual(set(octants.values()), {12500})


if __name__ == '__main__':
    unittest.main()
