import unittest
import random
import numpy as np
from geometry import cohen,liang,hodgman,weiler,edges,cross
from spatial import generate,Quad

BOX = (-4,-3,4,3)


def area(r):
    return sum(cross(a,b) for a,b in edges(r))/2


class Tests(unittest.TestCase):
    def test_boundaries(self):
        for fn in (cohen,liang):
            for line,expected in [((-8,3,8,3),(-4,3,4,3)),((4,3,4,3),(4,3,4,3)),
                                  ((-7,0,0,7),(-4,3,-4,3)),((6,-6,6,6),None)]:
                result = fn(line,BOX,[0,0])
                if expected is None:
                    self.assertIsNone(result)
                else:
                    np.testing.assert_allclose(result,expected,atol=1e-7)

    def test_comparison(self):
        rng = random.Random(19)
        for _ in range(2000):
            line = [rng.uniform(-10,10) for _ in range(4)]
            a,b = [fn(line,BOX,[0,0]) for fn in (cohen,liang)]
            self.assertEqual(a is None,b is None)
            if a is not None:
                np.testing.assert_allclose(a,b,atol=1e-7)

    def test_polygons(self):
        square = [(-6,-5),(6,-5),(6,5),(-6,5)]
        hole = [(-2,-1),(2,-1),(2,1),(-2,1)]
        cases = [([square,hole],[-8,48]),
                 ([[(-5,-5),(5,-5),(5,4),(2,4),(2,-4),(-2,-4),(-2,4),(-5,4)]],[12,12]),
                 ([[(-5,-2),(5,2),(-5,2),(5,-2)]],[9.6,9.6]),
                 ([[(-7,0),(0,7),(7,0),(0,-7)]],[48]),
                 ([[(4,3),(5,3),(5,4)]],[])]
        for rings,expected in cases:
            np.testing.assert_allclose(sorted(area(r) for r in weiler(rings,BOX)),expected,atol=1e-7)
        self.assertAlmostEqual(area(hodgman(square,BOX)),48)

    def test_index(self):
        lines = generate(5000,60,19)
        expected = [p for s in lines if (p:=liang(s,BOX,[0,0])) is not None]
        for depth in (0,4,8):
            actual = Quad(lines,60,depth).visible(BOX)
            np.testing.assert_allclose(sorted(map(tuple,actual)),sorted(expected),atol=1e-7)


if __name__=='__main__':
    unittest.main()
