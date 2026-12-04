import tkinter as tk
from tkinter import messagebox
import webbrowser
import pyodbc
import configparser
import re
import urllib.request
from PIL import Image, ImageTk
import io
import socket
import os
import configparser
import os
import pyodbc
import session
from audit_log import log_audit_event

def get_connection():
    config = configparser.ConfigParser()
    if not os.path.exists("config.ini"):
        raise FileNotFoundError("Missing config.ini")
    config.read("config.ini")

    server = config["database"]["server"]
    database = config["database"]["database"]
    uid = config["database"]["uid"]
    pwd = config["database"]["pwd"]


    try:
        local_ips = socket.gethostbyname_ex(socket.gethostname())[2]
        if server.split(",")[0] in local_ips:
            server = "127.0.0.1,1433"
    except Exception:
        pass  
    
    conn_str = (
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={server};DATABASE={database};UID={uid};PWD={pwd};"
        #f"SERVER={server};DATABASE={database};Trusted_Connection=yes;"
        # "Network=DBMSSOCN;"
        # "Encrypt=no;"
        # "TrustServerCertificate=yes;"
        "Connection Timeout=3;"
    )

    return pyodbc.connect(conn_str)



# def get_connection():
#     config = configparser.ConfigParser()

#     if not os.path.exists("config.ini"):
#         raise FileNotFoundError("Missing config.ini")

#     config.read("config.ini")

#     server = config["database"]["server"]
#     database = config["database"]["database"]

#     conn_str = (
#         "DRIVER={ODBC Driver 17 for SQL Server};"
#         f"SERVER={server};"
#         f"DATABASE={database};"
#         "Trusted_Connection=yes;"
#         "TrustServerCertificate=yes;"
#         "Encrypt=no;"
#         "Connection Timeout=5;"
#     )

#     return pyodbc.connect(conn_str)

class VideoFrame(tk.Frame):
    def __init__(self, master, user_role="None", bg_color="#f0f0f0", fg_color="#2c3e50"):
        super().__init__(master, bg=bg_color)
        self.user_role = user_role
        self.bg_color = bg_color
        self.fg_color = fg_color
        self.conn = get_connection()
        self._build_ui()

    def _build_ui(self):
        # Scrollable container
        self.canvas = tk.Canvas(self, bg=self.bg_color, highlightthickness=0)
        self.scrollbar = tk.Scrollbar(self, orient="vertical", command=self.canvas.yview)

        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        self.scroll_frame = tk.Frame(self.canvas, bg=self.bg_color)

        # Add scroll frame into canvas
        self.scroll_window = self.canvas.create_window((0, 0), window=self.scroll_frame, anchor="nw")

        # Bind canvas resize to match scroll_frame width
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(self.scroll_window, width=e.width))

        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)  # For Windows

        # Configure scroll region and width tracking
        def on_configure(event):
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))
            self.canvas.itemconfig(self.scroll_window, width=event.width)

        self.scroll_frame.bind("<Configure>", on_configure)

        if self.user_role in ["Administrator", "Moderator", "None"]:
            tk.Button(self.scroll_frame, text="➕ Add Video", command=self._open_add_video_popup).pack(pady=5, padx=10, anchor="w")

        self.video_container = tk.Frame(self.scroll_frame, bg=self.bg_color)
        self.video_container.pack(fill="both", expand=True)
        self._load_videos()

    def _on_mousewheel(self, event):
        # Windows scroll (delta is multiple of 120)
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _load_videos(self):
        for widget in self.video_container.winfo_children():
            widget.destroy()

        cursor = self.conn.cursor()
        cursor.execute("SELECT VideoID, Title, Description, VideoLink FROM Videos ORDER BY CreatedAt DESC")
        for vid in cursor.fetchall():
            self._create_video_card(*vid)

    def _create_video_card(self, vid, title, desc, link):
        card = tk.Frame(self.video_container, bg=self.bg_color, bd=1, relief="groove", padx=10, pady=10)
        card.pack(fill="both", expand=True, pady=5)

        card.columnconfigure(0, weight=0)  # image
        card.columnconfigure(1, weight=1)  # text

        # Convert link and get thumbnail
        link = self._convert_drive_link(link)
        thumb_img = self._get_thumbnail_image(link)
        img_width = 0

        if thumb_img:
            img_label = tk.Label(card, image=thumb_img, cursor="hand2", bg=self.bg_color)
            img_label.image = thumb_img
            img_label.grid(row=0, column=0, rowspan=3, sticky="n", padx=(0, 15))
            img_label.bind("<Button-1>", lambda e: webbrowser.open(link))
            img_width = thumb_img.width() + 15  # include padx
        else:
            btn = tk.Button(card, text="▶ Play Video", command=lambda: webbrowser.open(link))
            btn.grid(row=0, column=0, rowspan=3, sticky="n", padx=(0, 15))
            img_width = 100 + 15  # estimate button width + padx

        title_label = tk.Label(card, text=title, font=("Segoe UI", 15, "bold"), bg=self.bg_color, fg=self.fg_color, justify="left", anchor="w")
        title_label.grid(row=0, column=1, sticky="w")

        desc_label = tk.Label(card, text=desc, font=("Calibri", 12), bg=self.bg_color, fg=self.fg_color, justify="left", anchor="w")
        desc_label.grid(row=1, column=1, sticky="w", pady=(5, 0))

        if self.user_role in ["Administrator", "Moderator", "None"]:
            action_frame = tk.Frame(card, bg=self.bg_color)
            action_frame.grid(row=2, column=1, sticky="w", pady=5)
            tk.Button(action_frame, text="✏ Edit", command=lambda: self._edit_video(vid, title, desc, link)).pack(side="left", padx=5)
            tk.Button(action_frame, text="🗑 Delete", command=lambda: self._delete_video(vid)).pack(side="left")

        # Accurate wraplength calculation
        def adjust_wrap(event, title_lbl=title_label, desc_lbl=desc_label, img_w=img_width, pad=20):
            available_width = max(50, event.width - img_w - pad)  # prevent wraplength < 50
            title_lbl.config(wraplength=available_width)
            desc_lbl.config(wraplength=available_width)

        card.bind("<Configure>", adjust_wrap)

    def _convert_drive_link(self, url):
        match = re.search(r"drive\.google\.com/file/d/([^/]+)/", url)
        if match:
            file_id = match.group(1)
            return f"https://drive.google.com/file/d/{file_id}/preview"
        yt_match = re.search(r"(?:youtu\.be/|youtube\.com/watch\?v=)([\w-]+)", url)
        if yt_match:
            video_id = yt_match.group(1)
            return f"https://www.youtube.com/watch?v={video_id}"
        return url

    def _get_thumbnail_image(self, link):
        try:
            if not self._internet_available():
                return None
            drive_match = re.search(r"drive\.google\.com/file/d/([^/]+)/", link)
            yt_match = re.search(r"(?:youtu\.be/|youtube\.com/watch\?v=)([\w-]+)", link)
            thumb_url = ""
            if drive_match:
                file_id = drive_match.group(1)
                thumb_url = f"https://drive.google.com/thumbnail?id={file_id}"
            elif yt_match:
                video_id = yt_match.group(1)
                thumb_url = f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg"
            if thumb_url:
                with urllib.request.urlopen(thumb_url) as u:
                    raw_data = u.read()
                im = Image.open(io.BytesIO(raw_data))
                im.thumbnail((480, 270))
                return ImageTk.PhotoImage(im)
        except:
            return None

    def _internet_available(self):
        try:
            socket.create_connection(("8.8.8.8", 53), timeout=2)
            return True
        except:
            return False

    def _open_add_video_popup(self):
        self._open_video_popup("Add Video", self._save_new_video)

    def _save_new_video(self, popup, title, desc, link):
        link = self._convert_drive_link(link)
        cursor = self.conn.cursor()
        
        
        #original code
        # cursor.execute("INSERT INTO Videos (Title, Description, VideoLink) VALUES (?, ?, ?)", (title, desc, link))
        # self.conn.commit()
        # popup.destroy()
        # self._load_videos()
        #original code end
        
        cursor.execute("INSERT INTO Videos (Title, Description, VideoLink) OUTPUT INSERTED.VideoID VALUES (?, ?, ?)", (title, desc, link))
        new_video_id = cursor.fetchone()[0]
        self.conn.commit()

        #audit trail
        try:
            log_audit_event(
                self.conn,
                session.user_data["id"],
                session.user_data["name"],
                "CREATE",
                "Dashboard Newsfeed - Videos Table",
                record_id=str(new_video_id),
                details=f"Title: '{title}'; Description: '{desc}'; Video Link: '{link}'"
            )
        except Exception as audit_error:
            print("AUDIT LOG ERROR:", audit_error)
        #audit trail end

        popup.destroy()
        self._load_videos()
        messagebox.showinfo("Success", "✅ Video added successfully!")

    def _edit_video(self, video_id, old_title, old_desc, old_link):
        self._open_video_popup("Edit Video", lambda popup, t, d, l: self._save_edited_video(video_id, popup, t, d, l),
                               title_value=old_title, desc_value=old_desc, link_value=old_link)

    def _save_edited_video(self, video_id, popup, title, desc, link):
        link = self._convert_drive_link(link)
        cursor = self.conn.cursor()
        
        #original code
        # cursor.execute("UPDATE Videos SET Title=?, Description=?, VideoLink=? WHERE VideoID=?",
        #                (title, desc, link, video_id))
        # self.conn.commit()
        # popup.destroy()
        # self._load_videos()
        #original code end
        
        #audit trail
        old_video_values = {}
        try:
            cursor.execute("SELECT Title, Description, VideoLink FROM Videos WHERE VideoID=?", (video_id,))
            old_video_row = cursor.fetchone()
            if old_video_row is not None:
                old_video_values["Title"] = str(old_video_row[0] or "").strip()
                old_video_values["Description"] = str(old_video_row[1] or "").strip()
                old_video_values["Video Link"] = str(old_video_row[2] or "").strip()
        except Exception as old_values_error:
            print("AUDIT OLD VALUES ERROR:", old_values_error)

        cursor.execute("UPDATE Videos SET Title=?, Description=?, VideoLink=? WHERE VideoID=?",
                       (title, desc, link, video_id))
        self.conn.commit()
        
        new_video_values = {
            "Title": str(title).strip(),
            "Description": str(desc).strip(),
            "Video Link": str(link).strip(),
        }
        audit_detail_lines = []
        for field_name, new_text in new_video_values.items():
            old_text = old_video_values.get(field_name, "")
            if old_text != new_text:
                audit_detail_lines.append(f"{field_name}: '{old_text}' -> '{new_text}'")
        if len(audit_detail_lines) == 0:
            video_audit_details = "No field changes"
        else:
            video_audit_details = "; ".join(audit_detail_lines)
        video_audit_details = f"Video: '{title}'; " + video_audit_details
        try:
            log_audit_event(
                self.conn,
                session.user_data["id"],
                session.user_data["name"],
                "UPDATE",
                "Dashboard Newsfeed - Videos Table",
                record_id=str(video_id),
                details=video_audit_details
            )
        except Exception as audit_error:
            print("AUDIT LOG ERROR:", audit_error)

        popup.destroy()
        self._load_videos()
        if len(audit_detail_lines) == 0:
            messagebox.showinfo("No Changes", "No changes were made to this video.")
        else:
            messagebox.showinfo("Success", "✅ Video updated successfully!")
                #audit trail end
        
        

    def _open_video_popup(self, title, save_callback, title_value="", desc_value="", link_value=""):
        popup = tk.Toplevel(self)
        popup.title(title)
        popup.configure(bg=self.bg_color)
        popup.grab_set()
        popup.geometry("600x300")

        form = tk.Frame(popup, bg=self.bg_color)
        form.pack(padx=20, pady=20, fill="both", expand=True)

        tk.Label(form, text="Title:", bg=self.bg_color).grid(row=0, column=0, sticky="w")
        title_entry = tk.Entry(form, width=60)
        title_entry.insert(0, title_value)
        title_entry.grid(row=0, column=1, pady=5)

        tk.Label(form, text="Description:", bg=self.bg_color).grid(row=1, column=0, sticky="nw")
        desc_entry = tk.Text(form, height=5, width=45)
        desc_entry.insert("1.0", desc_value)
        desc_entry.grid(row=1, column=1, pady=5)

        tk.Label(form, text="Video Link:", bg=self.bg_color).grid(row=2, column=0, sticky="w")
        link_entry = tk.Entry(form, width=60)
        link_entry.insert(0, link_value)
        link_entry.grid(row=2, column=1, pady=5)

        def on_save():
            title = title_entry.get().strip()
            desc = desc_entry.get("1.0", "end").strip()
            link = link_entry.get().strip()
            if not title or not link:
                messagebox.showwarning("Missing Info", "Title and Video Link are required.")
                return
            save_callback(popup, title, desc, link)

        button_frame = tk.Frame(form, bg=self.bg_color)
        button_frame.grid(row=3, column=1, sticky="e", pady=(10, 0))
        tk.Button(button_frame, text="Save", command=on_save).pack(side="right", padx=5)
        tk.Button(button_frame, text="Cancel", command=popup.destroy).pack(side="right", padx=5)

    def _delete_video(self, video_id):
        if messagebox.askyesno("Confirm", "Are you sure you want to delete this video?"):
            
            #original code
            # cursor = self.conn.cursor()
            # cursor.execute("DELETE FROM Videos WHERE VideoID = ?", (video_id,))
            # self.conn.commit()
            # self._load_videos()
            #original code end
            
            
            
            #audit trail
            cursor = self.conn.cursor()
            deleted_video_details = ""
            try:
                cursor.execute("SELECT Title, Description, VideoLink FROM Videos WHERE VideoID = ?", (video_id,))
                snapshot_row = cursor.fetchone()
                if snapshot_row is not None:
                    deleted_video_details = (
                        f"Title: '{snapshot_row[0] or ''}'; "
                        f"Description: '{snapshot_row[1] or ''}'; "
                        f"Video Link: '{snapshot_row[2] or ''}'"
                    )
            except Exception as snapshot_error:
                print("AUDIT SNAPSHOT ERROR:", snapshot_error)
            cursor.execute("DELETE FROM Videos WHERE VideoID = ?", (video_id,))
            self.conn.commit()
            try:
                log_audit_event(
                    self.conn,
                    session.user_data["id"],
                    session.user_data["name"],
                    "DELETE",
                    "Dashboard Newsfeed - Videos Table",
                    record_id=str(video_id),
                    details=deleted_video_details
                )
            except Exception as audit_error:
                print("AUDIT LOG ERROR:", audit_error)
            self._load_videos()
            messagebox.showinfo("Success", "🗑️ Video deleted successfully!")
                   #audit trail end




#for testing purpose
if __name__ == "__main__":
    root = tk.Tk()
    root.title("📹 Video Viewer (Test Mode)")
    root.geometry("800x600")

    frame = VideoFrame(
        root,
        user_role="Administrator",
        bg_color="#2c3e50",
        fg_color="#ecf0f1"
    )
    frame.pack(fill="both", expand=True)

    root.mainloop()
