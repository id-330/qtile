#!/usr/bin/env python3
# pemakaian: screenshot.py save|clip
import io
import subprocess
import sys
import tkinter as tk
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageEnhance, ImageTk

DIM = 0.35  # 0 = hitam, 1 = normal. Makin kecil makin gelap.
BORDER = "#ffffff"

mode = sys.argv[1] if len(sys.argv) > 1 else "save"

data = subprocess.run(["maim"], capture_output=True).stdout
img = Image.open(io.BytesIO(data)).convert("RGB")
dim = ImageEnhance.Brightness(img).enhance(DIM)
W, H = img.size

root = tk.Tk()
root.overrideredirect(True)
root.geometry(f"{W}x{H}+0+0")
root.attributes("-topmost", True)

canvas = tk.Canvas(root, width=W, height=H, highlightthickness=0, cursor="crosshair")
canvas.pack()
dim_tk = ImageTk.PhotoImage(dim)
canvas.create_image(0, 0, anchor="nw", image=dim_tk)

state = {}


def on_press(e):
    state["x0"], state["y0"] = e.x, e.y
    state["box"] = None


def on_drag(e):
    if "x0" not in state:
        return
    x0, y0 = state["x0"], state["y0"]
    box = (max(0, min(x0, e.x)), max(0, min(y0, e.y)),
           min(W, max(x0, e.x)), min(H, max(y0, e.y)))
    if box[2] - box[0] < 2 or box[3] - box[1] < 2:
        return
    state["box"] = box
    state["bright"] = ImageTk.PhotoImage(img.crop(box))
    canvas.delete("sel")
    canvas.create_image(box[0], box[1], anchor="nw", image=state["bright"], tags="sel")
    canvas.create_rectangle(box[0], box[1], box[2] - 1, box[3] - 1,
                            outline=BORDER, width=1, tags="sel")


def on_release(e):
    box = state.get("box")
    root.destroy()
    if not box:
        return
    out = img.crop(box)
    if mode == "clip":
        buf = io.BytesIO()
        out.save(buf, "PNG")
        subprocess.run(["xclip", "-selection", "clipboard", "-t", "image/png"],
                       input=buf.getvalue())
    else:
        d = Path.home() / "Pictures" / "Screenshots"
        d.mkdir(parents=True, exist_ok=True)
        out.save(d / f"{datetime.now():%F_%H-%M-%S}.png")


canvas.bind("<ButtonPress-1>", on_press)
canvas.bind("<B1-Motion>", on_drag)
canvas.bind("<ButtonRelease-1>", on_release)
canvas.bind("<ButtonPress-3>", lambda e: root.destroy())  # klik kanan = batal
root.bind("<Escape>", lambda e: root.destroy())

root.after(50, root.focus_force)
root.mainloop()