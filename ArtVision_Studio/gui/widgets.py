"""اجزای قابل استفاده مجدد: دکمه، کارت، قاب اسکرول‌دار، نمایشگر تصویر، جدول و نمودار."""
import tkinter as tk
from tkinter import ttk

import cv2
from PIL import Image, ImageTk

from gui import theme


def button(parent, text, command, kind="primary", **options):
    colors = {"primary": (theme.PRIMARY, "white", theme.PRIMARY_DARK),
              "soft": (theme.SOFT, theme.PRIMARY_DARK, "#DCD1F4"),
              "danger": ("#F7E3E6", theme.DANGER, "#F0CFD4")}
    bg, fg, hover = colors[kind]
    widget = tk.Button(parent, text=text, command=command, bg=bg, fg=fg, relief="flat",
                       activebackground=hover, activeforeground=fg, cursor="hand2", bd=0,
                       padx=14, pady=7, font=theme.font(10, "bold"),
                       disabledforeground="#A9A3BA", **options)
    widget.bind("<Enter>", lambda e: widget["state"] != "disabled" and widget.configure(bg=hover))
    widget.bind("<Leave>", lambda e: widget.configure(bg=bg))
    return widget


def label(parent, text="", size=10, weight="normal", color=theme.TEXT, **options):
    options.setdefault("anchor", "e")
    options.setdefault("justify", "right")
    options.setdefault("bg", parent["bg"])
    return tk.Label(parent, text=text, font=theme.font(size, weight), fg=color, **options)


def auto_wrap(widget):
    """شکستن خودکار متن متناسب با عرض."""
    widget.bind("<Configure>", lambda e: widget.configure(wraplength=max(e.width - 8, 100)), add="+")
    return widget


def card(parent, **options):
    return tk.Frame(parent, bg=theme.CARD, highlightbackground=theme.BORDER,
                    highlightthickness=1, **options)


class StatCard(tk.Frame):
    def __init__(self, parent, title, icon, color):
        super().__init__(parent, bg=theme.CARD, highlightbackground=theme.BORDER,
                         highlightthickness=1)
        tk.Frame(self, bg=color, width=5).pack(side="right", fill="y")
        body = tk.Frame(self, bg=theme.CARD)
        body.pack(fill="both", expand=True, padx=14, pady=10)
        label(body, icon, 20, color=color).pack(side="left")
        label(body, title, 10, color=theme.MUTED).pack(fill="x")
        self.value = label(body, "0", 22, "bold")
        self.value.pack(fill="x")

    def set(self, value):
        self.value.configure(text=str(value))


class ScrollableFrame(tk.Frame):
    """قاب با اسکرول عمودی؛ محتوا را داخل self.body بسازید."""

    def __init__(self, parent, bg=theme.BG):
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        bar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=bar.set)
        bar.pack(side="left", fill="y")
        self.canvas.pack(side="right", fill="both", expand=True)
        self.body = tk.Frame(self.canvas, bg=bg)
        window = self.canvas.create_window((0, 0), window=self.body, anchor="nw")
        self.body.bind("<Configure>", lambda e: self.canvas.configure(
            scrollregion=(0, 0, e.width, e.height)))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(window, width=e.width))
        self.bind_all("<MouseWheel>", self._wheel, add="+")          # ویندوز و مک
        self.bind_all("<Button-4>", self._wheel, add="+")            # لینوکس
        self.bind_all("<Button-5>", self._wheel, add="+")

    def _wheel(self, event):
        target = str(event.widget)
        if not target.startswith(str(self)) or isinstance(event.widget, (str, ttk.Treeview, tk.Text)):
            return
        if isinstance(event.widget, tk.Canvas) and getattr(event.widget, "zoomable", False):
            return
        if self.body.winfo_reqheight() <= self.canvas.winfo_height():
            return
        up = event.num == 4 or event.delta > 0
        self.canvas.yview_scroll(-3 if up else 3, "units")


class ImageViewer(tk.Frame):
    """نمایش تصویر با بزرگ‌نمایی، جابه‌جایی و مختصات مکان‌نما."""

    def __init__(self, parent, title="", height=260, toolbar=True):
        super().__init__(parent, bg=theme.CARD, highlightbackground=theme.BORDER,
                         highlightthickness=1)
        self.image = None           # تصویر PIL
        self.zoom = 1.0
        self.fit_mode = True
        self.origin = (0.0, 0.0)    # گوشه بالا-چپ دید، بر حسب پیکسل تصویر
        self._drag = None
        self._photo = None

        top = tk.Frame(self, bg=theme.CARD)
        top.pack(fill="x", padx=8, pady=4)
        self.title_label = label(top, title, 10, "bold")
        self.title_label.pack(side="right")
        if toolbar:
            for text, command in (("+", lambda: self.zoom_by(1.25)),
                                  ("−", lambda: self.zoom_by(0.8)), ("⤢", self.fit)):
                button(top, text, command, "soft", width=2).pack(side="left", padx=2)
        self.info = label(top, "", 9, color=theme.MUTED)
        self.info.pack(side="left", padx=8)

        self.canvas = tk.Canvas(self, bg=theme.CANVAS_BG, height=height, width=200,
                                highlightthickness=0, cursor="crosshair")
        self.canvas.zoomable = toolbar
        self.canvas.pack(fill="both", expand=True, padx=1, pady=(0, 1))
        self.canvas.bind("<Configure>", lambda e: self.redraw())
        self.canvas.bind("<Motion>", self._motion)
        self.canvas.bind("<Leave>", lambda e: self._show_info())
        if toolbar:
            self.canvas.bind("<MouseWheel>", lambda e: self.zoom_by(1.2 if e.delta > 0 else 1 / 1.2, e))
            self.canvas.bind("<Button-4>", lambda e: self.zoom_by(1.2, e))
            self.canvas.bind("<Button-5>", lambda e: self.zoom_by(1 / 1.2, e))
            self.canvas.bind("<ButtonPress-1>", self._press)
            self.canvas.bind("<B1-Motion>", self._move)

    def set_image(self, array, keep_view=False):
        """آرایه BGR یا خاکستری (NumPy) یا None."""
        if array is None:
            self.image = None
        else:
            code = cv2.COLOR_GRAY2RGB if array.ndim == 2 else cv2.COLOR_BGR2RGB
            new_image = Image.fromarray(cv2.cvtColor(array, code))
            if self.image is None or new_image.size != self.image.size:
                keep_view = False
            self.image = new_image
        if not keep_view:
            self.fit_mode = True
        self.redraw()

    def fit(self):
        self.fit_mode = True
        self.redraw()

    def zoom_by(self, factor, event=None):
        if self.image is None:
            return
        cw, ch = self.canvas.winfo_width(), self.canvas.winfo_height()
        px, py = (event.x, event.y) if event else (cw / 2, ch / 2)
        ox, oy = self._offset()
        ix, iy = self.origin[0] + (px - ox) / self.zoom, self.origin[1] + (py - oy) / self.zoom
        self.zoom = min(max(self.zoom * factor, 0.05), 20.0)
        self.fit_mode = False
        ox, oy = self._offset()
        self.origin = self._clamp(ix - (px - ox) / self.zoom, iy - (py - oy) / self.zoom)
        self.redraw()

    def _offset(self):
        """حاشیه برای وسط‌چین شدن تصویر کوچک‌تر از بوم."""
        cw, ch = self.canvas.winfo_width(), self.canvas.winfo_height()
        return (max((cw - self.image.width * self.zoom) / 2, 0),
                max((ch - self.image.height * self.zoom) / 2, 0))

    def _clamp(self, x, y):
        max_x = max(self.image.width - self.canvas.winfo_width() / self.zoom, 0)
        max_y = max(self.image.height - self.canvas.winfo_height() / self.zoom, 0)
        return min(max(x, 0), max_x), min(max(y, 0), max_y)

    def redraw(self):
        self.canvas.delete("all")
        cw, ch = self.canvas.winfo_width(), self.canvas.winfo_height()
        if self.image is None:
            self.canvas.create_text(cw / 2, ch / 2, text="تصویری وجود ندارد", fill=theme.MUTED)
            self._show_info()
            return
        if cw < 5 or ch < 5:
            return
        if self.fit_mode:
            self.zoom = min(cw / self.image.width, ch / self.image.height, 4.0)
            self.origin = (0.0, 0.0)
        self.origin = self._clamp(*self.origin)
        x0, y0 = int(self.origin[0]), int(self.origin[1])
        x1 = min(self.image.width, x0 + int(cw / self.zoom) + 1)
        y1 = min(self.image.height, y0 + int(ch / self.zoom) + 1)
        # فقط بخش قابل دیدن تغییر اندازه داده می‌شود (سریع حتی در زوم زیاد)
        size = (max(int((x1 - x0) * self.zoom), 1), max(int((y1 - y0) * self.zoom), 1))
        method = Image.NEAREST if self.zoom > 2 else Image.BILINEAR
        self._photo = ImageTk.PhotoImage(self.image.crop((x0, y0, x1, y1)).resize(size, method))
        ox, oy = self._offset()
        self.canvas.create_image(ox, oy, image=self._photo, anchor="nw")
        self._show_info()

    def _show_info(self, position=None):
        if self.image is None:
            self.info.configure(text="")
        elif position:
            self.info.configure(text=f"x={position[0]}  y={position[1]}  |  {self.zoom:.0%}")
        else:
            self.info.configure(text=f"{self.zoom:.0%}")

    def _motion(self, event):
        if self.image is None:
            return
        ox, oy = self._offset()
        x = int(self.origin[0] + (event.x - ox) / self.zoom)
        y = int(self.origin[1] + (event.y - oy) / self.zoom)
        inside = 0 <= x < self.image.width and 0 <= y < self.image.height
        self._show_info((x, y) if inside else None)

    def _press(self, event):
        self._drag = (event.x, event.y, *self.origin)

    def _move(self, event):
        if self.image is None or self._drag is None:
            return
        sx, sy, ox, oy = self._drag
        self.fit_mode = False
        self.origin = self._clamp(ox - (event.x - sx) / self.zoom, oy - (event.y - sy) / self.zoom)
        self.redraw()


def make_table(parent, columns, height=8):
    """columns: فهرست (کلید, عنوان, عرض). خروجی: (قاب, Treeview)."""
    frame = tk.Frame(parent, bg=theme.CARD)
    tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings", height=height)
    for key, title, width in columns:
        tree.heading(key, text=title)
        tree.column(key, width=width, minwidth=width, anchor="center")
    vertical = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    horizontal = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
    tree.grid(row=0, column=0, sticky="nsew")
    vertical.grid(row=0, column=1, sticky="ns")
    horizontal.grid(row=1, column=0, sticky="ew")
    frame.rowconfigure(0, weight=1)
    frame.columnconfigure(0, weight=1)
    return frame, tree


class BarChart(tk.Canvas):
    """نمودار میله‌ای ساده روی Canvas."""

    def __init__(self, parent, height=220):
        super().__init__(parent, bg=theme.CARD, height=height, width=200, highlightthickness=0)
        self.data = []
        self.bind("<Configure>", lambda e: self.redraw())

    def set_data(self, data):
        """data: فهرست (برچسب, مقدار, رنگ)."""
        self.data = data
        self.redraw()

    def redraw(self):
        self.delete("all")
        width, height = self.winfo_width(), self.winfo_height()
        if not self.data or width < 50:
            return
        top = max(max(v for _, v, _ in self.data), 1)
        slot = width / len(self.data)
        base = height - 30
        self.create_line(10, base, width - 10, base, fill=theme.BORDER)
        for i, (name, value, color) in enumerate(self.data):
            x = slot * i + slot * 0.25
            y = base - (base - 30) * value / top
            self.create_rectangle(x, y, x + slot * 0.5, base, fill=color, outline="")
            self.create_text(x + slot * 0.25, y - 10, text=str(value), font=theme.font(10, "bold"))
            self.create_text(x + slot * 0.25, base + 14, text=name, fill=theme.MUTED)


class HistogramChart(tk.Canvas):
    """هیستوگرام شدت روشنایی قبل (خاکستری) و بعد (بنفش) با cv2.calcHist."""

    def __init__(self, parent, height=80):
        super().__init__(parent, bg=theme.CARD, height=height, width=200, highlightthickness=0)
        self.curves = []
        self.bind("<Configure>", lambda e: self.redraw())

    def set_images(self, before, after):
        self.curves = []
        for image, color in ((before, "#B5B0C4"), (after, theme.PRIMARY)):
            if image is None:
                continue
            if image.ndim == 3:
                image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            hist = cv2.calcHist([image], [0], None, [256], [0, 256]).ravel()
            self.curves.append((hist, color))
        self.redraw()

    def redraw(self):
        self.delete("all")
        width, height = self.winfo_width(), self.winfo_height()
        if not self.curves or width < 50:
            return
        for hist, color in self.curves:
            # مقیاس ریشه دوم تا ستون‌های کوچک هم دیده شوند
            values = (hist / max(hist.max(), 1)) ** 0.5
            points = []
            for level, value in enumerate(values):
                points += [8 + level * (width - 16) / 255, height - 8 - value * (height - 24)]
            self.create_line(points, fill=color, width=2)
        self.create_text(width - 8, 6, anchor="ne", fill=theme.MUTED, text="Histogram (0 - 255)")
