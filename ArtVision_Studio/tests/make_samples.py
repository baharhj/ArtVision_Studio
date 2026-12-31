"""ساخت تصاویر آزمایشی در پوشه samples با توابع رسم OpenCV.

اجرا:  python tests/make_samples.py
"""
import math
import os
import sys

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from core.image_loader import save_image   # noqa: E402

BLACK = (30, 30, 30)


def canvas(color=(255, 255, 255), size=(600, 900)):
    return np.full((size[0], size[1], 3), color, dtype=np.uint8)


def polygon(image, points, color):
    pts = np.round(np.array(points)).astype(np.int32)
    cv2.drawContours(image, [pts], 0, color, -1)


def regular(cx, cy, radius, n, angle=-90):
    return [(cx + radius * math.cos(math.radians(angle + i * 360 / n)),
             cy + radius * math.sin(math.radians(angle + i * 360 / n))) for i in range(n)]


def star(cx, cy, outer, inner=None, tips=5, angle=-90):
    inner = inner or outer * 0.4
    return [(cx + (outer if i % 2 == 0 else inner) * math.cos(math.radians(angle + i * 180 / tips)),
             cy + (outer if i % 2 == 0 else inner) * math.sin(math.radians(angle + i * 180 / tips)))
            for i in range(2 * tips)]


def rotated_rect(cx, cy, w, h, angle):
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return [(cx + x * c - y * s, cy + x * s + y * c)
            for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]


def basic():
    img = canvas()
    cv2.circle(img, (150, 160), 90, BLACK, -1)
    cv2.rectangle(img, (340, 80), (580, 240), BLACK, -1)
    polygon(img, [(750, 70), (650, 250), (850, 250)], BLACK)
    polygon(img, star(250, 430, 120), BLACK)
    cv2.rectangle(img, (520, 340), (700, 520), BLACK, -1)
    return img


def poster_colors():
    img = canvas((225, 240, 250))
    cv2.circle(img, (130, 130), 80, (60, 60, 220), -1)
    cv2.circle(img, (830, 370), 45, (40, 180, 250), -1)
    polygon(img, rotated_rect(430, 140, 230, 130, 25), (180, 90, 30))
    polygon(img, rotated_rect(130, 440, 140, 140, 45), (60, 140, 40))
    polygon(img, [(680, 60), (860, 130), (700, 270)], (140, 40, 130))
    polygon(img, star(450, 420, 130, angle=-70), (30, 120, 240))
    polygon(img, [(660, 300), (740, 560), (600, 560)], (120, 120, 20))
    return img


def noisy():
    rng = np.random.default_rng(7)
    img = basic()
    noise = rng.normal(0, 18, img.shape)
    img = np.clip(img + noise, 0, 255).astype(np.uint8)
    dots = rng.random(img.shape[:2])
    img[dots < 0.015] = 0
    img[dots > 0.985] = 255
    return img


def different_sizes():
    img = canvas()
    for x, r in ((60, 18), (140, 35), (280, 70), (520, 140)):
        cv2.circle(img, (x, 160), r, BLACK, -1)
    for x, side in ((60, 30), (150, 70), (280, 120)):
        cv2.rectangle(img, (x - side // 2, 400), (x + side // 2, 400 + side), BLACK, -1)
    for x, r in ((450, 30), (580, 70)):
        polygon(img, star(x, 440, r), BLACK)
    polygon(img, regular(770, 430, 110, 3), BLACK)
    return img


def dark_background():
    img = canvas((45, 25, 35))
    cv2.circle(img, (180, 180), 100, (240, 240, 240), -1)
    polygon(img, rotated_rect(520, 180, 250, 150, -15), (200, 220, 250))
    polygon(img, regular(220, 440, 120, 3, -90), (120, 230, 255))
    polygon(img, star(640, 420, 140), (210, 180, 255))
    return img


def tricky():
    """موارد گمراه‌کننده: اشکالی که نباید جزو چهار دسته باشند و دو شکل هم‌پوشان."""
    img = canvas()
    polygon(img, regular(110, 130, 80, 6), BLACK)                              # شش‌ضلعی
    cv2.ellipse(img, (330, 130), (110, 55), 0, 0, 360, BLACK, -1)              # بیضی
    polygon(img, [(500, 60), (620, 60), (690, 200), (470, 200)], BLACK)        # ذوزنقه
    polygon(img, [(730, 100), (800, 100), (800, 50), (860, 135), (800, 220),
                  (800, 170), (730, 170)], BLACK)                              # پیکان
    cv2.rectangle(img, (100, 330), (280, 470), BLACK, -1)                      # هم‌پوشان
    cv2.circle(img, (290, 470), 80, BLACK, -1)
    cv2.line(img, (450, 300), (850, 320), BLACK, 6)                            # خط
    cv2.circle(img, (600, 460), 80, BLACK, 8)                                  # دایره توخالی
    return img


SAMPLES = {"01_basic.png": basic, "02_color_poster.png": poster_colors, "03_noisy.png": noisy,
           "04_sizes.png": different_sizes, "05_dark_background.png": dark_background,
           "06_tricky.png": tricky}

if __name__ == "__main__":
    os.makedirs(os.path.join(ROOT, "samples"), exist_ok=True)
    for name, make in SAMPLES.items():
        save_image(os.path.join(ROOT, "samples", name), make())
        print("saved", name)
