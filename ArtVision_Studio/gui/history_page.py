"""تاریخچه تحلیل‌ها و گزارش‌های قبلی."""
import tkinter as tk
from tkinter import filedialog

from core import report_generator
from core.image_loader import load_image, ImageLoadError
from core.shape_detector import SHAPE_TYPES, SHAPE_NAMES
from gui import theme
from gui.base_page import BasePage
from gui.widgets import ImageViewer, make_table, button

COLUMNS = [("date", "تاریخ", 150), ("name", "نام تصویر", 160), ("total", "کل", 45)]
COLUMNS += [(t, SHAPE_NAMES[t], 60) for t in SHAPE_TYPES]


class HistoryPage(BasePage):
    title = "تاریخچه و گزارش‌ها"
    subtitle = "هر تحلیل به صورت خودکار ذخیره می‌شود. برای دیدن گزارش، ردیف را انتخاب کنید."

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.records = {}
        bar = tk.Frame(self, bg=theme.BG)
        bar.pack(fill="x", padx=20)
        button(bar, "خروجی CSV", lambda: self.export("csv"), "soft").pack(side="right")
        button(bar, "خروجی TXT", lambda: self.export("txt"), "soft").pack(side="right", padx=8)
        button(bar, "حذف مورد", self.delete, "danger").pack(side="left")
        button(bar, "پاک کردن تاریخچه", self.clear, "danger").pack(side="left", padx=8)

        table, self.tree = make_table(self, COLUMNS, height=7)
        table.pack(fill="x", padx=20, pady=10)
        self.tree.bind("<<TreeviewSelect>>", lambda e: self.show_selected())

        lower = tk.Frame(self, bg=theme.BG)
        lower.pack(fill="both", expand=True, padx=20, pady=(0, 14))
        self.viewer = ImageViewer(lower, "تصویر", height=150)
        self.text = tk.Text(lower, width=40, height=8, relief="flat", bg=theme.CARD, fg=theme.TEXT,
                            wrap="word", padx=10, pady=8)
        self.text.tag_configure("rtl", justify="right")
        self.viewer.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        self.text.grid(row=0, column=0, sticky="nsew")
        lower.rowconfigure(0, weight=1)
        lower.columnconfigure(0, weight=2, uniform="h")
        lower.columnconfigure(1, weight=3, uniform="h")

    def _selected(self):
        selection = self.tree.selection()
        return self.records.get(selection[0]) if selection else None

    def on_show(self):
        self.tree.delete(*self.tree.get_children())
        self.records = {r.id: r for r in self.app.history.load_all()}
        for record in self.records.values():
            counts = record.counts()
            self.tree.insert("", "end", iid=record.id, values=(
                record.date, record.image_name, len(record.shapes),
                *[counts[t] for t in SHAPE_TYPES]))
        self.show_selected()

    def show_selected(self):
        record = self._selected()
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        image = None
        if record:
            self.text.insert("1.0", report_generator.build_text(record), "rtl")
            try:
                image = load_image(self.app.history.image_path(record.id)).bgr
            except ImageLoadError:
                pass
        self.text.configure(state="disabled")
        self.viewer.set_image(image)

    def export(self, kind):
        record = self._selected()
        if record is None:
            self.app.info("ابتدا یک ردیف را انتخاب کنید.")
            return
        path = filedialog.asksaveasfilename(
            initialdir=self.app.reports_dir, defaultextension="." + kind,
            initialfile=report_generator.default_stem(record.image_name) + "." + kind,
            filetypes=[(kind.upper(), "*." + kind)])
        if not path:
            return
        writer = report_generator.write_csv if kind == "csv" else report_generator.write_txt
        try:
            writer(path, record)
        except OSError as error:
            self.app.error(f"ذخیره ناموفق بود:\n{error}")
        else:
            self.app.status(f"ذخیره شد: {path}")

    def delete(self):
        record = self._selected()
        if record and self.app.confirm("این مورد از تاریخچه حذف شود؟"):
            self.app.history.delete(record.id)
            self.on_show()

    def clear(self):
        if self.records and self.app.confirm("کل تاریخچه پاک شود؟ این کار برگشت‌پذیر نیست."):
            self.app.history.clear()
            self.on_show()
