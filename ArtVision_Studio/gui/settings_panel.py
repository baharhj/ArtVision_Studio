"""پنل تنظیمات مشترک صفحات پیش‌پردازش و تشخیص (مقادیر در app.vars)."""
import tkinter as tk
from tkinter import ttk

from core.preprocessing import FILTERS, CONTRASTS, METHODS, POLARITIES
from core.shape_detector import SHAPE_TYPES, SHAPE_NAMES
from gui import theme
from gui.widgets import label, button

CHOICES = {"filter_type": FILTERS, "contrast": CONTRASTS, "method": METHODS,
           "polarity": POLARITIES}
# (نام, عنوان, کمینه, بیشینه, گام, روش‌هایی که از پارامتر استفاده می‌کنند)
PREPROCESS_FIELDS = [
    ("filter_type", "فیلتر کاهش نویز"),
    ("filter_size", "اندازه کرنل فیلتر", 3, 15, 2),
    ("sigma", "شدت فیلتر (Gaussian / Bilateral)", 10, 150, 5),
    ("contrast", "بهبود کنتراست"),
    ("clip_limit", "حد برش CLAHE", 1.0, 8.0, 0.5),
    ("method", "روش جداسازی"),
    ("threshold", "آستانه (فقط دستی)", 0, 255, 1),
    ("block_size", "اندازه بلوک (Adaptive)", 3, 151, 2),
    ("c_value", "ثابت C (Adaptive)", -20, 30, 1),
    ("canny_low", "Canny: آستانه پایین", 0, 255, 5),
    ("canny_high", "Canny: آستانه بالا", 0, 255, 5),
    ("polarity", "رنگ اشکال (Otsu / دستی / Adaptive)"),
    ("morph_size", "کرنل مورفولوژی", 3, 15, 2),
    ("morph_iterations", "تکرار مورفولوژی (۰ = خاموش)", 0, 5, 1),
]
DETECTION_FIELDS = [
    ("min_area", "حداقل مساحت شکل (پیکسل)", 50, 5000, 50),
    ("epsilon_percent", "دقت تقریب رأس‌ها (% محیط)", 0.5, 5.0, 0.25),
    ("min_similarity", "حداقل شباهت هندسی", 0.60, 0.98, 0.01),
]


def build_field(parent, app, spec):
    name, title = spec[0], spec[1]
    label(parent, title, 9, color=theme.MUTED).pack(fill="x", padx=10, pady=(6, 0))
    variable = app.vars[name]
    if name in CHOICES:
        names = CHOICES[name]
        box = ttk.Combobox(parent, values=list(names.values()), state="readonly", justify="right")
        box.pack(fill="x", padx=10)

        def refresh(*_):
            box.set(names[variable.get()])

        box.bind("<<ComboboxSelected>>",
                 lambda e: variable.set(list(names)[box.current()]))
        variable.trace_add("write", refresh)
        refresh()
    else:
        low, high, step = spec[2:5]
        tk.Scale(parent, variable=variable, from_=low, to=high, resolution=step,
                 orient="horizontal", bg=parent["bg"], fg=theme.TEXT, troughcolor=theme.SOFT,
                 activebackground=theme.PRIMARY, highlightthickness=0, bd=0,
                 font=theme.font(9)).pack(fill="x", padx=10)


def build_type_toggles(parent, app):
    label(parent, "اشکال مورد جستجو", 9, color=theme.MUTED).pack(fill="x", padx=10, pady=(8, 0))
    for kind in SHAPE_TYPES:
        tk.Checkbutton(parent, text=SHAPE_NAMES[kind], variable=app.vars["use_" + kind],
                       bg=parent["bg"], activebackground=parent["bg"], anchor="e",
                       fg=theme.TEXT, highlightthickness=0).pack(fill="x", padx=10)
    button(parent, "بازگشت به پیش‌فرض", app.reset_settings, "soft").pack(fill="x", padx=10, pady=10)
