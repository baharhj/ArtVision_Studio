"""تست‌های خودکار هسته برنامه.

اجرا از پوشه پروژه:  python -m unittest discover -s tests -v
"""
import os
import sys
import tempfile
import unittest

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

import make_samples as samples                                   # noqa: E402
from core import geometry, report_generator                      # noqa: E402
from core.history import HistoryManager, make_record             # noqa: E402
from core.image_loader import load_image, save_image, ImageLoadError   # noqa: E402
from core.preprocessing import PreprocessSettings                # noqa: E402
from core.shape_detector import DetectionSettings, analyze       # noqa: E402


def counts(image, pre=None, det=None):
    result = analyze(image, pre or PreprocessSettings(), det or DetectionSettings())
    c = result.counts()
    return c["circle"], c["rectangle"], c["triangle"], c["star"]


class GeometryTests(unittest.TestCase):
    def setUp(self):
        self.square = np.array([[0, 0], [10, 0], [10, 10], [0, 10]])

    def test_square(self):
        self.assertAlmostEqual(geometry.perimeter(self.square), 40)
        self.assertAlmostEqual(geometry.polygon_area(self.square), 100)
        self.assertEqual(geometry.centroid(self.square), (5.0, 5.0))
        self.assertEqual(geometry.bounding_box(self.square), (0, 0, 11, 11))

    def test_hull_ignores_inner_point(self):
        points = np.vstack([self.square, [[5, 5]]])
        self.assertEqual(len(geometry.convex_hull(points)), 4)


class DetectionTests(unittest.TestCase):
    """ترتیب اعداد: دایره، مستطیل، مثلث، ستاره."""

    def test_basic(self):
        self.assertEqual(counts(samples.basic()), (1, 2, 1, 1))

    def test_color_poster(self):
        self.assertEqual(counts(samples.poster_colors(), PreprocessSettings(method="color")),
                         (2, 2, 2, 1))

    def test_noisy(self):
        self.assertEqual(counts(samples.noisy()), (1, 2, 1, 1))

    def test_different_sizes(self):
        self.assertEqual(counts(samples.different_sizes()), (4, 3, 1, 2))

    def test_dark_background(self):
        self.assertEqual(counts(samples.dark_background()), (1, 1, 1, 1))

    def test_tricky_shapes_are_rejected(self):
        # فقط دایره توخالی باید شناسایی شود
        self.assertEqual(counts(samples.tricky()), (1, 0, 0, 0))

    def test_every_method_on_basic(self):
        for method in ("otsu", "color", "binary", "adaptive", "canny"):
            with self.subTest(method=method):
                self.assertEqual(counts(samples.basic(), PreprocessSettings(method=method)),
                                 (1, 2, 1, 1))

    def test_every_filter(self):
        for name in ("gaussian", "median", "mean", "bilateral", "none"):
            with self.subTest(filter=name):
                self.assertEqual(counts(samples.basic(), PreprocessSettings(filter_type=name)),
                                 (1, 2, 1, 1))

    def test_blank_images(self):
        for value in (0, 128, 255):
            blank = np.full((200, 300, 3), value, np.uint8)
            for method in ("otsu", "color", "canny"):
                self.assertEqual(counts(blank, PreprocessSettings(method=method)), (0, 0, 0, 0))

    def test_min_area_and_disabled_type(self):
        self.assertEqual(counts(samples.basic(), det=DetectionSettings(min_area=10**6)),
                         (0, 0, 0, 0))
        det = DetectionSettings()
        det.enabled["rectangle"] = False
        self.assertEqual(counts(samples.basic(), det=det), (1, 0, 1, 1))

    def test_large_image_coordinates(self):
        import cv2
        big = cv2.resize(samples.basic(), (2700, 1800))
        result = analyze(big, PreprocessSettings(), DetectionSettings())
        circle = next(s for s in result.shapes if s.kind == "circle")
        self.assertLess(abs(circle.center[0] - 450), 6)
        self.assertLess(abs(circle.width - 540), 10)

    def test_measurements(self):
        result = analyze(samples.basic(), PreprocessSettings(), DetectionSettings())
        circle = next(s for s in result.shapes if s.kind == "circle")    # مرکز 150,160 شعاع 90
        self.assertLess(abs(circle.area - np.pi * 90 ** 2) / (np.pi * 90 ** 2), 0.03)
        self.assertLess(abs(circle.perimeter - 2 * np.pi * 90) / (2 * np.pi * 90), 0.05)
        self.assertLess(abs(circle.center[0] - 150), 2)
        self.assertLess(abs(circle.center[1] - 160), 2)


class FileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.dir = self.temp.name

    def tearDown(self):
        self.temp.cleanup()

    def path(self, name):
        return os.path.join(self.dir, name)

    def test_invalid_inputs(self):
        with open(self.path("bad.png"), "w") as f:
            f.write("not an image")
        open(self.path("empty.jpg"), "w").close()
        with open(self.path("a.gif"), "w") as f:
            f.write("x")
        save_image(self.path("tiny.png"), np.zeros((5, 5, 3), np.uint8))
        for name in ("bad.png", "empty.jpg", "a.gif", "tiny.png", "missing.png"):
            with self.subTest(name=name), self.assertRaises(ImageLoadError):
                load_image(self.path(name))

    def test_persian_name_all_formats(self):
        for extension in ("png", "jpg", "jpeg", "bmp"):
            path = self.path(f"پوستر.{extension}")
            save_image(path, samples.basic())
            self.assertEqual(load_image(path).width, 900)

    def test_history_and_reports(self):
        save_image(self.path("a.png"), samples.basic())
        loaded = load_image(self.path("a.png"))
        result = analyze(loaded.bgr, PreprocessSettings(), DetectionSettings())
        history = HistoryManager(self.path("history"))
        history.add(make_record(loaded, result, {}), result.annotated)
        with open(self.path("history/broken.json"), "w") as f:
            f.write("{")
        stats = history.statistics()
        self.assertEqual((stats["images"], stats["shapes"]), (1, 5))
        paths = report_generator.export_all(stats["last"], result.annotated,
                                            self.path("r"), self.path("i"))
        self.assertTrue(all(os.path.getsize(p) > 0 for p in paths))
        with open(paths[1], encoding="utf-8-sig") as f:
            self.assertEqual(len(f.readlines()), 6)
        history.clear()
        self.assertEqual(history.statistics()["images"], 0)


if __name__ == "__main__":
    unittest.main()
