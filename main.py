
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def main():
    try:
        import tkinter  # noqa: F401
        import cv2      # noqa: F401
        import numpy    # noqa: F401
        import PIL      # noqa: F401
    except ImportError as error:
        print(f"کتابخانه نصب نیست: {error.name}\nدستور نصب:  pip install -r requirements.txt")
        sys.exit(1)

    if sys.platform.startswith("win"):          # وضوح تیز در نمایشگرهای با بزرگ‌نمایی
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass

    from gui.app import ArtVisionApp
    ArtVisionApp(BASE_DIR).mainloop()


if __name__ == "__main__":
    main()
