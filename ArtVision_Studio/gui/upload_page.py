"""صفحه بارگذاری تصویر (تکی یا گروهی)."""
import tkinter as tk
from tkinter import filedialog

from gui import theme
from gui.base_page import BasePage
from gui.widgets import ImageViewer, button, label, card


class UploadPage(BasePage):
    title = "بارگذاری تصویر"
    subtitle = "فرمت‌های JPG، JPEG، PNG و BMP. می‌توانید چند تصویر را با هم انتخاب کنید."

    def __init__(self, parent, app):
        super().__init__(parent, app)
        bar = tk.Frame(self, bg=theme.BG)
        bar.pack(fill="x", padx=20)
        button(bar, "انتخاب تصویر", self.choose).pack(side="right")
        button(bar, "تشخیص اشکال", app.run_analysis, "soft").pack(side="right", padx=8)
        button(bar, "تحلیل همه تصاویر", app.run_batch, "soft").pack(side="right")
        button(bar, "پاک کردن", app.clear_all, "danger").pack(side="left")

        content = tk.Frame(self, bg=theme.BG)
        content.pack(fill="both", expand=True, padx=20, pady=12)

        side = card(content, width=250)
        side.pack(side="right", fill="y", padx=(10, 0))
        side.pack_propagate(False)
        label(side, "مشخصات فایل", 11, "bold").pack(fill="x", padx=10, pady=(10, 4))
        self.info = label(side, "", 10, wraplength=225)
        self.info.pack(fill="x", padx=10)
        label(side, "تصاویر انتخاب‌شده", 11, "bold").pack(fill="x", padx=10, pady=(14, 4))
        self.listbox = tk.Listbox(side, relief="flat", bg=theme.BG, activestyle="none",
                                  selectbackground=theme.PRIMARY, selectforeground="white",
                                  exportselection=False, highlightthickness=0)
        self.listbox.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.listbox.bind("<<ListboxSelect>>", self._select)

        self.viewer = ImageViewer(content, "تصویر اصلی")
        self.viewer.pack(side="right", fill="both", expand=True)

    def choose(self):
        paths = filedialog.askopenfilenames(
            title="انتخاب تصویر",
            filetypes=[("Images", "*.jpg *.jpeg *.png *.bmp *.JPG *.JPEG *.PNG *.BMP"),
                       ("All files", "*.*")])
        if paths:
            self.app.open_paths(list(paths))

    def _select(self, _event):
        selected = self.listbox.curselection()
        if selected and not self.app.busy:
            self.app.load_from_queue(selected[0])

    def refresh(self):
        self.listbox.delete(0, "end")
        for path in self.app.queue:
            self.listbox.insert("end", path.replace("\\", "/").split("/")[-1])
        loaded = self.app.loaded
        if loaded is None:
            self.info.configure(text="هنوز تصویری انتخاب نشده است.")
            self.viewer.set_image(None)
            return
        self.info.configure(text=f"نام: {loaded.name}\nابعاد: {loaded.width} × {loaded.height} پیکسل"
                                 f"\nحجم: {loaded.size_text}")
        self.viewer.set_image(loaded.bgr)
        if loaded.path in self.app.queue:
            self.listbox.selection_set(self.app.queue.index(loaded.path))

    def on_show(self):
        self.refresh()
