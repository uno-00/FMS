import tkinter as tk
from tkinter import ttk
from WhatsNewFrame import WhatsNewFrame  # At the top of home_frame.py
from version_info import APP_VERSION  # Assuming this is accessible
from BulletinFrame import BulletinFrame
from VideoFrame import VideoFrame
from PIL import Image, ImageTk

class HomeFrame(tk.Frame):
    def __init__(self, parent, dark_mode=False, user_role="None"):
        super().__init__(parent)
        self.dark_mode = dark_mode
        self.user_role = user_role
        self._apply_theme()
        self._build_ui()
        # self.after(10, self._build_ui)

    def _apply_theme(self):
        if self.dark_mode:
            self.bg_color = "#2c3e50"
            self.fg_color = "#ecf0f1"
            self.highlight_color = "#34495e"
        else:
            self.bg_color = "#f0f0f0"
            self.fg_color = "#2c3e50"
            self.highlight_color = "#ffffff"
        self.configure(bg=self.bg_color)

    #orig code for newsfeed - dashboard    

    # def _build_ui(self):
    #     self.columnconfigure(0, weight=1, uniform="col")
    #     self.columnconfigure(1, weight=1, uniform="col")
    #     self.rowconfigure(0, weight=1)

    #     # === LEFT: Latest Updates + Video ===
    #     left_container = tk.Frame(self, bg=self.bg_color)
    #     left_container.grid(row=0, column=0, sticky="nsew", padx=(20, 10), pady=20)
    #     left_container.rowconfigure(0, weight=1)
    #     left_container.rowconfigure(1, weight=1)
    #     left_container.columnconfigure(0, weight=1)

    #     latest_frame = tk.LabelFrame(left_container, text="🆕 Latest Updates", bg=self.bg_color, fg=self.fg_color)
    #     latest_frame.grid(row=0, column=0, sticky="nsew", pady=(0, 15))
    #     self._build_latest_updates(latest_frame)

    #     video_frame = tk.LabelFrame(left_container, text="🎥 Video", bg=self.bg_color, fg=self.fg_color)
    #     video_frame.grid(row=1, column=0, sticky="nsew")
    #     self._build_video_section(video_frame)

    #     # === RIGHT: Bulletin + Announcer Image ===
    #     right_container = tk.Frame(self, bg=self.bg_color)
    #     right_container.grid(row=0, column=1, sticky="nsew", padx=(10, 20), pady=20)
    #     right_container.rowconfigure(0, weight=13)
    #     right_container.rowconfigure(1, weight=1)  # Allow space for image
    #     right_container.columnconfigure(0, weight=1)

    #     bulletin_frame = tk.LabelFrame(right_container, text="📌 Bulletin", bg=self.bg_color, fg=self.fg_color)
    #     bulletin_frame.grid(row=0, column=0, sticky="nsew")
    #     self._build_bulletin(bulletin_frame)

    #     # === Announcer Image with Bottom-Aligned Centered Text on Left ===
    #     try:
    #         image = Image.open("announcer.png")
    #         image = image.resize((180, 180), Image.LANCZOS)
    #         self.announcer_photo = ImageTk.PhotoImage(image)

    #         # Parent bottom frame at the bottom of right_container
    #         bottom_frame = tk.Frame(right_container, bg=self.bg_color)
    #         bottom_frame.grid(row=1, column=0, sticky="sew", pady=(10, 10), padx=(10, 10))
    #         bottom_frame.columnconfigure(0, weight=1)  # Text area stretches
    #         bottom_frame.columnconfigure(1, weight=0)  # Image fixed

    #         # Text area (left side, stretches)
    #         text_frame = tk.Frame(bottom_frame, bg=self.bg_color)
    #         text_frame.grid(row=0, column=0, sticky="sew")
    #         text_frame.columnconfigure(0, weight=1)

    #         # Centered copyright label
    #         copyright_label = tk.Label(
    #             text_frame,
    #             text="© 2025 Budget Section. All rights reserved.\nThis software is proprietary and intended solely for authorized personnel.",
    #             bg=self.bg_color,
    #             fg=self.fg_color,
    #             font=("Arial", 9),
    #             justify="center"
    #         )
    #         copyright_label.grid(row=0, column=0, sticky="s", pady=(0, 5))  # push lower

    #         # Image stays on the bottom-right
    #         image_label = tk.Label(bottom_frame, image=self.announcer_photo, bg=self.bg_color)
    #         image_label.grid(row=0, column=1, sticky="se", padx=(10, 0), pady=(0, 5))

    #     except Exception as e:
    #         print("Failed to load image:", e)
    
    def _build_ui(self):
        self.columnconfigure(0, weight=1, uniform="col")
        self.columnconfigure(1, weight=1, uniform="col")
        self.rowconfigure(0, weight=1)

        # === LEFT: Latest Updates + Video ===
        left_container = tk.Frame(self, bg=self.bg_color)
        left_container.grid(row=0, column=0, sticky="nsew", padx=(20, 10), pady=20)
        left_container.rowconfigure(0, weight=1)
        left_container.rowconfigure(1, weight=1)
        left_container.columnconfigure(0, weight=1)

        latest_card, latest_body = self.create_card(left_container, "Latest Updates", "#185FA5")
        latest_card.grid(row=0, column=0, sticky="nsew", pady=(0, 15))
        self._build_latest_updates(latest_body)

        video_card, video_body = self.create_card(left_container, "Video", "#6C5CE7")
        video_card.grid(row=1, column=0, sticky="nsew")
        self._build_video_section(video_body)

        # Bulleting Image
        right_container = tk.Frame(self, bg=self.bg_color)
        right_container.grid(row=0, column=1, sticky="nsew", padx=(10, 20), pady=20)
        right_container.rowconfigure(0, weight=13)
        right_container.rowconfigure(1, weight=1) 
        right_container.columnconfigure(0, weight=1)

        bulletin_card, bulletin_body = self.create_card(right_container, "Bulletin", "#0EC286")
        bulletin_card.grid(row=0, column=0, sticky="nsew")
        self._build_bulletin(bulletin_body)

        try:
            image = Image.open("announcer.png")
            image = image.resize((180, 180), Image.LANCZOS)
            self.announcer_photo = ImageTk.PhotoImage(image)

            # Parent bottom frame at the bottom of right_container
            bottom_frame = tk.Frame(right_container, bg=self.bg_color)
            bottom_frame.grid(row=1, column=0, sticky="sew", pady=(10, 10), padx=(10, 10))
            bottom_frame.columnconfigure(0, weight=1)  
            bottom_frame.columnconfigure(1, weight=0)  
            # Text area (left side, stretches)
            text_frame = tk.Frame(bottom_frame, bg=self.bg_color)
            text_frame.grid(row=0, column=0, sticky="sew")
            text_frame.columnconfigure(0, weight=1)

            # Centered copyright label
            copyright_label = tk.Label(
                text_frame,
                text="© 2025 Budget Section. All rights reserved.\nThis software is proprietary and intended solely for authorized personnel.",
                bg=self.bg_color,
                fg=self.fg_color,
                font=("Arial", 9),
                justify="center"
            )
            copyright_label.grid(row=0, column=0, sticky="s", pady=(0, 5))  # push lower

            # Image stays on the bottom-right
            image_label = tk.Label(bottom_frame, image=self.announcer_photo, bg=self.bg_color)
            image_label.grid(row=0, column=1, sticky="se", padx=(10, 0), pady=(0, 5))

        except Exception as e:
            print("Failed to load image:", e)
        
            
            
    #NEW ADD
    def create_card(self, parent, title, accent_color):
        # Outer card frame
        card = tk.Frame(
            parent,
            bg=self.bg_color,
            highlightbackground=accent_color,
            highlightthickness=2,  # visible accent border
            bd=0
        )

        # Header bar
        header = tk.Frame(card, bg=accent_color, height=28)
        header.pack(fill="x")

        # Title label
        title_label = tk.Label(
            header,
            text=title,
            bg=accent_color,
            fg="white",
            font=("Segoe UI", 15, "bold"),
            anchor="w",
            padx=10
        )
        title_label.pack(fill="x")

        # Body area (your existing build functions go here)
        body = tk.Frame(card, bg=self.bg_color)
        body.pack(fill="both", expand=True, padx=10, pady=10)

        return card, body

    def _build_latest_updates(self, frame):
        for widget in frame.winfo_children():
            widget.destroy()

        embedded_whats_new = WhatsNewFrame(
            master=frame,
            version=APP_VERSION,
            dark_mode=self.dark_mode,
            user_role=self.user_role if hasattr(self, "user_role") else "None"
        )
        embedded_whats_new.embedded = True  # ✅ mark as embedded
        embedded_whats_new.pack(fill="both", expand=True)

    def _build_bulletin(self, frame):
        for widget in frame.winfo_children():
            widget.destroy()

        bulletin = BulletinFrame(
            master=frame,
            user_role=self.user_role,
            bg_color=self.bg_color,
            fg_color=self.fg_color
        )
        bulletin.pack(fill="both", expand=True)

    def _build_video_section(self, frame):
        for widget in frame.winfo_children():
            widget.destroy()

        video_frame = VideoFrame(
            master=frame,
            user_role=self.user_role,
            bg_color=self.bg_color,
            fg_color=self.fg_color
        )
        video_frame.pack(fill="both", expand=True)


# ==== TEST WINDOW ====
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Home")
    root.geometry("1000x600")
    frame = HomeFrame(root, dark_mode=True, user_role="Administrator")
    frame.pack(fill="both", expand=True)
    root.mainloop()
