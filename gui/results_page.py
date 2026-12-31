"""نتایج تحلیل: تصویر، نمودار، آمار، جدول و خروجی گرفتن."""
import tkinter as tk
from tkinter import filedialog

from core import report_generator
from core.image_loader import save_image
from core.shape_detector import SHAPE_TYPES, SHAPE_NAMES, annotate
from gui import theme
from gui.base_page import BasePage
from gui.widgets import (ImageViewer, ScrollableFrame, BarChart, make_table, button, label,
                         card, auto_wrap)

COLUMNS = [("n", "#", 40), ("type", "نوع", 70), ("center", "مرکز", 90), ("box", "کادر (x,y)", 90),
           ("w", "عرض", 55), ("h", "ارتفاع", 55), ("area", "مساحت", 70), ("per", "محیط", 70),
           ("v", "رأس", 45), ("sim", "شباهت %", 70), ("note", "توضیح", 130)]


class ResultsPage(BasePage):
    title = "نتایج تحلیل"
    subtitle = "یک ردیف جدول را انتخاب کنید تا همان شکل روی تصویر برجسته شود."

    def __init__(self, parent, app):
        super().__init__(parent, app)
        scroll = ScrollableFrame(self)
        scroll.pack(fill="both", expand=True, padx=(10, 20), pady=(0, 10))
        body = scroll.body

        bar = tk.Frame(body, bg=theme.BG)
        bar.pack(fill="x", pady=(0, 6))
        for text, command in (("ذخیره همه (تصویر + CSV + TXT)", self.save_all),
                              ("تصویر", self.save_picture), ("CSV", self.save_csv),
                              ("TXT", self.save_txt)):
            button(bar, text, command, "primary" if "همه" in text else "soft").pack(
                side="right", padx=(6, 0))
        self.show_numbers = tk.BooleanVar(value=True)
        tk.Checkbutton(bar, text="شماره اشکال", variable=self.show_numbers, bg=theme.BG,
                       activebackground=theme.BG, command=self.redraw).pack(side="left")
        button(bar, "لغو انتخاب", self.unselect, "soft").pack(side="left", padx=8)

        self.viewer = ImageViewer(body, "تصویر نهایی", height=360)
        self.viewer.pack(fill="x")

        middle = tk.Frame(body, bg=theme.BG)
        middle.pack(fill="x", pady=8)
        chart_card, stats_card = card(middle), card(middle)
        chart_card.grid(row=0, column=1, sticky="nsew", padx=(4, 0))
        stats_card.grid(row=0, column=0, sticky="nsew", padx=(0, 4))
        middle.columnconfigure(0, weight=2)
        middle.columnconfigure(1, weight=3)
        label(chart_card, "توزیع انواع اشکال", 11, "bold").pack(fill="x", padx=10, pady=6)
        self.chart = BarChart(chart_card, height=190)
        self.chart.pack(fill="x", padx=6, pady=6)
        label(stats_card, "اطلاعات آماری", 11, "bold").pack(fill="x", padx=10, pady=6)
        self.stats = auto_wrap(label(stats_card, "", 10))
        self.stats.pack(fill="x", padx=10, pady=(0, 10))

        table, self.tree = make_table(body, COLUMNS, height=10)
        table.pack(fill="x")
        self.tree.bind("<<TreeviewSelect>>", lambda e: self.redraw())

    def selected_number(self):
        selection = self.tree.selection()
        return int(selection[0]) if selection else None

    def current_image(self, selected=None):
        return annotate(self.app.result_source, self.app.record.shapes, selected,
                        self.show_numbers.get())

    def redraw(self):
        if self.app.record is not None:
            self.viewer.set_image(self.current_image(self.selected_number()), keep_view=True)

    def unselect(self):
        self.tree.selection_remove(*self.tree.selection())
        self.redraw()

    def on_show(self):
        self.tree.delete(*self.tree.get_children())
        record = self.app.record
        if record is None:
            self.viewer.set_image(None)
            self.chart.set_data([])
            self.stats.configure(text="هنوز نتیجه‌ای وجود ندارد.")
            return
        for s in record.shapes:
            x, y, _, _ = s.bbox
            self.tree.insert("", "end", iid=str(s.number), values=(
                s.number, s.name, f"{s.center[0]}, {s.center[1]}", f"{x}, {y}", s.width, s.height,
                f"{s.area:.0f}", f"{s.perimeter:.0f}", "-" if s.vertices is None else s.vertices,
                s.similarity, s.note))
        counts = record.counts()
        self.chart.set_data([(SHAPE_NAMES[t], counts[t], theme.TYPE_COLORS[t]) for t in SHAPE_TYPES])
        lines = [f"تعداد کل اشکال: {len(record.shapes)}", f"کانتور ناشناخته: {record.rejected}"]
        if record.shapes:
            areas = [s.area for s in record.shapes]
            cover = 100 * sum(areas) / (record.image_width * record.image_height)
            lines += [f"کمترین مساحت: {min(areas):.0f}", f"بیشترین مساحت: {max(areas):.0f}",
                      f"میانگین مساحت: {sum(areas) / len(areas):.0f}",
                      f"پوشش تصویر: {cover:.1f}%",
                      f"میانگین شباهت: {sum(s.similarity for s in record.shapes) / len(areas):.1f}%"]
        self.stats.configure(text="\n".join(lines))
        self.redraw()

    # ---------- خروجی‌ها ----------
    def _ask(self, extension, description):
        if not self.app.require_result():
            return None
        folder = self.app.images_dir if extension == ".png" else self.app.reports_dir
        return filedialog.asksaveasfilename(
            initialdir=folder, defaultextension=extension,
            initialfile=report_generator.default_stem(self.app.record.image_name) + extension,
            filetypes=[(description, "*" + extension)])

    def _save(self, path, writer):
        if not path:
            return
        try:
            writer(path)
        except (OSError, ValueError, KeyError) as error:
            self.app.error(f"ذخیره ناموفق بود:\n{error}")
        else:
            self.app.status(f"ذخیره شد: {path}")

    def save_picture(self):
        self._save(self._ask(".png", "PNG"),
                   lambda p: save_image(p, self.current_image()))

    def save_csv(self):
        self._save(self._ask(".csv", "CSV"),
                   lambda p: report_generator.write_csv(p, self.app.record))

    def save_txt(self):
        self._save(self._ask(".txt", "Text"),
                   lambda p: report_generator.write_txt(p, self.app.record))

    def save_all(self):
        if not self.app.require_result():
            return
        try:
            paths = report_generator.export_all(self.app.record, self.current_image(),
                                                self.app.reports_dir, self.app.images_dir)
        except (OSError, ValueError) as error:
            self.app.error(f"ذخیره ناموفق بود:\n{error}")
            return
        self.app.info("فایل‌ها ذخیره شدند:\n\n" + "\n".join(paths))
