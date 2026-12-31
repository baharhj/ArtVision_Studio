"""صفحه تشخیص اشکال: تنظیمات تشخیص، اجرا و پیش‌نمایش نتیجه."""
import tkinter as tk

from core.shape_detector import SHAPE_TYPES, SHAPE_NAMES
from gui import theme
from gui.base_page import BasePage
from gui.settings_panel import DETECTION_FIELDS, PREPROCESS_FIELDS, build_field, build_type_toggles
from gui.widgets import ImageViewer, ScrollableFrame, button, label, card, auto_wrap


class DetectionPage(BasePage):
    title = "تشخیص اشکال"
    subtitle = ("تشخیص با کانتور و ویژگی‌های هندسی. برای پوسترهای رنگی، روش «تفاوت رنگ با زمینه» "
                "معمولا بهتر است.")

    def __init__(self, parent, app):
        super().__init__(parent, app)
        side = card(self, width=270)
        side.pack(side="right", fill="y", padx=(0, 20), pady=(0, 14))
        side.pack_propagate(False)
        button(side, "▶  اجرای تشخیص", app.run_analysis).pack(fill="x", padx=10, pady=10)
        scroll = ScrollableFrame(side, theme.CARD)
        scroll.pack(fill="both", expand=True)
        build_field(scroll.body, app, next(f for f in PREPROCESS_FIELDS if f[0] == "method"))
        for spec in DETECTION_FIELDS:
            build_field(scroll.body, app, spec)
        build_type_toggles(scroll.body, app)

        main = tk.Frame(self, bg=theme.BG)
        main.pack(side="right", fill="both", expand=True, padx=12, pady=(0, 14))
        self.summary = auto_wrap(label(main, "", 11, "bold"))
        self.summary.pack(fill="x", pady=(0, 6))
        bottom = tk.Frame(main, bg=theme.BG)
        bottom.pack(side="bottom", fill="x", pady=(8, 0))
        button(bottom, "مشاهده جدول نتایج", lambda: app.show_page("results"), "soft").pack(side="right")
        self.viewer = ImageViewer(main, "نتیجه تشخیص")
        self.viewer.pack(fill="both", expand=True)

    def on_show(self):
        record = self.app.record
        if record is None:
            self.summary.configure(text="تصویر را انتخاب و «اجرای تشخیص» را بزنید.")
            self.viewer.set_image(self.app.loaded.bgr if self.app.loaded else None)
            return
        counts = record.counts()
        parts = "   |   ".join(f"{SHAPE_NAMES[t]}: {counts[t]}" for t in SHAPE_TYPES)
        self.summary.configure(text=f"مجموع: {len(record.shapes)}   |   {parts}"
                                    f"   |   ناشناخته: {record.rejected}")
        self.viewer.set_image(self.app.result.annotated, keep_view=True)
