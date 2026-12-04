import tkinter as tk
from tkinter import ttk, messagebox
import configparser
import os

CONFIG_FILE = "config.ini"

FIELD_MAP = {
    "server": "SERVER",
    "database": "DATABASE",
    # "uid": "USER_ID",
    # "pwd": "PASSWORD"
}

class ConfigEditor(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("FMS Config Utility")
        self.configure(bg="#34495e")
        self.resizable(False, False)

        self.config_parser = configparser.ConfigParser()
        self.entries = {}  # {(section, key): entry}
        self.edit_mode = False

        self.center_window(400, 300)
        self.build_ui()
        self.load_config()


    def build_ui(self):
        self.main_frame = tk.Frame(self, bg="#2c3e50", padx=20, pady=15)
        self.main_frame.pack(fill="both", expand=True, padx=15, pady=15)

        # Header
        header = tk.Label(
            self.main_frame,
            text="⚙️ Configuration Settings",
            font=("Segoe UI", 14, "bold"),
            bg="#2c3e50",          # match main_frame
            fg="#ecf0f1"           # light text
        )
        header.pack(pady=(0, 15))

        # Fields container
        self.fields_frame = tk.Frame(self.main_frame, bg="#2c3e50", bd=0)
        self.fields_frame.pack(fill="both", expand=False, padx=5, pady=5)

        # Button container
        self.button_frame = tk.Frame(self.main_frame, bg="#2c3e50")
        self.button_frame.pack(pady=(15, 0))

        self.edit_button = tk.Button(
            self.button_frame,
            text="✏️ Edit",
            width=12,
            bg="#2980b9",
            fg="white",
            activebackground="#3498db",
            activeforeground="white",
            relief="flat",
            font=("Segoe UI", 10, "bold"),
            cursor="hand2",
            command=self.toggle_edit
        )
        self.edit_button.grid(row=0, column=0, padx=8, ipadx=4, ipady=2)

        self.cancel_button = tk.Button(
            self.button_frame,
            text="Cancel",
            width=12,
            bg="#c0392b",
            fg="white",
            activebackground="#e74c3c",
            activeforeground="white",
            relief="flat",
            font=("Segoe UI", 10, "bold"),
            cursor="hand2",
            command=self.cancel_edit
        )
        self.cancel_button.grid(row=0, column=1, padx=8, ipadx=4, ipady=2)
        self.cancel_button.grid_remove()

    def center_window(self, width, height):
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")


    def load_config(self):
        if not os.path.exists(CONFIG_FILE):
            messagebox.showerror("Error", f"{CONFIG_FILE} not found!")
            return

        self.config_parser.read(CONFIG_FILE)

        for widget in self.fields_frame.winfo_children():
            widget.destroy()

        self.entries.clear()

        for section in self.config_parser.sections():
            for key in self.config_parser[section]:
                value = self.config_parser[section][key]

                row = tk.Frame(self.fields_frame, bg="#3c5a6d")
                row.pack(fill="x", pady=4)

                display_name = FIELD_MAP.get(key.lower(), key.upper())

                label = tk.Label(
                    row,
                    text=f"{display_name}:",
                    width=14,
                    anchor="w",
                    bg="#3c5a6d",         # match row bg
                    fg="#ecf0f1",         # light text
                    font=("Segoe UI", 9, "bold")
                )
                label.pack(side="left")

                entry = ttk.Entry(row, width=30)
                entry.insert(0, value)
                entry.configure(state="readonly", show="*" if key.lower() in ("pwd", "password") else "")
                entry.pack(side="left", fill="x", expand=True)

                self.entries[(section, key)] = entry

    def toggle_edit(self):
        if not self.edit_mode:
            for (section, key), entry in self.entries.items():
                entry.configure(state="normal", show="*" if key.lower() in ("pwd", "password") else "")
            self.edit_mode = True
            self.edit_button.config(text="💾 Save", command=self.save_config, bg="#27ae60")
            self.cancel_button.grid()
        else:
            self.save_config()

    def cancel_edit(self):
        self.edit_mode = False
        self.edit_button.config(text="✏️ Edit", command=self.toggle_edit, bg="#3498db")
        self.cancel_button.grid_remove()
        self.load_config()

    def save_config(self):
        for (section, key), entry in self.entries.items():
            self.config_parser[section][key] = entry.get()

        with open(CONFIG_FILE, "w") as configfile:
            self.config_parser.write(configfile)

        messagebox.showinfo("Saved", "Configuration updated successfully.")

        for (section, key), entry in self.entries.items():
            entry.configure(state="readonly", show="*" if key.lower() in ("pwd", "password") else "")

        self.edit_mode = False
        self.edit_button.config(text="✏️ Edit", command=self.toggle_edit, bg="#3498db")
        self.cancel_button.grid_remove()

if __name__ == "__main__":
    app = ConfigEditor()
    app.mainloop()
