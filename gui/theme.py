"""رنگ‌ها، فونت‌ها و سبک ttk."""
import sys
from tkinter import font as tkfont
from tkinter import ttk

BG = "#F4F3F8"
CARD = "#FFFFFF"
SIDEBAR = "#2E1F4D"
SIDEBAR_ACTIVE = "#4B3577"
PRIMARY = "#6C4AB6"
PRIMARY_DARK = "#553A93"
SOFT = "#E9E2F8"
TEXT = "#26222F"
MUTED = "#77728A"
BORDER = "#E2DFEA"
CANVAS_BG = "#EDEBF2"
DANGER = "#B3404F"
TYPE_COLORS = {"circle": "#28A03C", "rectangle": "#1E5ADC", "triangle": "#F07814", "star": "#BE28AA"}

FAMILY = "Segoe UI" if sys.platform.startswith("win") else "DejaVu Sans"


def font(size=10, weight="normal"):
    return (FAMILY, size, weight)


def apply_style(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    root.configure(bg=BG)
    root.option_add("*Font", font(10))
    line = tkfont.Font(font=font(10)).metrics("linespace")

    style.configure("Treeview", background=CARD, fieldbackground=CARD, foreground=TEXT,
                    rowheight=line + 10, borderwidth=0, font=font(10))
    style.configure("Treeview.Heading", background=SOFT, foreground=TEXT,
                    font=font(10, "bold"), relief="flat", padding=6)
    style.map("Treeview", background=[("selected", PRIMARY)], foreground=[("selected", "white")])
    for name in ("Vertical.TScrollbar", "Horizontal.TScrollbar"):
        style.configure(name, background=SOFT, troughcolor=BG, borderwidth=0, arrowcolor=PRIMARY)
    style.configure("TCombobox", fieldbackground=CARD, background=SOFT, padding=4)
    style.configure("Horizontal.TProgressbar", background=PRIMARY, troughcolor=SOFT, borderwidth=0)
