import tkinter as tk
from tkinter import ttk, messagebox
import os
import time
import subprocess
import threading
import shutil
import psutil

LOG_FILE = "update_log.txt"

def log_error(msg):
    with open(LOG_FILE, "a") as log:
        log.write(msg + "\n")

def is_process_running(name):
    """Check if any process with given name is running."""
    for proc in psutil.process_iter(['name']):
        try:
            if name.lower() in proc.info['name'].lower():
                return True
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return False

def do_update(progress_bar, status_label, root):
    try:
        def update_ui(progress, message):
            progress_bar["value"] = progress
            status_label.config(text=message)
            root.update_idletasks()

        update_ui(10, "Waiting for app to close...")
        for _ in range(10):  # wait max 10 seconds
            if not is_process_running("FundApp.exe"):
                break
            time.sleep(1)
        else:
            raise RuntimeError("FundApp.exe is still running after 10 seconds.")

        update_ui(30, "Renaming old version...")
        if not os.path.exists("FundApp.exe"):
            raise FileNotFoundError("FundApp.exe not found.")
        shutil.move("FundApp.exe", "FundApp_old.exe")

        update_ui(50, "Replacing with new version...")
        if not os.path.exists("FundApp_new.exe"):
            raise FileNotFoundError("FundApp_new.exe not found.")
        shutil.move("FundApp_new.exe", "FundApp.exe")

        update_ui(70, "Finishing up...")
        # Show VBS popup notification
        notify_vbs = "notify_update.vbs"
        with open(notify_vbs, "w") as f:
            f.write(
                'Set WshShell = CreateObject("WScript.Shell")\n'
                'WshShell.Popup "Update completed successfully!", 2, "FundApp Updater", 64\n'
            )
        subprocess.Popen(["cscript.exe", "//nologo", notify_vbs], creationflags=subprocess.CREATE_NO_WINDOW)

        # Try to delete old version
        for attempt in range(5):
            try:
                if os.path.exists("FundApp_old.exe"):
                    os.remove("FundApp_old.exe")
                break
            except Exception as e:
                log_error(f"Attempt {attempt+1}: Failed to delete FundApp_old.exe - {e}")
                time.sleep(1)

        # Cleanup
        if os.path.exists(notify_vbs):
            os.remove(notify_vbs)
        if os.path.exists("FundApp_new.exe"):
            try:
                os.remove("FundApp_new.exe")
            except Exception:
                pass

        update_ui(100, "Launching updated app...")
        time.sleep(0.5)

        # Launch new version silently
        if os.path.exists("FundApp.exe"):
            subprocess.Popen(["FundApp.exe"], creationflags=subprocess.CREATE_NO_WINDOW)
        else:
            log_error("FundApp.exe not found after update.")

        root.destroy()

    except Exception as e:
        log_error(f"Update failed: {e}")
        try:
            messagebox.showerror("Update Error", f"Update failed:\n{e}")
        except:
            print(f"Update failed: {e}")
        root.destroy()

def center_window(root, width, height):
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    x = (screen_width - width) // 2
    y = (screen_height - height) // 2
    root.geometry(f"{width}x{height}+{x}+{y}")

def show_progress_window():
    root = tk.Tk()
    root.title("Updating FundApp")
    center_window(root, 400, 150)
    root.configure(bg="#f0f0f0")
    root.resizable(False, False)

    # Disable close (X) button
    root.protocol("WM_DELETE_WINDOW", lambda: None)
    
    tk.Label(root, text="Installing update...", bg="#f0f0f0", font=("Segoe UI", 11)).pack(pady=(15, 5))
    status_label = tk.Label(root, text="Preparing update...", bg="#f0f0f0", font=("Segoe UI", 9))
    status_label.pack(pady=(0, 10))

    style = ttk.Style()
    style.theme_use("clam")
    style.configure("TProgressbar", thickness=18, troughcolor="#e0e0e0", background="#4caf50")

    progress_bar = ttk.Progressbar(root, orient="horizontal", length=350, mode="determinate", style="TProgressbar")
    progress_bar.pack(pady=(0, 15))

    threading.Thread(target=do_update, args=(progress_bar, status_label, root), daemon=True).start()

    root.mainloop()

if __name__ == "__main__":
    show_progress_window()
