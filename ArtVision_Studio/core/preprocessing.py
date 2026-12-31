"""خط لوله پیش‌پردازش: خاکستری -> حذف نویز -> کنتراست -> آستانه -> مورفولوژی -> آماده‌سازی."""
from dataclasses import dataclass, asdict

import cv2
import numpy as np

MAX_PROCESS_SIDE = 1600     # تصاویر بزرگ‌تر برای سرعت کوچک می‌شوند
BORDER = 10                 # حاشیه برای بسته شدن کانتور اشکال چسبیده به لبه

FILTERS = {"gaussian": "Gaussian", "median": "Median", "mean": "Mean",
           "bilateral": "Bilateral", "none": "بدون فیلتر"}
CONTRASTS = {"clahe": "CLAHE", "equalize": "Histogram Equalization", "none": "بدون تغییر"}
METHODS = {"otsu": "Otsu (خودکار)", "color": "تفاوت رنگ با زمینه", "binary": "آستانه دستی",
           "adaptive": "Adaptive Gaussian", "canny": "لبه‌یابی Canny"}
POLARITIES = {"auto": "خودکار", "dark": "اشکال تیره‌تر از زمینه", "light": "اشکال روشن‌تر از زمینه"}


@dataclass
class PreprocessSettings:
    filter_type: str = "median"
    filter_size: int = 5            # اندازه کرنل (فرد)
    sigma: int = 50                 # فقط Gaussian (تقسیم بر 25) و Bilateral
    contrast: str = "none"
    clip_limit: float = 2.0         # فقط CLAHE
    method: str = "otsu"
    threshold: int = 127            # فقط آستانه دستی
    block_size: int = 51            # فقط Adaptive
    c_value: int = 5                # فقط Adaptive
    canny_low: int = 50             # فقط Canny
    canny_high: int = 150           # فقط Canny
    polarity: str = "auto"
    morph_size: int = 3
    morph_iterations: int = 1

    def to_dict(self):
        return asdict(self)


@dataclass
class Stage:
    key: str
    title: str
    description: str
    image: np.ndarray


def _odd(value, minimum=3):
    value = max(int(value), minimum)
    return value if value % 2 else value + 1


def _denoise(image, s):
    k = _odd(s.filter_size)
    if s.filter_type == "gaussian":
        return cv2.GaussianBlur(image, (k, k), sigmaX=max(s.sigma / 25.0, 0.1))
    if s.filter_type == "median":
        return cv2.medianBlur(image, k)
    if s.filter_type == "mean":
        return cv2.blur(image, (k, k))
    if s.filter_type == "bilateral":
        return cv2.bilateralFilter(image, d=k, sigmaColor=s.sigma, sigmaSpace=s.sigma)
    return image.copy()


def _enhance(gray, s):
    if s.contrast == "equalize":
        return cv2.equalizeHist(gray)
    if s.contrast == "clahe":
        return cv2.createCLAHE(clipLimit=float(s.clip_limit), tileGridSize=(8, 8)).apply(gray)
    return gray.copy()


def _color_difference(bgr):
    """برای هر پیکسل بیشترین اختلاف کانال‌ها با رنگ زمینه (میانه رنگ لبه تصویر)."""
    edges = np.concatenate([bgr[0], bgr[-1], bgr[:, 0], bgr[:, -1]])
    background = np.median(edges, axis=0)
    channels = cv2.split(bgr)
    diffs = [np.abs(c.astype(np.int16) - int(b)) for c, b in zip(channels, background)]
    return np.maximum(np.maximum(diffs[0], diffs[1]), diffs[2]).astype(np.uint8)


def _foreground_is_white(binary, polarity, kind):
    """خروجی را طوری تنظیم می‌کند که اشکال سفید و زمینه سیاه باشد."""
    if polarity == "dark":
        return cv2.bitwise_not(binary)
    if polarity == "light":
        return binary
    edges = np.concatenate([binary[0], binary[-1], binary[:, 0], binary[:, -1]])
    if np.count_nonzero(edges) > edges.size / 2:    # لبه‌ها سفیدند => زمینه سفید شده
        return cv2.bitwise_not(binary)
    return binary


def run_pipeline(bgr, settings):
    """همه مراحل را اجرا می‌کند.

    خروجی: (فهرست مراحل، ماسک نهایی حاشیه‌دار، ضریب تغییر اندازه)
    """
    s = settings
    scale = min(1.0, MAX_PROCESS_SIDE / max(bgr.shape[:2]))
    if scale < 1.0:
        size = (int(bgr.shape[1] * scale), int(bgr.shape[0] * scale))
        bgr = cv2.resize(bgr, size)

    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    stages = [Stage("gray", "۱. تبدیل به Grayscale",
                    "cv2.cvtColor سه کانال رنگ را به یک کانال شدت روشنایی تبدیل می‌کند.", gray)]

    denoised = _denoise(gray, s)
    stages.append(Stage("denoised", f"۲. حذف نویز ({FILTERS[s.filter_type]})",
                        "فیلتر مکانی نویز را کم می‌کند تا لبه اشکال صاف‌تر و کانتور دقیق‌تر شود.",
                        denoised))

    enhanced = _enhance(denoised, s)
    stages.append(Stage("contrast", f"۳. بهبود کنتراست ({CONTRASTS[s.contrast]})",
                        "پخش کردن هیستوگرام، اختلاف شکل و زمینه را بیشتر می‌کند. "
                        "برای تصاویر کم‌کنتراست مفید است و در تصاویر تخت می‌تواند نویز را تقویت کند.",
                        enhanced))

    if s.method == "canny":
        edges = cv2.Canny(enhanced, s.canny_low, s.canny_high)
        binary = cv2.dilate(edges, np.ones((3, 3), np.uint8), iterations=1)
        note = "cv2.Canny لبه‌ها را می‌یابد و dilate شکستگی‌های کوچک لبه را می‌بندد."
    elif s.method == "color":
        difference = _color_difference(_denoise(bgr, s))
        value, binary = cv2.threshold(difference, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        if difference.max() < 25:     # تقریبا همه تصویر هم‌رنگ زمینه است
            binary = np.zeros_like(difference)
        note = (f"اختلاف رنگ هر پیکسل با رنگ زمینه محاسبه و با Otsu (T={value:.0f}) دودویی می‌شود. "
                "این روش مستقیم از تصویر رنگی استفاده می‌کند (نه خروجی مراحل ۱ تا ۳).")
    elif s.method == "adaptive":
        binary = cv2.adaptiveThreshold(enhanced, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                       cv2.THRESH_BINARY, _odd(s.block_size), int(s.c_value))
        binary = _foreground_is_white(binary, s.polarity, s.method)
        note = "آستانه هر پیکسل از همسایگی خودش محاسبه می‌شود (مناسب نور غیریکنواخت)."
    else:
        if float(enhanced.std()) < 2.0:      # تصویر یکنواخت: چیزی برای تشخیص نیست
            binary, value = np.zeros_like(enhanced), 0
        else:
            flags = cv2.THRESH_BINARY + (cv2.THRESH_OTSU if s.method == "otsu" else 0)
            value, binary = cv2.threshold(enhanced, 0 if s.method == "otsu" else s.threshold,
                                          255, flags)
            binary = _foreground_is_white(binary, s.polarity, s.method)
        note = f"پیکسل‌ها با آستانه T={value:.0f} به دو گروه شکل (سفید) و زمینه (سیاه) تقسیم می‌شوند."
    stages.append(Stage("threshold", f"۴. Thresholding ({METHODS[s.method]})", note, binary))

    kernel = np.ones((_odd(s.morph_size), _odd(s.morph_size)), np.uint8)
    morph = binary.copy()
    if s.morph_iterations > 0:
        morph = cv2.morphologyEx(morph, cv2.MORPH_OPEN, kernel, iterations=int(s.morph_iterations))
        morph = cv2.morphologyEx(morph, cv2.MORPH_CLOSE, kernel, iterations=int(s.morph_iterations))
    stages.append(Stage("morph", "۵. عملیات مورفولوژی (Opening سپس Closing)",
                        "Opening نقاط سفید ریز را حذف و Closing حفره‌های کوچک داخل شکل را پر می‌کند.",
                        morph))

    prepared = cv2.copyMakeBorder(morph, BORDER, BORDER, BORDER, BORDER,
                                  cv2.BORDER_CONSTANT, value=0)
    stages.append(Stage("prepared", "۶. آماده‌سازی برای تشخیص",
                        "copyMakeBorder یک حاشیه سیاه اضافه می‌کند تا کانتور اشکال لبه تصویر بسته باشد.",
                        prepared))
    return stages, prepared, scale
