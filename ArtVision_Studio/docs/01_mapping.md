# جدول تطبیق مباحث درس با پروژه

منبع: فایل ZIP استاد (۱۵ فایل Python و یک پاورپوینت ۵ اسلایدی). در آن فایل RAR، Notebook، و جزوه‌ی Python/NumPy، Linear Algebra و Introduction وجود نداشت.

| مبحث (پوشه‌ی استاد) | توابع استفاده‌شده | کاربرد | فایل پروژه |
|---|---|---|---|
| Geometric (5) | `rectangle`, `circle`, `putText`, `drawContours`؛ در تصاویر آزمایشی `line`, `ellipse` | علامت‌گذاری | `shape_detector.py` |
| Core Operations (6) | `shape`, ROI، `split`, `resize`, `addWeighted`, `copyMakeBorder` | ابعاد، تغییر اندازه، حاشیه، کم‌نور کردن زمینه هنگام انتخاب | `preprocessing.py` |
| Color Channels (7) | `cvtColor` | Grayscale و تبدیل BGR/RGB | همه |
| Bitwise / Mask (8) | `bitwise_and`, `bitwise_or`, `bitwise_not`، ماسک `np.zeros` | شباهت هندسی و معکوس کردن ماسک | `shape_analyzer.py` |
| Filter (9) | `blur`, `medianBlur`, `GaussianBlur`, `bilateralFilter` | حذف نویز | `preprocessing.py` |
| تبدیل‌های هندسی (10، پاورپوینت) | Resize | پردازش تصاویر بزرگ و نمایش | `preprocessing.py` |
| Threshold (11) | `threshold` (دستی و Otsu)، `adaptiveThreshold` | جداسازی شکل | `preprocessing.py` |
| Morphology (12) | `morphologyEx` (Open/Close)، `dilate` | پاک‌سازی ماسک | `preprocessing.py` |
| Edge Detection (13) | `Canny` | روش جایگزین | `preprocessing.py` |
| Template Matching (14) | استفاده نشده | به اندازه و چرخش حساس است | - |
| Histogram (15) | `calcHist`, `equalizeHist`, `createCLAHE` | کنتراست و نمودار | `preprocessing.py`, `widgets.py` |
| Contour (16) | `findContours`, `contourArea`, `drawContours` | استخراج مرز و مساحت | `shape_detector.py` |

## تکنیک‌های تکمیلی (در جزوه نیستند)

تابع OpenCV تدریس‌نشده‌ای فراخوانی نشده است. موارد زیر با NumPy نوشته شده‌اند:

| تکنیک تکمیلی | جایگزینِ | چرا لازم است |
|---|---|---|
| Douglas-Peucker | `approxPolyDP` | شمارش رأس |
| مجموع طول اضلاع | `arcLength` | محیط |
| فرمول بندکفشی | `moments` | مرکز |
| کمینه و بیشینه‌ی مختصات | `boundingRect` | کادر |
| Monotone Chain | `convexHull` | توپر بودن (Solidity) |
| چرخاندن پوش محدب | `minAreaRect` | ابعاد مستطیل چرخیده |
| IoU دو ماسک | `matchShapes` | درصد شباهت |

موارد جزئی دیگر: `CHAIN_APPROX_NONE` (گونه‌ای از پارامتر تدریس‌شده، برای نگه داشتن همه‌ی نقاط مرز)، `COLOR_RGB2BGR` و `COLOR_GRAY2RGB`، و خواندن و ذخیره‌ی فایل با Pillow (چون `cv2.imread` در ویندوز مسیر فارسی را باز نمی‌کند). Tkinter و Threading مربوط به رابط کاربری‌اند.
