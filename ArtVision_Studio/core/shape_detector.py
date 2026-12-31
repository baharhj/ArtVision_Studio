import math
from dataclasses import dataclass, field

import cv2
import numpy as np

from core import geometry
from core.preprocessing import BORDER, run_pipeline
from core.shape_analyzer import extract_features, similarity

SHAPE_TYPES = ("circle", "rectangle", "triangle", "star")
SHAPE_NAMES = {"circle": "دایره", "rectangle": "مستطیل", "triangle": "مثلث", "star": "ستاره"}
# رنگ‌ها به ترتیب BGR
SHAPE_COLORS = {"circle": (60, 160, 40), "rectangle": (220, 90, 30),
                "triangle": (20, 120, 240), "star": (170, 40, 190)}
MIN_CONTRAST_LEVEL = 0.999   # کانتوری که تقریبا کل تصویر است، شکل حساب نمی‌شود


@dataclass
class DetectionSettings:
    min_area: int = 400                 # بر حسب پیکسل تصویر اصلی
    epsilon_percent: float = 2.0        # دقت تقریب چندضلعی (درصد محیط)
    min_similarity: float = 0.85
    enabled: dict = field(default_factory=lambda: {t: True for t in SHAPE_TYPES})

    def to_dict(self):
        return {"min_area": self.min_area, "epsilon_percent": self.epsilon_percent,
                "min_similarity": self.min_similarity, "enabled": dict(self.enabled)}


@dataclass
class Shape:
    number: int
    kind: str
    center: tuple
    bbox: tuple
    width: int
    height: int
    area: float
    perimeter: float
    vertices: object            # برای دایره None
    similarity: float           # درصد
    circularity: float
    note: str
    contour: np.ndarray

    @property
    def name(self):
        return SHAPE_NAMES[self.kind]


@dataclass
class AnalysisResult:
    shapes: list
    stages: list
    annotated: np.ndarray
    rejected: int               # کانتورهایی که با هیچ شکلی مطابقت نداشتند

    def counts(self):
        counts = {t: 0 for t in SHAPE_TYPES}
        for shape in self.shapes:
            counts[shape.kind] += 1
        return counts


def _match_star(f):
    """ستاره: رأس‌ها یکی در میان محدب و مقعر، و نوک‌ها دورتر از فرورفتگی‌ها."""
    poly = f.polygon
    n = len(poly)
    if n < 8 or n > 16 or n % 2 or not 0.25 <= f.solidity <= 0.80:
        return None
    signs = geometry.turn_signs(poly)
    if np.any(signs == 0) or np.any(signs == np.roll(signs, 1)):
        return None
    center = np.array(f.center)
    radius = np.linalg.norm(poly - center, axis=1)
    even, odd = radius[0::2], radius[1::2]
    start = 0 if even.mean() > odd.mean() else 1
    outer, inner = radius[start::2], radius[1 - start::2]
    if outer.mean() < 1.35 * inner.mean():
        return None
    if outer.std() / outer.mean() > 0.22 or inner.std() / inner.mean() > 0.30:
        return None

    # ساخت ستاره ایده‌آل با همان تعداد پر، شعاع‌ها و زاویه
    tips = n // 2
    step = 2 * math.pi / tips
    tip_vectors = poly[start::2] - center
    angles = np.arctan2(tip_vectors[:, 1], tip_vectors[:, 0])
    phase = angles - step * np.round((angles - angles[0]) / step)
    base = math.atan2(np.sin(phase).mean(), np.cos(phase).mean())
    ideal = []
    for i in range(tips):
        for r, a in ((outer.mean(), base + i * step), (inner.mean(), base + (i + 0.5) * step)):
            ideal.append(center + r * np.array([math.cos(a), math.sin(a)]))
    return similarity(f, ideal_polygon=np.array(ideal)), f"{tips} پر"


def _match_triangle(f):
    if len(f.polygon) != 3 or f.solidity < 0.90:
        return None
    if geometry.interior_angles(f.polygon).min() < 12:      # تقریبا خط است
        return None
    return similarity(f, ideal_polygon=f.polygon), ""


def _match_rectangle(f):
    if len(f.polygon) != 4 or f.solidity < 0.90 or f.rectangularity < 0.85:
        return None
    if np.abs(geometry.interior_angles(f.polygon) - 90).max() > 15:
        return None
    ratio = f.rect_long / max(f.rect_short, 1)
    note = "مربع" if ratio <= 1.08 else f"نسبت ابعاد {ratio:.2f}"
    return similarity(f, ideal_polygon=f.rect_corners), note


def _match_circle(f):
    if len(f.polygon) < 5 or f.solidity < 0.92 or f.circularity < 0.82:
        return None
    if f.radial_cv > 0.035 or f.rect_long / max(f.rect_short, 1) > 1.12:
        return None
    radius = math.sqrt(f.area / math.pi)
    return similarity(f, ideal_circle=(f.center, radius)), f"گردی {f.circularity:.2f}"


MATCHERS = (("star", _match_star), ("triangle", _match_triangle),
            ("rectangle", _match_rectangle), ("circle", _match_circle))


def classify(features, min_similarity):
    """نوع شکل را برمی‌گرداند یا None اگر هیچ قاعده‌ای برقرار نباشد."""
    for kind, matcher in MATCHERS:
        match = matcher(features)
        if match is None:
            continue
        score, note = match
        # ستاره گوشه‌های تیز دارد و خطای پیکسلی آن بیشتر است
        needed = min_similarity - 0.08 if kind == "star" else min_similarity
        if score >= needed:
            return kind, score, note
    return None


def _outer_contours(mask):
    """کانتورهای مرز بیرونی نواحی سفید (سطح زوج درخت)، حتی داخل یک قاب."""
    contours, hierarchy = cv2.findContours(mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    if hierarchy is None:
        return []
    parents = hierarchy[0][:, 3]
    result = []
    for index, contour in enumerate(contours):
        depth, parent = 0, parents[index]
        while parent != -1:
            depth, parent = depth + 1, parents[parent]
        if depth % 2 == 0:
            result.append(contour)
    return result


def _remove_duplicates(shapes):
    """یک خط دور ضخیم در حالت Canny دو لبه (داخلی و بیرونی) دارد؛ فقط بزرگ‌تر می‌ماند."""
    kept = []
    for shape in sorted(shapes, key=lambda s: -s.area):
        duplicate = any(
            other.kind == shape.kind and shape.area > 0.7 * other.area
            and math.dist(other.center, shape.center) < 0.05 * max(other.width, other.height)
            for other in kept)
        if not duplicate:
            kept.append(shape)
    return kept


def detect_shapes(mask, scale, settings, image_shape):
    """اشکال را از ماسک دودویی استخراج می‌کند؛ مختصات نسبت به تصویر اصلی است."""
    image_area = image_shape[0] * image_shape[1]
    shapes, rejected = [], 0
    for contour in _outer_contours(mask):
        contour = contour - BORDER                                  # حذف اثر حاشیه
        area = cv2.contourArea(contour) / (scale * scale)
        if area < max(settings.min_area, 30) or area > image_area * MIN_CONTRAST_LEVEL:
            continue
        original = np.round(contour / scale).astype(np.int32)       # برگشت به اندازه اصلی
        features = extract_features(original, settings.epsilon_percent / 100.0)
        match = classify(features, settings.min_similarity)
        if match is None:
            rejected += 1
            continue
        kind, score, note = match
        if not settings.enabled.get(kind, True):
            continue
        _, _, w, h = features.bbox
        shapes.append(Shape(
            number=0, kind=kind,
            center=(int(round(features.center[0])), int(round(features.center[1]))),
            bbox=features.bbox, width=w, height=h,
            area=round(features.area, 1), perimeter=round(features.perimeter, 1),
            vertices=None if kind == "circle" else len(features.polygon),
            similarity=round(score * 100, 1), circularity=round(features.circularity, 3),
            note=note, contour=original,
        ))
    shapes = _remove_duplicates(shapes)
    shapes.sort(key=lambda s: (s.center[1], s.center[0]))           # شماره‌گذاری از بالا
    for number, shape in enumerate(shapes, start=1):
        shape.number = number
    return shapes, rejected


def annotate(bgr, shapes, selected=None, show_numbers=True):
    """رسم مرز، کادر و مرکز هر شکل؛ شکل انتخاب‌شده برجسته می‌شود."""
    image = bgr.copy()
    if selected is not None:
        black = np.zeros(image.shape, image.dtype)
        image = cv2.addWeighted(image, 0.45, black, 0.55, 0)
    unit = max(1, round(max(image.shape[:2]) / 600))
    for shape in shapes:
        color = SHAPE_COLORS[shape.kind]
        x, y, w, h = shape.bbox
        thickness = unit * 2
        if selected is not None and shape.number == selected:
            color, thickness = (0, 255, 255), unit * 4
        cv2.drawContours(image, [shape.contour], 0, color, thickness)
        cv2.rectangle(image, (x, y), (x + w, y + h), color, unit)
        cv2.circle(image, shape.center, unit * 3, color, -1)
    return image

def analyze(bgr, pre_settings, det_settings):
    """کل تحلیل یک تصویر: پیش‌پردازش + تشخیص + علامت‌گذاری."""
    stages, mask, scale = run_pipeline(bgr, pre_settings)
    shapes, rejected = detect_shapes(mask, scale, det_settings, bgr.shape)
    return AnalysisResult(shapes, stages, annotate(bgr, shapes), rejected)
