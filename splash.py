import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
import os
import sys

def resource_path(relative_path):
    """ Get absolute path to resource (for development and PyInstaller .exe) """
    base_path = getattr(sys, '_MEIPASS', os.path.abspath("."))
    return os.path.join(base_path, relative_path)

def show_splash(start_main_app_callback):
    splash = tk.Tk()
    splash.overrideredirect(True)
    splash.configure(bg="white")

    width, height = 420, 300
    x = (splash.winfo_screenwidth() - width) // 2
    y = (splash.winfo_screenheight() - height) // 2
    splash.geometry(f"{width}x{height}+{x}+{y}")

    # Placeholder for image
    logo_label = tk.Label(splash, bg="white")
    logo_label.pack(pady=(20, 10))

    tk.Label(splash, text="National Museum Fund Monitoring System",
             font=("Segoe UI", 11, "bold"), bg="white", fg="#2c3e50").pack()
    tk.Label(splash, text="Loading, please wait...",
             font=("Segoe UI", 10), bg="white", fg="#7f8c8d").pack(pady=(5, 10))

    progress = ttk.Progressbar(splash, orient="horizontal", length=300, mode="determinate")
    progress.pack(pady=(10, 20))
    progress["maximum"] = 100

    def load_logo():
        logo_path = resource_path("FMS.png")
        print("Resolved logo path:", logo_path)
        if os.path.exists(logo_path):
            try:
                img = Image.open(logo_path).resize((180, 120))
                logo = ImageTk.PhotoImage(img)
                logo_label.config(image=logo)
                logo_label.image = logo  # ✅ Required to keep reference
            except Exception as e:
                print("Error loading logo:", e)
                logo_label.config(text="[Error loading logo]", fg="red", bg="white")
        else:
            logo_label.config(text="[LOGO HERE]", fg="gray", bg="white", font=("Segoe UI", 12))

    def update_progress(i=0):
        if i <= 100:
            progress["value"] = i
            splash.after(15, lambda: update_progress(i + 1))
        else:
            splash.destroy()
            start_main_app_callback()

    # ✅ Safe: Defer actions until after mainloop starts
    splash.after(0, load_logo)
    splash.after(0, lambda: update_progress(0))

    splash.mainloop()
