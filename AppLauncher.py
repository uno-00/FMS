import tkinter as tk
from splash import show_splash
from login_form import LoginForm
import requests
import os
import subprocess
from tkinter import messagebox
from pathlib import Path
import sys

# ================== AUTO-UPDATE CONFIG ==================
try:
    from version_info import APP_VERSION
except ImportError:
    APP_VERSION = "unknown"
    
VERSION_URL = "https://raw.githubusercontent.com/Yanna0000/FMS_app_updates/main/version.txt"
DOWNLOAD_URL_TEMPLATE = "https://github.com/Yanna0000/FMS_app_updates/releases/download/v{version}/FundApp.exe"

def check_for_update():
    """Check if a new version is available based on version.txt."""
    try:
        latest_version = requests.get(VERSION_URL, timeout=5).text.strip()
        print(f"Current version: {APP_VERSION}, Latest version: {latest_version}")

        if latest_version != APP_VERSION:
            answer = messagebox.askyesno(
                "Update Available",
                f"A new version ({latest_version}) is available.\n"
                f"Would you like to download and install it now?"
            )
            if answer:
                download_and_install(latest_version)
        else:
            print("App is up to date.")
    except Exception as e:
        print(f"Update check failed: {e}")

import os
import tkinter as tk
from tkinter import messagebox
import tkinter.ttk as ttk
import requests
import subprocess

def download_and_install(version):
    """Download the new version with a styled, centered progress window and run update_helper.exe."""
    download_url = DOWNLOAD_URL_TEMPLATE.format(version=version)
    temp_file = "FundApp_new.exe"

    # Create styled, centered progress window
    progress_win = tk.Toplevel()
    progress_win.title("Updating FundApp")
    progress_win.resizable(False, False)

    width, height = 400, 120
    screen_w = progress_win.winfo_screenwidth()
    screen_h = progress_win.winfo_screenheight()
    x = int((screen_w / 2) - (width / 2))
    y = int((screen_h / 2) - (height / 2))
    progress_win.geometry(f"{width}x{height}+{x}+{y}")

    # Styling
    progress_win.configure(bg="#f0f0f0")
    tk.Label(progress_win, text=f"Downloading FundApp v{version}...", bg="#f0f0f0", font=("Segoe UI", 11)).pack(pady=(15, 5))

    style = ttk.Style()
    style.theme_use("clam")
    style.configure("TProgressbar", thickness=18, troughcolor="#e0e0e0", background="#4caf50", bordercolor="#f0f0f0", relief="flat")

    progress = ttk.Progressbar(progress_win, orient="horizontal", length=350, mode="determinate", style="TProgressbar")
    progress.pack(padx=25, pady=(0, 15))
    progress_win.update()

    try:
        response = requests.get(download_url, stream=True, timeout=30)
        response.raise_for_status()

        total_length = int(response.headers.get('content-length', 0))
        downloaded = 0

        with open(temp_file, "wb") as f:
            for chunk in response.iter_content(1024):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total_length:
                        percent = int((downloaded / total_length) * 100)
                        progress["value"] = percent
                        progress_win.update()

        progress_win.destroy()

        import subprocess
        import os

        # Use absolute path and a new console to avoid file locks
        update_exe = os.path.abspath("update_helper.exe")
        subprocess.Popen([update_exe], shell=True, creationflags=subprocess.CREATE_NEW_CONSOLE)

        # Force immediate exit to release any lock
        os._exit(0)

    except Exception as e:
        progress_win.destroy()
        messagebox.showerror("Update Failed", f"Failed to download update.\nError: {e}")

def cleanup_old_versions():
    """Remove old versioned or backup exe files and updater leftovers."""
    folder = Path(os.getcwd())

    # Only remove versioned executables like FundApp_v1.2.exe, NOT FundApp.exe
    for exe in folder.glob("FundApp_*.exe"):
        if exe.name != "FundApp.exe":  # protect main exe
            try:
                os.remove(exe)
                print(f"Deleted versioned exe: {exe}")
            except Exception:
                pass

    # Remove the renamed backup and updater script if they exist
    for filename in ["FundApp_old.exe", "run_update.py", "run_update.bat"]:
        try:
            os.remove(filename)
            print(f"Deleted leftover: {filename}")
        except Exception:
            pass

def ensure_shortcut_exists():
    """Check if desktop shortcut exists and recreate if needed."""
    desktop = Path(os.path.join(os.environ["USERPROFILE"], "Desktop"))
    shortcut_path = desktop / "FundApp.lnk"
    current_exe = Path(sys.argv[0]).resolve()

    if not shortcut_path.exists():
        print("Desktop shortcut missing. Recreating...")
        update_shortcut(current_exe)
    else:
        print("Desktop shortcut already exists.")

def update_shortcut(exe_path, shortcut_name="FundApp"):
    """Create a shortcut pointing to the current exe."""
    try:
        desktop = Path(os.path.join(os.environ["USERPROFILE"], "Desktop"))
        shortcut_path = desktop / f"{shortcut_name}.lnk"

        if shortcut_path.exists():
            os.remove(shortcut_path)

        temp_vbs = Path(os.environ["TEMP"]) / "create_shortcut.vbs"
        vbs_script = f"""
Set oWS = WScript.CreateObject("WScript.Shell")
sLinkFile = "{shortcut_path}"
Set oLink = oWS.CreateShortcut(sLinkFile)
oLink.TargetPath = "{exe_path}"
oLink.WorkingDirectory = "{os.path.dirname(exe_path)}"
oLink.IconLocation = "{exe_path}, 0"
oLink.Save
"""
        with open(temp_vbs, "w") as f:
            f.write(vbs_script)

        subprocess.run(['cscript', '//nologo', str(temp_vbs)])
        os.remove(temp_vbs)
        print(f"Shortcut created: {shortcut_path}")

    except Exception as e:
        print(f"Failed to create shortcut: {e}")

# ================== APP STARTUP ==================
def launch_login():
    root = tk.Tk()
    root.withdraw()

    def on_login_success(user_data):
        from Main_Window import TabbedForm
        root.destroy()
        app = TabbedForm(user_data)
        app.mainloop()

    login_form = LoginForm(master=root, on_success=on_login_success)
    login_form.mainloop()

if __name__ == "__main__":
    ensure_shortcut_exists()
    cleanup_old_versions()
    check_for_update()
    show_splash(launch_login)
