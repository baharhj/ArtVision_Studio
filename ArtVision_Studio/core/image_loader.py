import os
from dataclasses import dataclass

import cv2
import numpy as np
from PIL import Image, ImageOps

SUPPORTED_EXTENSIONS = (".jpg", ".jpeg", ".png", ".bmp")
MAX_FILE_MB = 40
MAX_PIXELS = 40_000_000
MIN_SIDE = 20


class ImageLoadError(Exception):
    """خطای قابل نمایش به کاربر."""


@dataclass
class LoadedImage:
    path: str
    name: str
    bgr: np.ndarray
    size_bytes: int

    @property
    def width(self):
        return self.bgr.shape[1]

    @property
    def height(self):
        return self.bgr.shape[0]

    @property
    def size_text(self):
        kb = self.size_bytes / 1024
        return f"{kb:.1f} KB" if kb < 1024 else f"{kb / 1024:.2f} MB"


def load_image(path):
    """تصویر را می‌خواند و به صورت BGR برمی‌گرداند.

    cv2.imread در ویندوز مسیرهای فارسی را باز نمی‌کند؛ برای همین فایل با Pillow
    خوانده و با cv2.cvtColor از RGB به BGR تبدیل می‌شود.
    """
    if not path or not os.path.isfile(path):
        raise ImageLoadError("فایل پیدا نشد.")
    if not path.lower().endswith(SUPPORTED_EXTENSIONS):
        raise ImageLoadError("فرمت پشتیبانی نمی‌شود. فقط JPG، JPEG، PNG و BMP.")
    size = os.path.getsize(path)
    if size == 0:
        raise ImageLoadError("فایل خالی است.")
    if size > MAX_FILE_MB * 1024 * 1024:
        raise ImageLoadError(f"حجم فایل بیشتر از {MAX_FILE_MB} مگابایت است.")
    try:
        with Image.open(path) as img:
            if img.width * img.height > MAX_PIXELS:
                raise ImageLoadError("ابعاد تصویر بیش از حد بزرگ است.")
            img = ImageOps.exif_transpose(img)           # چرخش عکس‌های موبایل
            if img.mode in ("RGBA", "LA", "P"):          # زمینه شفاف را سفید می‌کنیم
                rgba = img.convert("RGBA")
                white = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
                img = Image.alpha_composite(white, rgba)
            rgb = np.array(img.convert("RGB"))
    except ImageLoadError:
        raise
    except Exception as error:
        raise ImageLoadError("فایل خراب است یا تصویر معتبر نیست.") from error
    if min(rgb.shape[:2]) < MIN_SIDE:
        raise ImageLoadError("تصویر خیلی کوچک است.")
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    return LoadedImage(path, os.path.basename(path), bgr, size)


def save_image(path, bgr):
    """ذخیره تصویر (سازگار با مسیر فارسی)."""
    Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)).save(path)
