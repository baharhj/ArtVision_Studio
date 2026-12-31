import math
from dataclasses import dataclass

import cv2
import numpy as np

from core import geometry


@dataclass
class ContourFeatures:
    points: np.ndarray          # نقاط کانتور (N, 2)
    area: float
    perimeter: float
    center: tuple
    bbox: tuple                 # (x, y, w, h)
    polygon: np.ndarray         # چندضلعی تقریبی
    solidity: float             # مساحت / مساحت پوش محدب
    circularity: float          # 4πA / P²
    radial_cv: float            # تغییرات شعاع
    rect_long: float
    rect_short: float
    rect_corners: np.ndarray
    rectangularity: float       # مساحت / مساحت کوچک‌ترین مستطیل


def extract_features(contour, epsilon_ratio):
    points = contour.reshape(-1, 2)
    area = float(cv2.contourArea(contour))
    # محیط روی کانتور صاف‌شده (خطا ۱ پیکسل) تا پله‌ای بودن پیکسل‌ها محیط را زیاد نکند
    smooth = geometry.simplify_polygon(points, 1.0)
    perim = geometry.perimeter(smooth)
    polygon = geometry.simplify_polygon(points, max(epsilon_ratio * perim, 1.5))
    hull = geometry.convex_hull(points)
    hull_area = geometry.polygon_area(hull) if len(hull) >= 3 else 0.0
    rect_long, rect_short, corners = geometry.min_area_rect(hull)
    rect_area = rect_long * rect_short
    return ContourFeatures(
        points=points,
        area=area,
        perimeter=perim,
        center=geometry.centroid(points),
        bbox=geometry.bounding_box(points),
        polygon=polygon,
        solidity=min(area / hull_area, 1.0) if hull_area else 0.0,
        circularity=min(4 * math.pi * area / perim ** 2, 1.0) if perim else 0.0,
        radial_cv=geometry.radial_variation(points),
        rect_long=rect_long,
        rect_short=rect_short,
        rect_corners=corners,
        rectangularity=min(area / rect_area, 1.0) if rect_area else 0.0,
    )


def similarity(features, ideal_polygon=None, ideal_circle=None):
    """شباهت = مساحت اشتراک / مساحت اجتماع (IoU) بین ماسک شکل و ماسک شکل ایده‌آل."""
    x, y, w, h = features.bbox
    pad = int(max(w, h) * 0.15) + 3
    offset = np.array([x - pad, y - pad])
    size = (h + 2 * pad, w + 2 * pad)

    actual = np.zeros(size, dtype=np.uint8)
    cv2.drawContours(actual, [(features.points - offset).astype(np.int32)], 0, 255, -1)

    ideal = np.zeros(size, dtype=np.uint8)
    if ideal_circle is not None:
        (cx, cy), radius = ideal_circle
        center = (int(round(cx - offset[0])), int(round(cy - offset[1])))
        cv2.circle(ideal, center, int(round(radius)), 255, -1)
    else:
        shifted = np.round(ideal_polygon - offset).astype(np.int32)
        cv2.drawContours(ideal, [shifted], 0, 255, -1)

    union = np.count_nonzero(cv2.bitwise_or(actual, ideal))
    if union == 0:
        return 0.0
    return np.count_nonzero(cv2.bitwise_and(actual, ideal)) / union
