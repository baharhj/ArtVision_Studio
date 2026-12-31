"""داشبورد: کارت‌های آماری واقعی (از تاریخچه)، آخرین تصویر و ساعت."""
import tkinter as tk
from datetime import datetime

from core.image_loader import load_image, ImageLoadError
from core.shape_detector import SHAPE_TYPES, SHAPE_NAMES
from gui import theme
from gui.base_page import BasePage
from gui.widgets import StatCard, ImageViewer, ScrollableFrame, button, label, card

ICONS = {"circle": "●", "rectangle": "■", "triangle": "▲", "star": "★"}


class DashboardPage(BasePage):
    title = "ArtVision Studio"
    subtitle = "سیستم تشخیص اشکال هندسی در تصاویر هنری با OpenCV"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        scroll = ScrollableFrame(self)
        scroll.pack(fill="both", expand=True, padx=(10, 20), pady=(0, 10))
        body = scroll.body

        top = card(body)
        top.pack(fill="x", padx=4, pady=4)
        button(top, "＋  شروع تحلیل جدید", app.new_analysis).pack(side="left", padx=14, pady=12)
        self.clock = label(top, "", 12, "bold", theme.PRIMARY_DARK)
        self.clock.pack(side="right", padx=14)

        grid = tk.Frame(body, bg=theme.BG)
        grid.pack(fill="x")
        specs = [("images", "تصاویر تحلیل‌شده", "▣", theme.PRIMARY),
                 ("shapes", "کل اشکال شناسایی‌شده", "◆", theme.SIDEBAR)]
        specs += [(t, SHAPE_NAMES[t], ICONS[t], theme.TYPE_COLORS[t]) for t in SHAPE_TYPES]
        self.cards = {}
        for i, (key, title, icon, color) in enumerate(specs):
            self.cards[key] = StatCard(grid, title, icon, color)
            self.cards[key].grid(row=i // 3, column=2 - i % 3, sticky="nsew", padx=4, pady=4)
        for column in range(3):
            grid.columnconfigure(column, weight=1, uniform="stat")

        self.last_info = label(body, "", 10, color=theme.MUTED)
        self.last_info.pack(fill="x", padx=8, pady=(10, 2))
        self.viewer = ImageViewer(body, "آخرین تصویر تحلیل‌شده", height=300, toolbar=False)
        self.viewer.pack(fill="both", expand=True, padx=4, pady=4)
        self._tick()

    def _tick(self):
        self.clock.configure(text=datetime.now().strftime("%Y/%m/%d   %H:%M:%S"))
        self.after(1000, self._tick)

    def on_show(self):
        stats = self.app.history.statistics()
        self.cards["images"].set(stats["images"])
        self.cards["shapes"].set(stats["shapes"])
        for kind in SHAPE_TYPES:
            self.cards[kind].set(stats["by_type"][kind])
        last = stats["last"]
        image = None
        if last:
            self.last_info.configure(
                text=f"{last.image_name}   |   {last.date}   |   {len(last.shapes)} شکل")
            try:
                image = load_image(self.app.history.image_path(last.id)).bgr
            except ImageLoadError:
                image = None
        else:
            self.last_info.configure(text="هنوز تحلیلی انجام نشده است.")
        self.viewer.set_image(image)
