"""مقایسه مراحل پردازش و مقایسه نتیجه قبل و بعد از تغییر تنظیمات."""
import tkinter as tk

from core.shape_detector import SHAPE_TYPES, SHAPE_NAMES
from gui import theme
from gui.base_page import BasePage
from gui.widgets import ImageViewer, ScrollableFrame, button, label, auto_wrap


class ComparisonPage(BasePage):
    title = "مقایسه"
    subtitle = "مراحل پردازش کنار هم، و مقایسه اجرای قبلی با اجرای فعلی همین تصویر."

    def __init__(self, parent, app):
        super().__init__(parent, app)
        bar = tk.Frame(self, bg=theme.BG)
        bar.pack(fill="x", padx=20)
        self.mode = "stages"
        self.stage_button = button(bar, "مراحل پردازش", lambda: self.set_mode("stages"))
        self.stage_button.pack(side="right")
        self.settings_button = button(bar, "قبل / بعد تنظیمات", lambda: self.set_mode("settings"), "soft")
        self.settings_button.pack(side="right", padx=8)
        self.scroll = ScrollableFrame(self)
        self.scroll.pack(fill="both", expand=True, padx=(10, 20), pady=10)

    def set_mode(self, mode):
        self.mode = mode
        self.on_show()

    def on_show(self):
        body = self.scroll.body
        for child in body.winfo_children():
            child.destroy()
        self.scroll.canvas.yview_moveto(0)
        if self.app.result is None:
            label(body, "ابتدا یک تصویر را تحلیل کنید.", 11).pack(fill="x", pady=20)
            return
        if self.mode == "stages":
            self._stages(body)
        else:
            self._settings(body)

    def _grid(self, body, items, columns):
        for i, (title, image) in enumerate(items):
            viewer = ImageViewer(body, title, height=240)
            viewer.grid(row=i // columns, column=columns - 1 - i % columns, sticky="nsew",
                        padx=4, pady=4)
            viewer.set_image(image)
        for column in range(3):
            body.columnconfigure(column, weight=1 if column < columns else 0,
                                 uniform="cmp" if column < columns else "")

    def _stages(self, body):
        stages = {s.key: s.image for s in self.app.result.stages}
        self._grid(body, [("تصویر اصلی", self.app.result_source),
                          ("Grayscale", stages["gray"]),
                          ("پس از حذف نویز", stages["denoised"]),
                          ("بهبود کنتراست", stages["contrast"]),
                          ("Threshold", stages["threshold"]),
                          ("تشخیص نهایی", self.app.result.annotated)], 3)

    def _settings(self, body):
        previous = self.app.previous
        if previous is None:
            auto_wrap(label(body, "یک تنظیم را تغییر دهید و دوباره «اجرای تشخیص» را بزنید تا "
                                  "دو نتیجه این‌جا کنار هم نمایش داده شوند.", 11)).grid(sticky="ew")
            body.columnconfigure(0, weight=1)
            return
        old_record, old_result = previous
        self._grid(body, [("قبل", old_result.annotated), ("بعد", self.app.result.annotated)], 2)
        old, new = old_record.counts(), self.app.record.counts()
        lines = [f"مجموع: {len(old_record.shapes)} ← {len(self.app.record.shapes)}"]
        lines += [f"{SHAPE_NAMES[t]}: {old[t]} ← {new[t]}" for t in SHAPE_TYPES]
        changed = [f"{k}: {v} ← {self.app.record.settings.get(k)}"
                   for k, v in old_record.settings.items() if self.app.record.settings.get(k) != v]
        lines += ["", "تنظیمات تغییرکرده:"] + (changed or ["هیچ‌کدام"])
        label(body, "\n".join(lines), 10).grid(row=1, column=0, columnspan=2, sticky="ew", pady=8)
