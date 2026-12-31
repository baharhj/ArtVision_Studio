import csv
import os
from datetime import datetime

from core.image_loader import save_image
from core.shape_detector import SHAPE_TYPES, SHAPE_NAMES

CSV_HEADER = ["number", "type", "center_x", "center_y", "x", "y", "width", "height",
              "area_px", "perimeter_px", "vertices", "similarity_percent", "circularity",
              "note", "image_name", "analysis_date"]


def shape_row(shape):
    x, y, _, _ = shape.bbox
    return [shape.number, shape.kind, shape.center[0], shape.center[1], x, y,
            shape.width, shape.height, shape.area, shape.perimeter,
            "" if shape.vertices is None else shape.vertices,
            shape.similarity, shape.circularity, shape.note]


def _unique_path(folder, stem, extension):
    path = os.path.join(folder, stem + extension)
    counter = 2
    while os.path.exists(path):
        path = os.path.join(folder, f"{stem}_{counter}{extension}")
        counter += 1
    return path


def default_stem(image_name):
    base = os.path.splitext(image_name)[0]
    return f"{base}_{datetime.now():%Y%m%d_%H%M%S}"


def write_csv(path, record):
    # utf-8-sig تا Excel حروف فارسی را درست نشان دهد
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(CSV_HEADER)
        for shape in record.shapes:
            writer.writerow(shape_row(shape) + [record.image_name, record.date])


def build_text(record):
    lines = ["ArtVision Studio - گزارش تحلیل تصویر", "=" * 48,
             f"نام تصویر: {record.image_name}",
             f"مسیر: {record.image_path}",
             f"ابعاد تصویر: {record.image_width} x {record.image_height}",
             f"تاریخ تحلیل: {record.date}",
             f"تعداد کل اشکال: {len(record.shapes)}",
             f"کانتورهای ناشناخته: {record.rejected}"]
    counts = record.counts()
    lines += [f"  {SHAPE_NAMES[t]}: {counts[t]}" for t in SHAPE_TYPES]
    if record.shapes:
        areas = [s.area for s in record.shapes]
        lines += [f"مساحت (کمینه / میانگین / بیشینه): {min(areas):.0f} / "
                  f"{sum(areas) / len(areas):.0f} / {max(areas):.0f}"]
    lines += ["", "تنظیمات: " + ", ".join(f"{k}={v}" for k, v in record.settings.items()), ""]
    for s in record.shapes:
        x, y, _, _ = s.bbox
        lines += [f"شکل #{s.number}: {s.name} ({s.kind})",
                  f"  مرکز: {s.center}    کادر: x={x}, y={y}",
                  f"  عرض: {s.width}    ارتفاع: {s.height}",
                  f"  مساحت: {s.area}    محیط: {s.perimeter}",
                  f"  رأس‌ها: {'-' if s.vertices is None else s.vertices}"
                  f"    شباهت: {s.similarity}%    {s.note}", ""]
    return "\n".join(lines)


def write_txt(path, record):
    with open(path, "w", encoding="utf-8-sig") as file:
        file.write(build_text(record))


def export_all(record, annotated, reports_dir, images_dir):
    """هر سه خروجی را با یک نام می‌سازد و مسیرها را برمی‌گرداند."""
    os.makedirs(reports_dir, exist_ok=True)
    os.makedirs(images_dir, exist_ok=True)
    stem = default_stem(record.image_name)
    paths = (_unique_path(images_dir, stem, ".png"),
             _unique_path(reports_dir, stem, ".csv"),
             _unique_path(reports_dir, stem, ".txt"))
    save_image(paths[0], annotated)
    write_csv(paths[1], record)
    write_txt(paths[2], record)
    return paths
