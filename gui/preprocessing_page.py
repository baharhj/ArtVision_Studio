"""آزمایشگاه پردازش تصویر: نمایش قبل و بعد هر مرحله."""
import tkinter as tk

from core.preprocessing import run_pipeline
from gui import theme
from gui.base_page import BasePage
from gui.settings_panel import PREPROCESS_FIELDS, build_field
from gui.widgets import (ImageViewer, HistogramChart, ScrollableFrame, button, label, card,
                         auto_wrap)


class PreprocessingPage(BasePage):
    title = "آزمایشگاه پیش‌پردازش"
    subtitle = "پارامترها را تغییر دهید و «اعمال» را بزنید؛ سپس روی هر مرحله کلیک کنید."

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.stages = []
        self.index = 0

        side = card(self, width=270)
        side.pack(side="right", fill="y", padx=(0, 20), pady=(0, 14))
        side.pack_propagate(False)
        button(side, "اعمال تنظیمات", self.apply).pack(fill="x", padx=10, pady=10)
        scroll = ScrollableFrame(side, theme.CARD)
        scroll.pack(fill="both", expand=True)
        for spec in PREPROCESS_FIELDS:
            build_field(scroll.body, app, spec)

        main = tk.Frame(self, bg=theme.BG)
        main.pack(side="right", fill="both", expand=True, padx=12, pady=(0, 14))
        self.steps = tk.Frame(main, bg=theme.BG)
        self.steps.pack(fill="x")
        self.name = label(main, "", 12, "bold")
        self.name.pack(fill="x", pady=(8, 0))
        self.description = auto_wrap(label(main, "", 10, color=theme.MUTED))
        self.description.pack(fill="x", pady=(0, 6))
        self.histogram = HistogramChart(main)
        self.histogram.pack(side="bottom", fill="x", pady=(6, 0))
        viewers = tk.Frame(main, bg=theme.BG)
        viewers.pack(fill="both", expand=True)
        self.before = ImageViewer(viewers, "قبل", height=170)
        self.after_view = ImageViewer(viewers, "بعد", height=170)
        self.before.grid(row=0, column=1, sticky="nsew", padx=(4, 0))
        self.after_view.grid(row=0, column=0, sticky="nsew", padx=(0, 4))
        viewers.rowconfigure(0, weight=1)
        viewers.columnconfigure((0, 1), weight=1, uniform="pair")

    def apply(self):
        if not self.app.require_image():
            return
        bgr, settings = self.app.loaded.bgr, self.app.preprocess_settings()
        self.app.run_task(lambda: run_pipeline(bgr, settings)[0], self.set_stages)

    def set_stages(self, stages):
        self.stages = stages
        self.show_stage(min(self.index, len(stages) - 1))

    def show_stage(self, index):
        for child in self.steps.winfo_children():
            child.destroy()
        if not self.stages:
            self.name.configure(text="")
            self.description.configure(text="ابتدا یک تصویر بارگذاری کنید.")
            self.before.set_image(None)
            self.after_view.set_image(None)
            self.histogram.set_images(None, None)
            return
        self.index = index
        short = ["Gray", "حذف نویز", "کنتراست", "Threshold", "مورفولوژی", "آماده‌سازی"]
        for i, text in enumerate(short):
            button(self.steps, f"{i + 1}. {text}", lambda i=i: self.show_stage(i),
                   "primary" if i == index else "soft").grid(row=i // 3, column=2 - i % 3,
                                                             sticky="ew", padx=2, pady=2)
        self.steps.columnconfigure((0, 1, 2), weight=1, uniform="step")
        stage = self.stages[index]
        self.name.configure(text=stage.title)
        self.description.configure(text=stage.description)
        previous = self.stages[index - 1].image if index else self.app.loaded.bgr
        self.before.set_image(previous)
        self.after_view.set_image(stage.image)
        self.histogram.set_images(previous, stage.image)

    def on_show(self):
        if self.app.loaded is None:
            self.stages = []
        self.show_stage(self.index)
        if self.app.loaded is not None and not self.stages:
            self.apply()

    def reset(self):
        self.stages, self.index = [], 0
