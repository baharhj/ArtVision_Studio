
import cv2
import numpy as np


def perimeter(points):
    """محیط: جمع فاصله هر نقطه تا نقطه بعدی."""
    diff = np.roll(points, -1, axis=0) - points
    return float(np.sum(np.sqrt(np.sum(diff ** 2, axis=1))))


def polygon_area(points):
    return float(cv2.contourArea(points.astype(np.float32)))


def centroid(points):
    """مرکز شکل: شکل را توپر رسم می‌کنیم و میانگین پیکسل‌های سفید را می‌گیریم."""
    start = points.min(axis=0).astype(int)
    shifted = (points - start).astype(np.int32)
    width, height = shifted.max(axis=0) + 1
    mask = np.zeros((height, width), np.uint8)
    cv2.drawContours(mask, [shifted], 0, 255, -1)
    ys, xs = np.nonzero(mask)
    return float(xs.mean() + start[0]), float(ys.mean() + start[1])


def bounding_box(points):
    """کادر دور شکل: (x, y, عرض, ارتفاع)."""
    x1, y1 = points.min(axis=0)
    x2, y2 = points.max(axis=0)
    return int(x1), int(y1), int(x2 - x1 + 1), int(y2 - y1 + 1)


def _line_distance(points, a, b):
    """فاصله هر نقطه از پاره‌خط ab."""
    ab = b - a
    length = np.sum(ab ** 2)
    if length == 0:
        return np.sqrt(np.sum((points - a) ** 2, axis=1))
    t = np.clip(np.sum((points - a) * ab, axis=1) / length, 0, 1)
    nearest = a + t[:, None] * ab
    return np.sqrt(np.sum((points - nearest) ** 2, axis=1))


def _split(points, epsilon):
    """دورترین نقطه از خط ابتدا تا انتها را گوشه می‌گیریم و دو طرف آن را دوباره بررسی می‌کنیم."""
    if len(points) < 3:
        return [points[0], points[-1]]
    distance = _line_distance(points, points[0], points[-1])
    far = int(np.argmax(distance))
    if distance[far] <= epsilon:
        return [points[0], points[-1]]
    return _split(points[:far + 1], epsilon)[:-1] + _split(points[far:], epsilon)


def simplify_polygon(points, epsilon):
    """کانتور را به چندضلعی تبدیل می‌کند؛ تعداد نقاط خروجی = تعداد گوشه‌ها."""
    pts = points.astype(float)
    if len(pts) < 4:
        return pts
    # شروع از دورترین نقطه نسبت به وسط (حتما یک گوشه است)
    first = np.argmax(np.sum((pts - pts.mean(axis=0)) ** 2, axis=1))
    pts = np.roll(pts, -first, axis=0)
    second = int(np.argmax(np.sum((pts - pts[0]) ** 2, axis=1)))
    half_a = _split(pts[:second + 1], epsilon)
    half_b = _split(np.vstack([pts[second:], pts[:1]]), epsilon)
    poly = np.array(half_a[:-1] + half_b[:-1])

    # حذف گوشه‌های اضافه‌ای که تقریبا روی خط دو همسایه خود هستند
    i = 0
    while i < len(poly) and len(poly) > 3:
        if _line_distance(poly[i:i + 1], poly[i - 1], poly[(i + 1) % len(poly)])[0] <= epsilon:
            poly = np.delete(poly, i, axis=0)
            i = 0
        else:
            i += 1
    return poly


def convex_hull(points):
    """پوش محدب (مثل کش دور شکل): از چپ‌ترین نقطه شروع و دور شکل می‌چرخیم."""
    pts = np.unique(points, axis=0).astype(float)   # مرتب بر اساس x
    if len(pts) < 3:
        return pts
    hull = []
    current = 0
    while True:
        hull.append(current)
        target = (current + 1) % len(pts)
        while True:
            a = pts[target] - pts[current]
            b = pts - pts[current]
            cross = a[0] * b[:, 1] - a[1] * b[:, 0]
            outside = np.where(cross < 0)[0]
            if len(outside) == 0:
                break
            target = outside[0]
        # از نقاط هم‌خط، دورترین را برمی‌داریم
        same = np.where(cross == 0)[0]
        same = same[np.sum(b[same] * a, axis=1) > 0]
        current = int(same[np.argmax(np.sum(b[same] ** 2, axis=1))])
        if current == 0 or len(hull) > len(pts):
            break
    return pts[hull]


def min_area_rect(hull):
    """کوچک‌ترین مستطیل دور شکل: زاویه‌ها را امتحان می‌کنیم. خروجی: (ضلع بزرگ, ضلع کوچک, گوشه‌ها)."""
    best_area = None
    for angle in np.radians(np.arange(0, 90, 0.5)):
        rotation = np.array([[np.cos(angle), np.sin(angle)], [-np.sin(angle), np.cos(angle)]])
        rotated = hull @ rotation.T
        low, high = rotated.min(axis=0), rotated.max(axis=0)
        width, height = high - low
        if best_area is None or width * height < best_area:
            best_area = width * height
            corners = np.array([low, [high[0], low[1]], high, [low[0], high[1]]])
            best = float(max(width, height)), float(min(width, height)), corners @ rotation
    return best


def interior_angles(polygon):
    """زاویه هر گوشه بر حسب درجه."""
    a = np.roll(polygon, 1, axis=0) - polygon
    b = np.roll(polygon, -1, axis=0) - polygon
    lengths = np.sqrt(np.sum(a ** 2, axis=1) * np.sum(b ** 2, axis=1))
    cos = np.sum(a * b, axis=1) / np.maximum(lengths, 1e-9)
    return np.degrees(np.arccos(np.clip(cos, -1, 1)))


def turn_signs(polygon):
    """جهت چرخش در هر گوشه؛ گوشه‌های بیرون‌زده و فرورفته ستاره علامت مخالف دارند."""
    a = polygon - np.roll(polygon, 1, axis=0)
    b = np.roll(polygon, -1, axis=0) - polygon
    return np.sign(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0])


def radial_variation(points):
    """چقدر فاصله مرز تا مرکز تغییر می‌کند (در دایره نزدیک صفر)."""
    center = np.array(centroid(points))
    radius = np.sqrt(np.sum((points - center) ** 2, axis=1))
    return float(radius.std() / max(radius.mean(), 1e-9))