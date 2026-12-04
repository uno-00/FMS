# login_form.py
import tkinter as tk
from tkinter import messagebox, ttk
import hashlib
import pyodbc
import configparser
import session
import cv2
import numpy as np
import base64
from PIL import Image
from io import BytesIO
import os
import sys
import time
import json
import bcrypt
from CTkMessagebox import CTkMessagebox
#for pamanausermanagemet
# from auth_service import authenticate_user, get_fms_profile

import customtkinter as ctk 
from PIL import Image

# At the top of your file (global)
_db_connection = None

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and PyInstaller bundle """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


# Try to import training helper from face_registration_form (same folder)
try:
    from FaceRegistrationForm import train_recognizer_from_db
except Exception:
    train_recognizer_from_db = None  # fallback handled later

# Tunable params
MODEL_PATH = "face_recognizer.yml"
LABEL_MAP_PATH = "label_map.json"
CONFIDENCE_THRESHOLD = 60.0   # LBPH: lower is better. Increase to be more permissive
REQUIRED_CONSISTENT_MATCHES = 3
REQUIRED_OPEN_FRAMES = 1
VARIANCE_THRESHOLD = 900      # eye variance threshold (optional)


# class LoginForm(tk.Toplevel):
class LoginForm(ctk.CTkToplevel):
    def __init__(self, master=None, on_success=None):
        super().__init__(master)
        self.master = master
        self.on_success = on_success
        self.width = 900
        self.height = 520
        # self.title("Login")
        self.title("Fund Monitoring System")
        self.resizable(False, False)
        self.configure(fg_color="#0f172a")
        
        # self.configure(bg="#2c3e50")
        # self.resizable(False, False)

        self.geometry(f"{self.width}x{self.height}")  # Set size before centering
        self.center_window()

        self.create_widgets()
        self.load_remembered_credentials()

        self.protocol("WM_DELETE_WINDOW", self.on_cancel)
        self.lift()
        self.attributes('-topmost', True)
        self.after(100, lambda: self.attributes('-topmost', False))
        self.focus_force()

    def center_window(self):
        self.update_idletasks()
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = int((screen_width - self.width) / 2)
        y = int((screen_height - self.height) / 2)
        self.geometry(f"{self.width}x{self.height}+{x}+{y}")

#     def create_widgets(self):
#         tk.Label(self, text="User Login", fg="white", bg="#2c3e50", font=("Segoe UI", 14, "bold")).pack(pady=(20, 10))

#         form_frame = tk.Frame(self, bg="#34495e")
#         form_frame.pack(padx=30, pady=10)

#         tk.Label(form_frame, text="Username:", fg="white", bg="#34495e").grid(row=0, column=0, sticky="w", pady=5)
#         self.username_entry = tk.Entry(form_frame)
#         self.username_entry.grid(row=0, column=1, pady=5)

#         tk.Label(form_frame, text="Password:", fg="white", bg="#34495e").grid(row=1, column=0, sticky="w", pady=5)
#         self.password_entry = tk.Entry(form_frame, show="*")
#         self.password_entry.grid(row=1, column=1, pady=5)

#         self.show_pw_var = tk.BooleanVar()
#         self.show_pw_check = tk.Checkbutton(
#             form_frame, text="Show Password", variable=self.show_pw_var,
#             command=self.toggle_password, bg="#34495e", fg="white",
#             activebackground="#34495e", activeforeground="white",
#             selectcolor="#2c3e50"
#         )
#         self.show_pw_check.grid(row=2, column=1, sticky="w")

#         self.remember_var = tk.BooleanVar()
#         self.remember_check = tk.Checkbutton(form_frame, text="Remember Me", variable=self.remember_var, bg="#34495e", fg="white", activebackground="#34495e", activeforeground="white",selectcolor="#2c3e50")
#         self.remember_check.grid(row=3, column=1, sticky="w")

#         button_frame = tk.Frame(self, bg="#2c3e50")
#         button_frame.pack(pady=10)

#         style = ttk.Style()
#         style.theme_use("clam")
#         style.configure("Green.TButton", foreground="white", background="#28a745", font=("Segoe UI", 10, "bold"))
#         style.map("Green.TButton", background=[("active", "#218838")])
#         style.configure("Red.TButton", foreground="white", background="#e74c3c", font=("Segoe UI", 10, "bold"))
#         style.map("Red.TButton", background=[("active", "#c0392b")])

#         login_btn = ttk.Button(button_frame, text="📥 Confirm", style="Green.TButton", command=self.login_Submit)
#         cancel_btn = ttk.Button(button_frame, text="🗙 Cancel", style="Red.TButton", command=self.on_cancel)

#         login_btn.grid(row=0, column=0, padx=10)
#         cancel_btn.grid(row=0, column=1, padx=10)

# ##        face_btn = ttk.Button(button_frame, text="😊 Face Login", style="Green.TButton", command=self.face_login)
# ##        face_btn.grid(row=1, column=0, columnspan=2, pady=10)

#         # Add a status label below buttons for live face login feedback
#         self.face_status_label = tk.Label(self, text="", fg="yellow", bg="#2c3e50", font=("Segoe UI", 10, "italic"))
#         self.face_status_label.pack(pady=(0, 10))

#         tk.Label(self, text="© 2025 Budget Section", bg="#2c3e50", fg="white", font=("Segoe UI", 8)).pack(side="bottom", pady=5)
    def create_widgets(self):
        #MAIN
        main_frame = ctk.CTkFrame(self,fg_color="#0f172a",corner_radius=0)
        main_frame.pack(fill="both", expand=True)

        main_frame.grid_columnconfigure(0, weight=1)
        main_frame.grid_columnconfigure(1, weight=1)
        main_frame.grid_rowconfigure(0, weight=1)

        #LEFT PANEL
        left_frame = ctk.CTkFrame(main_frame, fg_color="#1e293b", corner_radius=0)
        left_frame.grid(row=0, column=0, sticky="nsew")
        #Logo
        # self.logo_label = ctk.CTkLabel(left_frame, text="🏛", font=("Segoe UI Emoji",90))
        # self.logo_label.pack(pady=50)
        # ctk.CTkLabel(left_frame,text="Efficient • Secure • Reliable",font=("Segoe UI",13),text_color="#94a3b8").pack()
        
        # Logo
        logo_image = ctk.CTkImage(
            light_image=Image.open(resource_path("logo/NMP_Seal-2023_English.png")),
            dark_image=Image.open(resource_path("logo/NMP_Seal-2023_English.png")),
            size=(450, 318)
        )

        self.logo_label = ctk.CTkLabel(left_frame,image=logo_image,text="")
        self.logo_label.pack(pady=25)
        self.logo_image = logo_image
        
        
        ctk.CTkLabel(left_frame, text="Fund Monitoring System",font=("Segoe UI", 25, "bold"), text_color="white",justify="left").pack(anchor="w",padx=50,pady=(10,15))

        ctk.CTkLabel(left_frame, text="Financial Services Division", font=("Segoe UI", 15, "bold"), text_color="#cbd5e1", justify="left").pack(anchor="w",padx=50)

        #Right Panel    

        right_frame = ctk.CTkFrame(main_frame,fg_color="white",corner_radius=25)
        right_frame.grid(row=0, column=1, padx=20, pady=35, sticky="nsew")

        ctk.CTkLabel(right_frame,text="Login",font=("Segoe UI",28,"bold"),text_color="black").pack(pady=(35,10))
        ctk.CTkLabel(right_frame, text="Welcome Back", font=("Calibri",14), text_color="gray").pack(pady=(0,20))


        #USERNAME and PASSWORD
        self.username_entry = ctk.CTkEntry(right_frame,width=230, height=42, placeholder_text="Username",corner_radius=10, font=("Calibri", 15))
        self.username_entry.pack(pady=(5, 15))

        self.password_entry = ctk.CTkEntry(right_frame, width=230, height=42, placeholder_text="Password", show="*", corner_radius=10, font=("Calibri", 15))
        self.password_entry.pack(pady=(0,15))
        
        
        #OPTIONS
        self.show_pw_var = tk.BooleanVar()
        self.checkbox_password = ctk.CTkCheckBox(right_frame, text="Show Password", variable=self.show_pw_var, command=self.toggle_password, width=200, font=("Calibri", 13, "bold"))
        self.checkbox_password.pack(anchor="w", padx=110, pady=(0, 5))

        self.remember_var = tk.BooleanVar()
        self.checkbox_remember_me = ctk.CTkCheckBox(right_frame, text="Remember Me", variable=self.remember_var, width=200, font=("Calibri", 13, "bold"))
        self.checkbox_remember_me.pack(anchor="w", padx=110, pady=(0, 20))

        
        #BUTTONS LOGIN AND CANCEL
        button_frame = ctk.CTkFrame(right_frame, fg_color="transparent")
        button_frame.pack(pady=(3, 0))
        
        login_button = ctk.CTkButton(button_frame, text="Confirm", command=self.login_Submit, fg_color="#16a34a", hover_color="#15803d", text_color="white", corner_radius=10, height=40, width=120, font=("Calibri", 13, "bold"))
        cancel_button = ctk.CTkButton(button_frame, text="Cancel", command=self.on_cancel, fg_color="#dc2626", hover_color="#b91c1c", text_color="white", corner_radius=10, height=40, width=120, font=("Calibri", 13, "bold"))
        
        login_button.grid(row=0, column=0, padx=(0,10))
        cancel_button.grid(row=0, column=1)
        




    def toggle_password(self):
        self.password_entry.configure(show="" if self.show_pw_var.get() else "*")


    def get_connection(self):
        global _db_connection
        needs_new = False

        if _db_connection is None:
            needs_new = True
        else:
            try:
                # try a lightweight query to confirm it’s still alive
                _db_connection.cursor().execute("SELECT 1")
            except:
                needs_new = True

        if needs_new:
            config = configparser.ConfigParser()
            config.read("config.ini")
            server = config["database"]["server"]
            database = config["database"]["database"]
            uid = config["database"]["uid"]
            pwd = config["database"]["pwd"]
                                                                                                        #main connection
            conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};DATABASE={database};UID={uid};PWD={pwd};"
            #connection if the server can access without uid and pwd
            #conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};DATABASE={database};Trusted_Connection=yes;"
            
            _db_connection = pyodbc.connect(conn_str, autocommit=True)

        return _db_connection

    def load_remembered_credentials(self):
        if os.path.exists("remember_me.txt"):
            try:
                with open("remember_me.txt", "r") as f:
                    lines = f.read().splitlines()
                    if len(lines) == 2:
                        self.username_entry.insert(0, lines[0])
                        self.password_entry.insert(0, lines[1])
                        self.remember_var.set(True)
                        self.remember_check.select()
            except Exception:
                pass
            
    # def attempt_login(self):
    #     username = self.username_entry.get().strip()
    #     password = self.password_entry.get().strip()
    #     if not username or not password:
    #         messagebox.showwarning("Missing Fields", "Please enter both username and password.", parent=self)
    #         return

    #     try:
    #         conn = self.get_connection()
    #         cursor = conn.cursor()
    #         cursor.execute("SELECT * FROM dbo.users WHERE user_id=? AND password=?", (username, password))
    #         row = cursor.fetchone()
    #         if row:
    #             columns = [column[0] for column in cursor.description]
    #             user_data = dict(zip(columns, row))
    #             session.current_user = user_data
    #             session.user_data = user_data
    #             session.user_office = user_data.get("office")
    #             session.user_role = user_data.get("role") or user_data.get("user_type") or "User"

    #             if self.remember_var.get():
    #                 with open("remember_me.txt", "w") as f:
    #                     f.write(f"{username}\n{password}")
    #             elif os.path.exists("remember_me.txt"):
    #                 os.remove("remember_me.txt")

    #             self.withdraw()
    #             if self.on_success:
    #                 self.after(50, lambda: self.finish_login(user_data))
    #                 self.mark_user_active(username, username)
    #         else:
    #             messagebox.showerror("Login Failed", "Invalid username or password.", parent=self)
    #     except Exception as e:
    #         if self.winfo_exists():
    #             messagebox.showerror("Error", f"Login error:\n{str(e)}", parent=self)        
            
            

    def login_Submit(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        if not username or not password:
            CTkMessagebox(title="Missing Fields", message="Please enter both username and password")
            return

        try:
            #print(f"Username: {username}, Password: {password}")
            conn = self.get_connection()
            cursor = conn.cursor()
            # cursor.execute("SELECT * FROM dbo.users WHERE user_id=?", (username, ))
            cursor.execute("SELECT * FROM dbo.users WHERE user_id=? OR pamana_username=?", (username, username))
            row = cursor.fetchone()
            
            if row:
                columns = [column[0] for column in cursor.description]
                user_data = dict(zip(columns, row))
                store_password = user_data.get("password")

                if store_password and isinstance(store_password, str) and store_password.startswith("$2b$"):
                    if not bcrypt.checkpw(password.encode(), store_password.encode()):
                        messagebox.showerror("Login Failed", "Invalid username or password.", parent=self)
                        return
                else:
                    if not store_password or password != store_password:
                        messagebox.showerror("Login Failed", "Invalid username or password.", parent=self)
                        return
            #PAMANA USERMANAGEMENT            
            # if row:
            #     columns = [column[0] for column in cursor.description]
            #     user_data = dict(zip(columns, row))
            #     pamana_username = user_data.get("pamana_username")

            #     if pamana_username and pamana_username == username:
            #         success, message, mysql_user = authenticate_user(username, password)
            #         if not success:
            #             messagebox.showerror("Login Failed", message, parent=self)
            #             return
            #     else:
            #         store_password = user_data.get("password")
            #         if store_password and isinstance(store_password, str) and store_password.startswith("$2b$"):
            #             if not bcrypt.checkpw(password.encode(), store_password.encode()):
            #                 messagebox.showerror("Login Failed", "Invalid username or password.", parent=self)
            #                 return
                    else:
                        if not store_password or password != store_password:
                            messagebox.showerror("Login Failed", "Invalid username or password.", parent=self)
                            return
                
                session.current_user = user_data
                session.user_data = user_data
                session.user_office = user_data.get("office")
                session.user_role = user_data.get("role") or user_data.get("user_type") or "User"

                if self.remember_var.get():
                    with open("remember_me.txt", "w") as f:
                        f.write(f"{username}\n{password}")
                elif os.path.exists("remember_me.txt"):
                    os.remove("remember_me.txt")

                self.withdraw()
                if self.on_success:
                    self.after(50, lambda: self.finish_login(user_data))
                    self.mark_user_active(username, username)
            else:
                messagebox.showerror("Login Failed", "Invalid username or password.", parent=self)
        except Exception as e:
            if self.winfo_exists():
                print(f"Error occurred during login attempt: {str(e)}")
                messagebox.showerror("Error", f"Login error:\n{str(e)}", parent=self)

    def finish_login(self, user_data):
        self.destroy()
        if self.on_success:
            self.on_success(user_data)

    def mark_user_active(self, user_id, username):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                MERGE UserActivity AS target
                USING (SELECT ? AS UserID, ? AS Username) AS source
                ON target.UserID = source.UserID
                WHEN MATCHED THEN
                    UPDATE SET LastActive = GETDATE(), IsActive = 1
                WHEN NOT MATCHED THEN
                    INSERT (UserID, Username, LastActive, IsActive)
                    VALUES (?, ?, GETDATE(), 1);
            """, user_id, username, user_id, username)
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"[Warning] Failed to update user activity: {e}")

    def on_cancel(self):
        try:
            if session.current_user:
                self.mark_user_inactive(session.current_user.get("user_id"))
        except Exception as e:
            print(f"[Warning] Failed to mark inactive: {e}")

        self.destroy()
        if self.master:
            self.master.destroy()

    def mark_user_inactive(self, user_id):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("UPDATE UserActivity SET IsActive = 0 WHERE UserID = ?", user_id)
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"[Warning] Could not update user status: {e}")

    # ------------------ FACE LOGIN using LBPH ------------------
    def face_login(self):
        cap = None
        try:
            # check cv2.face availability
            if not hasattr(cv2, "face"):
                messagebox.showerror("Error", "cv2.face module not found. Install opencv-contrib-python.", parent=self)
                return

            face_cascade = cv2.CascadeClassifier(resource_path("cv2_data/haarcascade_frontalface_default.xml"))
            profile_cascade = cv2.CascadeClassifier(resource_path("cv2_data/haarcascade_profileface.xml"))
            eye_cascade = cv2.CascadeClassifier(resource_path("cv2_data/haarcascade_eye.xml"))
            if face_cascade.empty() or eye_cascade.empty():
                raise Exception("Failed to load Haar cascades.")

            # Ensure trained model exists; train if missing
            if not (os.path.exists(MODEL_PATH) and os.path.exists(LABEL_MAP_PATH)):
                # try to train using imported helper
                if train_recognizer_from_db is None:
                    # try to import dynamically
                    try:
                        from face_registration_form import train_recognizer_from_db as _train_fn
                        _train_fn(self.get_connection())
                    except Exception as e:
                        messagebox.showerror("Error", f"Recognizer model missing and training failed:\n{e}", parent=self)
                        return
                else:
                    try:
                        conn = self.get_connection()
                        train_recognizer_from_db(conn)
                    except Exception as e:
                        messagebox.showerror("Error", f"Failed to train recognizer: {e}", parent=self)
                        return

            # load label map
            with open(LABEL_MAP_PATH, "r", encoding="utf-8") as f:
                label_map = json.load(f)
            inv_label_map = {int(v): k for k, v in label_map.items()}

            recognizer = cv2.face.LBPHFaceRecognizer_create()
            recognizer.read(MODEL_PATH)

            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT user_id FROM dbo.users")
            cursor.fetchall()

            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                messagebox.showerror("Error", "Webcam not accessible.", parent=self)
                return

            self.face_status_label.config(text="Look at the camera...")
            self.update_idletasks()

            consecutive_matches = {}
            attempts = 0
            max_attempts = 60
            eye_open_consecutive = 0

            while attempts < max_attempts:
                attempts += 1
                ret, frame = cap.read()
                if not ret:
                    time.sleep(0.05)
                    continue

                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=3)
                if len(faces) == 0 and not profile_cascade.empty():
                    faces = profile_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)
                if len(faces) == 0:
                    self.face_status_label.config(text="No face detected...")
                    self.update_idletasks()
                    time.sleep(0.05)
                    continue

                x, y, w, h = faces[0]
                face_img = gray[y:y+h, x:x+w]
                try:
                    face_img = cv2.resize(face_img, (200, 200))
                except Exception:
                    continue
                face_img = cv2.equalizeHist(face_img)

                # Quick eye-open check (optional)
                eyes = eye_cascade.detectMultiScale(face_img)
                if len(eyes) == 0:
                    self.face_status_label.config(text="Please open your eyes...")
                    eye_open_consecutive = 0
                    self.update_idletasks()
                    time.sleep(0.05)
                    continue
                else:
                    variances = []
                    for (ex, ey, ew, eh) in eyes:
                        eye_region = face_img[ey:ey+eh, ex:ex+ew]
                        variances.append(np.var(eye_region))
                    avg_variance = np.mean(variances) if variances else 0
                    if avg_variance < VARIANCE_THRESHOLD:
                        self.face_status_label.config(text=f"Eyes too closed ({avg_variance:.0f})...")
                        eye_open_consecutive = 0
                        self.update_idletasks()
                        time.sleep(0.05)
                        continue
                    else:
                        eye_open_consecutive += 1

                # Predict using LBPH
                label, confidence = recognizer.predict(face_img)  # label:int, confidence:float (lower better)
                user_id_matched = inv_label_map.get(int(label))
                self.face_status_label.config(text=f"Attempt {attempts}/{max_attempts} - matched {user_id_matched} conf {confidence:.1f}")
                self.update_idletasks()

                if confidence <= CONFIDENCE_THRESHOLD and user_id_matched:
                    consecutive_matches[user_id_matched] = consecutive_matches.get(user_id_matched, 0) + 1
                    # clear others
                    for k in list(consecutive_matches.keys()):
                        if k != user_id_matched:
                            consecutive_matches[k] = 0

                    if consecutive_matches[user_id_matched] >= REQUIRED_CONSISTENT_MATCHES:
                        final_user = user_id_matched
                        cursor.execute("SELECT * FROM dbo.users WHERE user_id = ?", (final_user,))
                        row = cursor.fetchone()
                        if row:
                            columns = [column[0] for column in cursor.description]
                            user_data = dict(zip(columns, row))
                            session.current_user = user_data
                            session.user_data = user_data
                            session.user_office = user_data.get("office")
                            session.user_role = user_data.get("role") or user_data.get("user_type") or "User"
                            self.withdraw()
                            self.after(50, lambda: self.finish_login(user_data))
                            self.mark_user_active(final_user, user_data.get("name") or final_user)
                            cap.release()
                            self.face_status_label.config(text="")
                            return
                        else:
                            messagebox.showerror("Login Failed", "Matched user not found in database.", parent=self)
                            cap.release()
                            return

                time.sleep(0.05)

            # after attempts
            cap.release()
            self.face_status_label.config(text="")
            retry = messagebox.askretrycancel("Login Failed", "Face not recognized. Try again?", parent=self)
            if retry:
                return
            else:
                return

        except Exception as e:
            messagebox.showerror("Error", f"Face login error:\n{str(e)}", parent=self)
        finally:
            try:
                if cap is not None and cap.isOpened():
                    cap.release()
            except Exception:
                pass
            self.face_status_label.config(text="")
