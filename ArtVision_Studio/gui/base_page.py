"""کلاس پایه صفحات: عنوان مشترک و دسترسی به برنامه."""
import tkinter as tk

from gui import theme
from gui.widgets import label, auto_wrap


class BasePage(tk.Frame):
    title = ""
    subtitle = ""

    def __init__(self, parent, app):
        super().__init__(parent, bg=theme.BG)
        self.app = app
        self.header = tk.Frame(self, bg=theme.BG)
        self.header.pack(fill="x", padx=20, pady=(14, 8))
        label(self.header, self.title, 17, "bold").pack(fill="x")
        auto_wrap(label(self.header, self.subtitle, 10, color=theme.MUTED)).pack(fill="x")

    def on_show(self):
        """هر بار که صفحه نمایش داده می‌شود."""
