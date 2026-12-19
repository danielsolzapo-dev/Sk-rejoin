"""Small, per-Tk-root image cache. Keep the Windows ICO independent of header art."""
from pathlib import Path
import sys
import tkinter as tk

ART = Path(getattr(sys, '_MEIPASS', Path(__file__).parent)) / 'artwork'


def icon(widget, name, pixels):
    root = widget._root()
    size = min(128, max(12, round(pixels)))
    cache = vars(root).setdefault('_sk_icons', {})
    key = (name, size)
    if key not in cache:
        path = ART / (name + '.png')
        try:
            from PIL import Image, ImageTk
            with Image.open(path) as source:
                image = source.convert('RGBA')
                image.thumbnail((size, size), Image.Resampling.LANCZOS)
                cache[key] = ImageTk.PhotoImage(image, master=root)
        except (ImportError, OSError, ValueError, tk.TclError):
            try:
                image = tk.PhotoImage(master=root, file=str(path))
                cache[key] = image.subsample(max(1, (image.width()+size-1)//size))
            except tk.TclError:
                cache[key] = None
    return cache[key]


def tray_image(assets):
    from PIL import Image
    for name in ('portrait.png', 'sk.ico', 'header.png'):
        try:
            with Image.open(assets / 'artwork' / name) as img:
                return img.convert('RGBA')
        except (OSError, ValueError):
            continue
    from PIL import ImageDraw
    image = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((1, 1, 62, 62), radius=14, fill='#4938B4')
    draw.text((31, 31), 'SK', anchor='mm', fill='white', font_size=26)
    return image
