# face_registration_form.py
import tkinter as tk
from tkinter import messagebox, ttk
import cv2
import base64
from PIL import Image, ImageTk
from io import BytesIO
import session
import pyodbc
import configparser
import os
import sys
import time
import math
import numpy as np
import json
import configparser
import os
import pyodbc

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and PyInstaller bundle """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


class FaceRegistrationForm(tk.Toplevel):
    def __init__(self, master=None):
        super().__init__(master)
        self.title("Face Registration")
        self.geometry("970x650")
        self.configure(bg="#2c3e50")
        self.resizable(False, False)

        if not session.current_user:
            messagebox.showerror("Error", "No logged-in user found. Please login first.", parent=self)
            self.destroy()
            return

        self.user_id = session.current_user.get("user_id")
        self.username = session.current_user.get("name") or str(self.user_id)

        # Load cascades
        cascade_path = resource_path("cv2_data/haarcascade_frontalface_default.xml")
        self.face_cascade = cv2.CascadeClassifier(cascade_path)
        if self.face_cascade.empty():
            messagebox.showerror("Error", "Failed to load face detector.", parent=self)
            self.destroy()
            return

        profile_cascade_path = resource_path("cv2_data/haarcascade_profileface.xml")
        self.profile_cascade = cv2.CascadeClassifier(profile_cascade_path)
        if self.profile_cascade.empty():
            # profile is optional; continue but log
            self.profile_cascade = None

        eye_cascade_path = resource_path("cv2_data/haarcascade_eye.xml")
        self.eye_cascade = cv2.CascadeClassifier(eye_cascade_path)
        if self.eye_cascade.empty():
            self.eye_cascade = None

        self.cap = None
        self.required_angles = ["front", "left", "right", "up", "down"]

        # Store list of captured images per angle (grayscale 200x200 numpy arrays)
        self.captured_faces = {angle: [] for angle in self.required_angles}

        # Selected shot index per angle (None if not selected)
        self.selected_shot_indices = {angle: None for angle in self.required_angles}

        self.last_capture_time = {angle: 0 for angle in self.required_angles}
        self.capture_delay_seconds = 2  # seconds between captures per angle

        self.selected_angle = None  # currently selected angle in preview
        self.selected_shot_index = None  # currently selected shot index for that angle

        self.create_widgets()
        self.start_webcam()
        self.center_window()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def start_webcam(self):
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            messagebox.showerror("Error", "Cannot access webcam.", parent=self)
            self.destroy()
            return
        self.update_frame()

    def center_window(self):
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def create_widgets(self):
        title_label = tk.Label(self, text=f"Register face for user: {self.username}",
                               fg="white", bg="#2c3e50", font=("Segoe UI", 16, "bold"))
        title_label.pack(pady=10)

        main_frame = tk.Frame(self, bg="#2c3e50")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10)

        # Left: video feed
        left_frame = tk.Frame(main_frame, bg="#2c3e50")
        left_frame.pack(side=tk.LEFT, padx=10, pady=10, fill=tk.Y)

        self.video_label = tk.Label(left_frame, bg="#2c3e50")
        self.video_label.pack(padx=10, pady=10)

        buttons_frame = tk.Frame(left_frame, bg="#2c3e50")
        buttons_frame.pack(pady=10)

        self.retake_button = ttk.Button(buttons_frame, text="Retake Selected Angle", command=self.retake_selected_angle, state=tk.DISABLED)
        self.retake_button.pack(side=tk.LEFT, padx=5)

        self.save_button = ttk.Button(buttons_frame, text="Save All", command=self.save_all_faces, state=tk.DISABLED)
        self.save_button.pack(side=tk.LEFT, padx=5)

        # Right: previews + instructions
        right_frame = tk.Frame(main_frame, bg="#2c3e50")
        right_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)

        instr_label = tk.Label(right_frame, text="Instructions:",
                               fg="white", bg="#2c3e50", font=("Segoe UI", 14, "bold"))
        instr_label.pack(pady=(0,5))

        self.status_label = tk.Label(right_frame, text="Please face the camera and slowly move your head.",
                                     fg="lightgreen", bg="#2c3e50", font=("Segoe UI", 12), wraplength=280, justify=tk.LEFT)
        self.status_label.pack(pady=(0,10))

        previews_label = tk.Label(right_frame, text="Captured Shots:",
                                  fg="white", bg="#2c3e50", font=("Segoe UI", 14, "bold"))
        previews_label.pack(pady=(0,5))

        # Scrollable canvas for previews
        self.preview_canvas = tk.Canvas(right_frame, width=300, height=320, bg="#2c3e50", highlightthickness=0)
        self.preview_scrollbar = ttk.Scrollbar(right_frame, orient="vertical", command=self.preview_canvas.yview)
        self.preview_canvas.configure(yscrollcommand=self.preview_scrollbar.set)

        self.preview_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=False)
        self.preview_scrollbar.pack(side=tk.LEFT, fill=tk.Y)

        self.preview_inner_frame = tk.Frame(self.preview_canvas, bg="#2c3e50")
        self.preview_canvas.create_window((0,0), window=self.preview_inner_frame, anchor="nw")

        self.preview_inner_frame.bind("<Configure>", lambda e: self.preview_canvas.configure(scrollregion=self.preview_canvas.bbox("all")))

        self.preview_canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        # For each angle, create LabelFrame to hold shots
        self.angle_frames = {}
        self.angle_shot_frames = {}
        for angle in self.required_angles:
            angle_frame = tk.LabelFrame(self.preview_inner_frame, text=angle.capitalize(), fg="white", bg="#34495e", font=("Segoe UI", 12, "bold"))
            angle_frame.pack(pady=5, fill=tk.X)
            self.angle_frames[angle] = angle_frame

            shots_frame = tk.Frame(angle_frame, bg="#2c3e50")
            shots_frame.pack(fill=tk.X, padx=5, pady=5)
            self.angle_shot_frames[angle] = shots_frame

    def _on_mousewheel(self, event):
        self.preview_canvas.yview_scroll(int(-1*(event.delta/120)), "units")

    def update_frame(self):
        if not self.cap or not self.cap.isOpened():
            return

        ret, frame = self.cap.read()
        if not ret:
            self.status_label.config(text="Failed to capture webcam frame.", fg="red")
            self.after(1000, self.update_frame)
            return

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        now = time.time()

        instructions = []

        for angle in self.required_angles:
            # Only capture if delay passed
            if now - self.last_capture_time[angle] < self.capture_delay_seconds:
                continue

            # Skip if max shots reached
            if len(self.captured_faces[angle]) >= 3:
                continue

            # Use frontal detector primarily
            faces = self.face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)
            if len(faces) == 0 and self.profile_cascade is not None:
                faces = self.profile_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)
            if len(faces) == 0:
                instructions.append(f"Please turn your head to {angle}...")
                continue

            (x, y, w, h) = faces[0]

            min_face_size = 80
            if w < min_face_size or h < min_face_size:
                instructions.append(f"Move closer for {angle} face...")
                continue

            face_roi_gray = gray[y:y+h, x:x+w]
            if self.eye_cascade is not None:
                eyes = self.eye_cascade.detectMultiScale(face_roi_gray)
            else:
                eyes = []

            if len(eyes) < 1:
                instructions.append(f"Please open your eyes for {angle} face...")
                continue

            # Normalize: resize to 200x200 grayscale and equalize
            try:
                face_norm = cv2.resize(face_roi_gray, (200, 200))
            except Exception:
                continue
            face_norm = cv2.equalizeHist(face_norm)

            # Append new shot for this angle (store numpy array)
            self.captured_faces[angle].append(face_norm.copy())
            self.selected_angle = angle
            self.selected_shot_index = len(self.captured_faces[angle]) - 1
            self.selected_shot_indices[angle] = self.selected_shot_index
            self.last_capture_time[angle] = now

            # Draw rectangle on main frame for captured face
            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)

            self.status_label.config(
                text=f"Captured {angle} face! ({sum(len(s) for s in self.captured_faces.values())} shots total)",
                fg="lightgreen"
            )

            # Update previews
            self.update_previews()

            # Only capture one angle per frame to avoid duplicates
            break

        # Instructions fallback
        if instructions:
            self.status_label.config(text=instructions[0], fg="yellow")

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(rgb_frame)
        imgtk = ImageTk.PhotoImage(image=img)

        self.video_label.imgtk = imgtk
        self.video_label.configure(image=imgtk)

        self.after(30, self.update_frame)

    def update_previews(self):
        # Clear previews
        for angle, frame in self.angle_shot_frames.items():
            for widget in frame.winfo_children():
                widget.destroy()

        # Create thumbnails per angle
        for angle, shots in self.captured_faces.items():
            frame = self.angle_shot_frames[angle]
            for idx, img_gray in enumerate(shots):
                pil_img = Image.fromarray(img_gray).convert("L").resize((60, 60))
                imgtk = ImageTk.PhotoImage(pil_img)

                lbl = tk.Label(frame, image=imgtk, bd=2, relief=tk.SOLID, cursor="hand2")
                lbl.image = imgtk
                lbl.pack(side=tk.LEFT, padx=2, pady=2)
                lbl.bind("<Button-1>", lambda e, a=angle, i=idx: self.select_shot(a, i))

                if angle == self.selected_angle and idx == self.selected_shot_index:
                    lbl.config(relief=tk.RAISED, bd=4)

        self.save_button.config(state=tk.NORMAL if any(len(s) > 0 for s in self.captured_faces.values()) else tk.DISABLED)
        self.retake_button.config(state=tk.NORMAL if self.selected_angle else tk.DISABLED)

    def select_shot(self, angle, idx):
        self.selected_angle = angle
        self.selected_shot_index = idx
        self.selected_shot_indices[angle] = idx
        self.status_label.config(text=f"Selected {angle} shot #{idx+1} for saving or retake", fg="lightblue")
        self.update_previews()

    def retake_selected_angle(self):
        if not self.selected_angle:
            messagebox.showwarning("Warning", "No angle selected to retake.", parent=self)
            return

        angle = self.selected_angle
        self.captured_faces[angle].clear()
        self.selected_shot_indices[angle] = None
        self.selected_angle = None
        self.selected_shot_index = None

        self.status_label.config(text=f"Cleared all shots for {angle}. Please turn your head to {angle} to recapture.", fg="yellow")
        self.update_previews()

    def save_all_faces(self):
        success_any = False
        for angle in self.required_angles:
            shots = self.captured_faces.get(angle, [])
            if not shots:
                continue
            # Save selected shot or first if none selected
            idx = self.selected_shot_indices.get(angle)
            if idx is None or idx >= len(shots):
                idx = 0
            img_gray = shots[idx]
            if self.save_face_to_db(angle, img_gray):
                success_any = True

        if success_any:
            messagebox.showinfo("Success", "Selected face angles saved successfully!", parent=self)
            # retrain recognizer after successful save
            try:
                conn = self.get_connection()
                train_recognizer_from_db(conn)
                messagebox.showinfo("Info", "Face recognizer retrained.", parent=self)
            except Exception as e:
                messagebox.showwarning("Warning", f"Failed to retrain recognizer: {e}", parent=self)
        else:
            messagebox.showwarning("Warning", "No faces were saved.", parent=self)

        if self.cap and self.cap.isOpened():
            self.cap.release()
            self.cap = None
        self.destroy()

    def save_face_to_db(self, face_angle, img_gray):
        try:
            pil_img = Image.fromarray(img_gray)
            buffered = BytesIO()
            pil_img.save(buffered, format="PNG")
            img_bytes = buffered.getvalue()
            img_base64 = base64.b64encode(img_bytes).decode('utf-8')

            conn = self.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT COUNT(*) FROM dbo.UserFaces WHERE user_id = ? AND face_angle = ?
            """, (self.user_id, face_angle))
            count = cursor.fetchone()[0]
            if count > 0:
                cursor.execute("""
                    UPDATE dbo.UserFaces SET face_image_base64 = ? WHERE user_id = ? AND face_angle = ?
                """, (img_base64, self.user_id, face_angle))
            else:
                cursor.execute("""
                    INSERT INTO dbo.UserFaces (user_id, face_angle, face_image_base64)
                    VALUES (?, ?, ?)
                """, (self.user_id, face_angle, img_base64))

            conn.commit()
            cursor.close()
            conn.close()

            return True

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save {face_angle} face image to database:\n{e}", parent=self)
            return False



    def get_connection(self):
        config = configparser.ConfigParser()

        if not os.path.exists("config.ini"):
            raise FileNotFoundError("Missing config.ini")

        config.read("config.ini")

        server = config["database"]["server"]
        database = config["database"]["database"]

        conn_str = (
            "DRIVER={ODBC Driver 17 for SQL Server};"
            f"SERVER={server};"
            f"DATABASE={database};"
            "Trusted_Connection=yes;"
            "TrustServerCertificate=yes;"
            "Encrypt=yes;"
            "Connection Timeout=5;"
        )

        return pyodbc.connect(conn_str)

    def on_close(self):
        if any(len(shots) == 0 for shots in self.captured_faces.values()):
            if not messagebox.askyesno(
                "Confirm Exit",
                "You have not captured all required face angles. Exit anyway?",
                parent=self
            ):
                return
        if self.cap and self.cap.isOpened():
            self.cap.release()
        self.destroy()


# TRAINING helper (module-level so login_form.py can import it)
def train_recognizer_from_db(conn=None, output_model_path="face_recognizer.yml", label_map_path="label_map.json"):
    """
    Loads all UserFaces from DB, converts to grayscale 200x200 numpy arrays,
    trains LBPH recognizer and writes model+label map to disk.
    """
    import os
    import json
    import cv2
    import numpy as np
    from io import BytesIO
    from PIL import Image
    import base64

    if conn is None:
        # try to create a connection using config.ini in cwd
        config = configparser.ConfigParser()
        if not os.path.exists("config.ini"):
            raise FileNotFoundError("Missing config.ini file")
        config.read("config.ini")
        server = config["database"]["server"]
        database = config["database"]["database"]
        uid = config["database"]["uid"]
        pwd = config["database"]["pwd"]
        conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};DATABASE={database};UID={uid};PWD={pwd};"
        conn = pyodbc.connect(conn_str)

    cursor = conn.cursor()
    cursor.execute("SELECT user_id, face_image_base64 FROM dbo.UserFaces")
    rows = cursor.fetchall()
    if not rows:
        cursor.close()
        conn.close()
        raise RuntimeError("No face images found in DB to train recognizer.")

    images = []
    labels = []
    label_map = {}
    current_label = 0

    for (user_id, base64_img) in rows:
        try:
            img_data = base64.b64decode(base64_img)
            pil = Image.open(BytesIO(img_data)).convert("L")
            np_img = np.array(pil)
            # ensure normalized size
            face_resized = cv2.resize(np_img, (200, 200))
            face_resized = cv2.equalizeHist(face_resized)
            if user_id not in label_map:
                label_map[user_id] = current_label
                current_label += 1
            images.append(face_resized)
            labels.append(label_map[user_id])
        except Exception:
            continue

    if not images:
        cursor.close()
        conn.close()
        raise RuntimeError("No valid images found to train recognizer.")

    # ensure cv2.face exists
    if not hasattr(cv2, "face"):
        cursor.close()
        conn.close()
        raise RuntimeError("cv2.face module not found. Install opencv-contrib-python.")

    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.train(images, np.array(labels))

    recognizer.write(output_model_path)
    with open(label_map_path, "w", encoding="utf-8") as f:
        json.dump(label_map, f, ensure_ascii=False, indent=2)

    cursor.close()
    conn.close()
    return output_model_path, label_map_path
