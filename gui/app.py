"""پنجره اصلی: منوی کناری، وضعیت مشترک برنامه و اجرای پردازش در نخ جداگانه."""
import os
import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox

from core.history import HistoryManager, make_record
from core.image_loader import load_image, ImageLoadError
from core.preprocessing import PreprocessSettings
from core.shape_detector import DetectionSettings, SHAPE_TYPES, analyze
from gui import theme
from gui.widgets import label
from gui.dashboard import DashboardPage
from gui.upload_page import UploadPage
from gui.preprocessing_page import PreprocessingPage
from gui.detection_page import DetectionPage
from gui.results_page import ResultsPage
from gui.comparison_page import ComparisonPage
from gui.history_page import HistoryPage

PAGES = [("dashboard", "⌂", "داشبورد", DashboardPage),
         ("upload", "⇪", "بارگذاری تصویر", UploadPage),
         ("preprocessing", "⚙", "پیش‌پردازش", PreprocessingPage),
         ("detection", "◎", "تشخیص اشکال", DetectionPage),
         ("results", "▤", "نتایج تحلیل", ResultsPage),
         ("comparison", "◫", "مقایسه", ComparisonPage),
         ("history", "↺", "تاریخچه و گزارش", HistoryPage)]


class ArtVisionApp(tk.Tk):
    def __init__(self, base_dir):
        super().__init__()
        self.title("ArtVision Studio")
        width = min(1280, self.winfo_screenwidth() - 40)
        height = min(800, self.winfo_screenheight() - 80)
        self.geometry(f"{width}x{height}")
        self.minsize(960, 600)
        theme.apply_style(self)
        self._set_icon(base_dir)

        self.history = HistoryManager(os.path.join(base_dir, "data", "history"))
        self.reports_dir = os.path.join(base_dir, "output", "reports")
        self.images_dir = os.path.join(base_dir, "output", "images")
        os.makedirs(self.reports_dir, exist_ok=True)
        os.makedirs(self.images_dir, exist_ok=True)

        self.loaded = None          # LoadedImage
        self.queue = []             # مسیر تصاویر انتخاب‌شده
        self.result = None          # AnalysisResult
        self.record = None          # Record
        self.result_source = None   # تصویر اصلی نتیجه فعلی
        self.previous = None        # (record, result) اجرای قبلی همین تصویر
        self.busy = False
        self._tasks = queue.Queue()
        self.vars = self._make_variables()

        self._build_layout()
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.show_page("dashboard")

    # ---------- ساخت ظاهر ----------
    def _set_icon(self, base_dir):
        path = os.path.join(base_dir, "assets", "icons", "app.png")
        if os.path.exists(path):
            try:
                self._icon = tk.PhotoImage(file=path)
                self.iconphoto(True, self._icon)
            except tk.TclError:
                pass

    def _build_layout(self):
        sidebar = tk.Frame(self, bg=theme.SIDEBAR, width=215)
        sidebar.pack(side="right", fill="y")
        sidebar.pack_propagate(False)
        label(sidebar, "◈ ArtVision", 17, "bold", "white", anchor="center").pack(fill="x", pady=(20, 0))
        label(sidebar, "S T U D I O", 9, color="#BBAAE0", anchor="center").pack(fill="x", pady=(0, 20))
        self.nav = {}
        for key, icon, title, _ in PAGES:
            item = tk.Button(sidebar, text=f"{title}   {icon}", anchor="e", relief="flat", bd=0,
                             bg=theme.SIDEBAR, fg="white", activebackground=theme.SIDEBAR_ACTIVE,
                             activeforeground="white", cursor="hand2", padx=18, pady=10,
                             highlightthickness=0, font=theme.font(11),
                             command=lambda k=key: self.show_page(k))
            item.pack(fill="x")
            self.nav[key] = item

        statusbar = tk.Frame(self, bg=theme.CARD)
        statusbar.pack(side="bottom", fill="x")
        self.progress = ttk.Progressbar(statusbar, mode="indeterminate", length=140)
        self.status_label = label(statusbar, "آماده", 9, color=theme.MUTED)
        self.status_label.pack(side="right", padx=10, fill="x", expand=True)

        container = tk.Frame(self, bg=theme.BG)
        container.pack(fill="both", expand=True)
        container.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)
        self.pages = {}
        for key, _, _, page_class in PAGES:
            page = page_class(container, self)
            page.grid(row=0, column=0, sticky="nsew")
            self.pages[key] = page

    def show_page(self, key):
        self.current_page = key
        for name, item in self.nav.items():
            item.configure(bg=theme.SIDEBAR_ACTIVE if name == key else theme.SIDEBAR)
        page = self.pages[key]
        page.tkraise()
        page.on_show()

    # ---------- تنظیمات ----------
    def _make_variables(self):
        pre, det = PreprocessSettings(), DetectionSettings()
        values = dict(pre.to_dict(), min_area=det.min_area, epsilon_percent=det.epsilon_percent,
                      min_similarity=det.min_similarity)
        values.update({"use_" + t: True for t in SHAPE_TYPES})
        self.defaults = values
        kinds = {bool: tk.BooleanVar, int: tk.IntVar, float: tk.DoubleVar, str: tk.StringVar}
        return {name: kinds[type(v)](self, value=v) for name, v in values.items()}

    def reset_settings(self):
        for name, value in self.defaults.items():
            self.vars[name].set(value)

    def preprocess_settings(self):
        names = PreprocessSettings().to_dict()
        return PreprocessSettings(**{n: self.vars[n].get() for n in names})

    def detection_settings(self):
        return DetectionSettings(
            min_area=self.vars["min_area"].get(),
            epsilon_percent=self.vars["epsilon_percent"].get(),
            min_similarity=self.vars["min_similarity"].get(),
            enabled={t: self.vars["use_" + t].get() for t in SHAPE_TYPES})

    # ---------- پیام‌ها ----------
    def status(self, text):
        self.status_label.configure(text=text)

    def info(self, text):
        messagebox.showinfo("ArtVision Studio", text, parent=self)

    def error(self, text):
        self.status("خطا")
        messagebox.showerror("خطا", text, parent=self)

    def confirm(self, text):
        return messagebox.askyesno("تأیید", text, parent=self)

    def require_image(self):
        if self.loaded is None:
            self.info("ابتدا یک تصویر انتخاب کنید.")
            self.show_page("upload")
            return False
        return True

    def require_result(self):
        if self.record is None:
            self.info("هنوز تحلیلی انجام نشده است.")
            return False
        return True

    # ---------- اجرای پس‌زمینه ----------
    def run_task(self, work, done):
        """work در نخ جدا اجرا می‌شود؛ done در نخ اصلی (Tkinter امن نیست در نخ‌های دیگر)."""
        if self.busy:
            self.status("لطفا تا پایان پردازش قبلی صبر کنید.")
            return
        self.busy = True
        self.status("در حال پردازش...")
        self.progress.pack(side="left", padx=8, pady=4)
        self.progress.start(12)

        def worker():
            try:
                self._tasks.put((True, work()))
            except Exception as error:      # هر خطا باید به کاربر گزارش شود
                self._tasks.put((False, error))

        threading.Thread(target=worker, daemon=True).start()
        self.after(50, self._poll, done)

    def _poll(self, done):
        try:
            ok, value = self._tasks.get_nowait()
        except queue.Empty:
            self.after(50, self._poll, done)
            return
        self.busy = False
        self.progress.stop()
        self.progress.pack_forget()
        self.status("آماده")
        if not ok:
            self.error(f"پردازش ناموفق بود:\n{value}")
            return
        try:
            done(value)
        except OSError as error:
            self.error(f"خطای فایل:\n{error}")

    # ---------- تصویر ----------
    def _discard_result(self):
        self.result = self.record = self.result_source = self.previous = None
        self.pages["preprocessing"].reset()

    def open_paths(self, paths):
        if self.busy:
            return
        valid, errors = [], []
        for path in paths:
            try:
                loaded = load_image(path)
            except ImageLoadError as error:
                errors.append(f"{os.path.basename(path)}: {error}")
                continue
            if not valid:
                first = loaded
            valid.append(path)
        if valid:
            self.queue, self.loaded = valid, first
            self._discard_result()
            self.status(f"{len(valid)} تصویر بارگذاری شد.")
            self.show_page("upload")
        if errors:
            self.error("\n".join(errors[:10]))

    def load_from_queue(self, index):
        path = self.queue[index]
        if self.loaded and self.loaded.path == path:
            return
        try:
            self.loaded = load_image(path)
        except ImageLoadError as error:
            self.error(str(error))
            return
        self._discard_result()
        self.pages["upload"].refresh()

    def new_analysis(self):
        self.clear_all()
        self.show_page("upload")
        self.pages["upload"].choose()

    def clear_all(self):
        """پاک کردن تصویر و نتایج فعلی (تاریخچه حفظ می‌شود)."""
        if self.busy:
            return
        self.loaded, self.queue = None, []
        self._discard_result()
        self.status("آماده تحلیل جدید")
        self.show_page(self.current_page)

    # ---------- تحلیل ----------
    @staticmethod
    def _analyze_one(loaded, pre, det):
        result = analyze(loaded.bgr, pre, det)
        settings = dict(pre.to_dict(), **det.to_dict())
        return loaded, result, make_record(loaded, result, settings)

    def _accept(self, loaded, result, record):
        same_image = self.record is not None and self.record.image_path == record.image_path
        self.previous = (self.record, self.result) if same_image else None
        self.loaded, self.result, self.record = loaded, result, record
        self.result_source = loaded.bgr
        self.pages["preprocessing"].stages = result.stages

    def run_analysis(self):
        if not self.require_image():
            return
        loaded = self.loaded
        pre, det = self.preprocess_settings(), self.detection_settings()

        def done(output):
            self._accept(*output)
            self.history.add(output[2], output[1].annotated)
            self.status(f"{len(output[1].shapes)} شکل شناسایی شد.")
            self.show_page("detection")

        self.run_task(lambda: self._analyze_one(loaded, pre, det), done)

    def run_batch(self):
        """تحلیل متوالی همه تصاویر صف؛ همه در تاریخچه ثبت می‌شوند."""
        if not self.require_image():
            return
        paths = list(self.queue)
        pre, det = self.preprocess_settings(), self.detection_settings()

        def work():
            last, total, failed, count = None, 0, [], 0
            for path in paths:
                try:
                    output = self._analyze_one(load_image(path), pre, det)
                    self.history.add(output[2], output[1].annotated)
                except Exception as error:      # خطای یک تصویر بقیه را متوقف نکند
                    failed.append(f"{os.path.basename(path)}: {error}")
                    continue
                last, total, count = output, total + len(output[1].shapes), count + 1
            return last, total, failed, count

        def done(summary):
            last, total, failed, count = summary
            if last:
                self._accept(*last)
                self.show_page("history")
            message = f"{count} تصویر تحلیل شد و {total} شکل پیدا شد."
            self.info(message + ("\n\nناموفق:\n" + "\n".join(failed[:10]) if failed else ""))

        self.run_task(work, done)
