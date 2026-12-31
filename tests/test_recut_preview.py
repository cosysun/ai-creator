import unittest

from scripts.recut_preview import filters


class RecutTest(unittest.TestCase):
    def test_ranges(self):
        graph = filters([[1, 20], [25, 50]], 10, 44)
        self.assertIn("between(n,1,19)+between(n,25,49)", graph)
        self.assertIn("atrim=start_sample=20000:end_sample=40000", graph)
        self.assertIn("between(n,10,43)", graph)
        self.assertIn("[a0][a1]concat=n=2:v=0:a=1", graph)

    def test_invalid_ranges(self):
        for ranges in ([], [[-1, 3]], [[1, 1]], [[1, 8], [7, 10]], [[1.5, 9]]):
            with self.subTest(ranges=ranges), self.assertRaises(ValueError):
                filters(ranges, 0, 1)

    def test_insert_bounds(self):
        for start, end in ((0, 11), (5, 5), (-1, 3), (3, 1)):
            with self.assertRaises(ValueError):
                filters([[10, 20]], start, end)
