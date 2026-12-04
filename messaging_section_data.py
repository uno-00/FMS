import customtkinter as ctk
from messaging_app import find_one2one_chat, create_chat, send_message, get_user_id_by_username, get_chat_messages, mark_messages_read
from tkinter import messagebox
import session
from datetime import datetime



SECTION_USER_TYPES = {
    "Budget Section": "Budget Staff",
    "Accounting Section": "Disbursement Staff",
}

SECTION_COLORS = {
    "Budget Section": {"accent": "#1D9E75", "tint": "#E1F5EE", "dark": "#085041"},
    "Accounting Section": {"accent": "#378ADD", "tint": "#E6F1FB", "dark": "#0C447C"},
    "Others": {"accent": "#7F77DD", "tint": "#EEEDFE", "dark": "#3C3489"},
}

SECTION_STAFF_QUERY = """
    SELECT id, name, user_id, user_type
    FROM dbo.users
    WHERE user_type = ?
    ORDER BY name
"""

OTHER_STAFF_QUERY = """
    SELECT id, name, user_id, user_type
    FROM dbo.users
    WHERE id <> ?
    AND (user_type IS NULL OR user_type NOT IN (?, ?))
    AND id IN (
        SELECT m.sender_id
        FROM dbo.AppMessages m
        JOIN dbo.AppChatMembers cm ON cm.chat_id = m.chat_id AND cm.user_id = ?
        WHERE m.sender_id <> ?
    )
    ORDER BY name
"""


def get_other_staff(app):
    current_user_id = get_current_user_numeric_id(app)
    if current_user_id is None:
        return []

    database_cursor = app.db_connection.cursor()
    try:
        database_cursor.execute(OTHER_STAFF_QUERY, (current_user_id, SECTION_USER_TYPES["Budget Section"], SECTION_USER_TYPES["Accounting Section"], current_user_id, current_user_id))
        staff_rows = database_cursor.fetchall()
        return staff_rows
    except Exception as error:
        print("other staff error", error)
        return []
    finally:
        database_cursor.close()


def get_user_type_for_section(section_name):
    if section_name not in SECTION_USER_TYPES:
        return None
    return SECTION_USER_TYPES[section_name]


def get_section_staff(app, section_name):
    if section_name == "Others":
        return get_other_staff(app)
    section_user_type = get_user_type_for_section(section_name)
    if section_user_type is None:
        print("section staff error", f"Unknown section: {section_name}")
        return []

    database_cursor = app.db_connection.cursor()
    try:
        database_cursor.execute(SECTION_STAFF_QUERY, (section_user_type,))
        staff_rows = database_cursor.fetchall()
        return staff_rows
    except Exception as error:
        print("section staff error", error)
        return []
    finally:
        database_cursor.close()
        
        
def get_current_user_numeric_id(app):
    session_user_data = getattr(session, "user_data", None) or {}
    session_user = getattr(session, "current_user", None) or {}

    if session_user_data.get("id"):
        return int(session_user_data.get("id"))

    login_name = session_user_data.get("user_id") or session_user.get("user_id")
    if login_name:
        return get_user_id_by_username(app.db_connection, login_name)

    return None


def send_direct_message_to_staff(app, recipient_user_id, message_text):
    current_user_id = get_current_user_numeric_id(app)
    if current_user_id is None:
        return False, "Cannot identify the current user."

    if current_user_id == recipient_user_id:
        return False, "You cannot message yourself."

    try:
        chat_id = find_one2one_chat(app.db_connection, current_user_id, recipient_user_id)
        if chat_id is None:
            chat_id = create_chat(app.db_connection, current_user_id, [current_user_id, recipient_user_id], chat_name=None, is_group=False)

        if chat_id is None:
            return False, "Failed to create the chat."

        send_message(app.db_connection, chat_id, current_user_id, message_text)
        return True, ""
    except Exception as error:
        return False, str(error)
    
def get_conversation_with_staff(app, staff_row):
    current_user_id = get_current_user_numeric_id(app)
    if current_user_id is None:
        return []

    try:
        chat_id = find_one2one_chat(app.db_connection, current_user_id, staff_row.id)
        if chat_id is None:
            return []
        
        message_rows = get_chat_messages(app.db_connection, chat_id)
        mark_messages_read(app.db_connection, chat_id, current_user_id)
        conversation_items = []
        for message_row in message_rows:
            if message_row.sender_id == current_user_id:
                sender_label = "You"
            else:
                sender_label = str(staff_row.name)
            conversation_items.append((sender_label, str(message_row.created_at), message_row.message_text))
        return conversation_items
    except Exception as error:
        print("conversation error", error)
        return []

NOTIFICATION_QUERY = """
    SELECT TOP 50 m.sender_id, u.name AS sender_name, m.message_text, m.created_at, m.status
    FROM dbo.AppMessages m
    JOIN dbo.AppChatMembers cm ON cm.chat_id = m.chat_id AND cm.user_id = ?
    JOIN dbo.users u ON u.id = m.sender_id
    WHERE m.sender_id <> ? AND m.status <> 'read'
    ORDER BY m.created_at DESC
"""
MARK_MESSAGES_READ_QUERY = """
    UPDATE m
    SET m.status = 'read'
    FROM dbo.AppMessages m
    JOIN dbo.AppChatMembers cm ON cm.chat_id = m.chat_id AND cm.user_id = ?
    WHERE m.sender_id <> ? AND m.status <> 'read'
"""

messaging_navigation = {"open_user_chat": None, "pending_user_id": None}


def open_pending_conversation():
    open_user_chat = messaging_navigation["open_user_chat"]
    pending_user_id = messaging_navigation["pending_user_id"]
    if open_user_chat is None or pending_user_id is None:
        return
    messaging_navigation["pending_user_id"] = None
    try:
        open_user_chat(pending_user_id)
    except Exception as error:
        print("open conversation error", error)


def get_user_row_by_id(app, user_id):
    database_cursor = app.db_connection.cursor()
    try:
        database_cursor.execute("SELECT id, name, user_id, user_type FROM dbo.users WHERE id = ?", (user_id,))
        return database_cursor.fetchone()
    except Exception as error:
        print("user row error", error)
        return None
    finally:
        database_cursor.close()


def format_notification_time(created_at):
    if created_at.date() == datetime.now().date():
        return created_at.strftime("%I:%M %p")
    return created_at.strftime("%b %d")


def get_message_notifications(app):
    current_user_id = get_current_user_numeric_id(app)
    if current_user_id is None:
        return []

    database_cursor = app.db_connection.cursor()
    try:
        database_cursor.execute(NOTIFICATION_QUERY, (current_user_id, current_user_id))
        notification_rows = database_cursor.fetchall()
        notification_by_sender = {}
        for notification_row in notification_rows:
            sender_id = notification_row.sender_id
            if sender_id not in notification_by_sender:
                message_preview = str(notification_row.message_text)
                if len(message_preview) > 60:
                    message_preview = message_preview[:60] + "..."
                notification_by_sender[sender_id] = {
                    "sender_name": str(notification_row.sender_name),
                    "message_preview": message_preview,
                    "time_text": format_notification_time(notification_row.created_at),
                    "unread_count": 0,
                }
            if notification_row.status != "read":
                notification_by_sender[sender_id]["unread_count"] += 1

        notification_items = []
        for sender_id, sender_data in notification_by_sender.items():
            notification_items.append((sender_id, sender_data["sender_name"], sender_data["message_preview"], sender_data["time_text"], sender_data["unread_count"]))
        return notification_items
    except Exception as error:
        import traceback
        traceback.print_exc()
        print("notification error", error)
        return []
    finally:
        database_cursor.close()


def mark_messages_as_read(app):
    current_user_id = get_current_user_numeric_id(app)
    if current_user_id is None:
        return

    database_cursor = app.db_connection.cursor()
    try:
        database_cursor.execute(MARK_MESSAGES_READ_QUERY, (current_user_id, current_user_id))
        app.db_connection.commit()
    except Exception as error:
        print("mark read error", error)
    finally:
        database_cursor.close()


def open_message_dialog(app, parent_widget, staff_row):
    dialog_window = ctk.CTkToplevel(parent_widget)
    dialog_window.title("New Message")
    dialog_window.geometry("420x300")
    dialog_window.transient(parent_widget.winfo_toplevel())
    dialog_window.after(100, dialog_window.grab_set)

    ctk.CTkLabel(dialog_window, text="To: " + str(staff_row.name), font=("Calibri", 15, "bold"), text_color="#111827", anchor="w").pack(fill="x", padx=16, pady=(16, 2))
    ctk.CTkLabel(dialog_window, text=str(staff_row.user_type), font=("Calibri", 12), text_color="#6B7280", anchor="w").pack(fill="x", padx=16, pady=(0, 8))

    message_textbox = ctk.CTkTextbox(dialog_window, height=140, fg_color="white", border_width=1, border_color="#D1D5DB", corner_radius=8, font=("Calibri", 13), text_color="#111827", wrap="word")
    message_textbox.pack(fill="both", expand=True, padx=16, pady=(0, 8))

    def on_send_clicked():
        message_text = message_textbox.get("1.0", "end").strip()
        if not message_text:
            messagebox.showwarning("Empty message", "Please type a message first.", parent=dialog_window)
            return

        is_sent, error_message = send_direct_message_to_staff(app, staff_row.id, message_text)
        if is_sent:
            messagebox.showinfo("Sent", "Message sent to " + str(staff_row.name) + ".", parent=dialog_window)
            dialog_window.destroy()
        else:
            messagebox.showerror("Error", error_message, parent=dialog_window)

    ctk.CTkButton(dialog_window, text="Send  ▶", fg_color="#1D9E75", hover_color="#17805e", text_color="white", font=("Calibri", 13, "bold"), corner_radius=8, width=110, height=32, command=on_send_clicked).pack(side="right", padx=16, pady=(0, 16))

def build_notification_bell(app, top_bar, show_messages_page=None):
    notification_state = {"is_open": False}
    notification_cache = {"items": None}
    unread_item_widgets = []

    notification_panel = ctk.CTkFrame(app, fg_color="white", border_width=1, border_color="#dfe6e9", corner_radius=12, width=360, height=420)
    notification_panel.pack_propagate(False)

    panel_header = ctk.CTkFrame(notification_panel, fg_color="transparent")
    panel_header.pack(fill="x", padx=14, pady=(12, 6))
    ctk.CTkLabel(panel_header, text="Notifications", font=("Calibri", 16, "bold"), text_color="#2c3e50", anchor="w").pack(side="left")
    mark_all_read_button = ctk.CTkButton(panel_header, text="Mark all as read", width=110, height=24, fg_color="transparent", hover_color="#ecf0f1", text_color="#27ae60", font=("Calibri", 12, "bold"), corner_radius=6)
    mark_all_read_button.pack(side="right")

    ctk.CTkFrame(notification_panel, fg_color="#dfe6e9", height=1).pack(fill="x", padx=12)

    notification_scroll_area = ctk.CTkScrollableFrame(notification_panel, fg_color="transparent")
    notification_scroll_area.pack(fill="both", expand=True, padx=4, pady=(6, 4))

    def render_notification_items(notification_items):
        for old_widget in notification_scroll_area.winfo_children():
            old_widget.destroy()
        unread_item_widgets.clear()

        if len(notification_items) == 0:
            ctk.CTkLabel(notification_scroll_area, text="No notifications yet", font=("Calibri", 12), text_color="#95a5a6").pack(pady=30)
            return

        for sender_id, sender_name, title_text, time_text, unread_message_count in notification_items:
            is_unread = unread_message_count > 0
            if unread_message_count > 1:
                action_text = "sent you " + str(unread_message_count) + " new messages"
            elif unread_message_count == 1:
                action_text = "sent you a message"
            else:
                action_text = "last message"

            item_background_color = "white"
            if is_unread:
                item_background_color = "#e8f8f0"

            notification_item = ctk.CTkFrame(notification_scroll_area, fg_color=item_background_color, corner_radius=8, cursor="hand2")
            notification_item.pack(fill="x", padx=4, pady=2)

            unread_dot_label = ctk.CTkLabel(notification_item, text="●", font=("Calibri", 10), text_color="#27ae60", width=14)
            if is_unread:
                unread_dot_label.pack(side="left", padx=(8, 0), anchor="n", pady=(10, 0))
                unread_item_widgets.append((unread_dot_label, notification_item))

            notification_text_area = ctk.CTkFrame(notification_item, fg_color="transparent")
            notification_text_area.pack(side="left", fill="x", expand=True, padx=(6, 10), pady=6)
            ctk.CTkLabel(notification_text_area, text=sender_name + " " + action_text, font=("Calibri", 12), text_color="#7f8c8d", anchor="w", justify="left", wraplength=270).pack(fill="x")
            ctk.CTkLabel(notification_text_area, text=title_text, font=("Calibri", 13, "bold"), text_color="#2c3e50", anchor="w", justify="left", wraplength=270).pack(fill="x")
            ctk.CTkLabel(notification_text_area, text=time_text, font=("Calibri", 11), text_color="#95a5a6", anchor="w").pack(fill="x")

            clickable_notification_widgets = [notification_item, notification_text_area] + notification_item.winfo_children() + notification_text_area.winfo_children()
            for clickable_notification_widget in clickable_notification_widgets:
                clickable_notification_widget.bind("<Button-1>", lambda click_event, clicked_sender_id=sender_id: open_notification_chat(clicked_sender_id))

    ctk.CTkFrame(notification_panel, fg_color="#dfe6e9", height=1).pack(fill="x", padx=12)
    ctk.CTkButton(notification_panel, text="View all notifications", height=30, fg_color="transparent", hover_color="#ecf0f1", text_color="#27ae60", font=("Calibri", 12, "bold"), corner_radius=6).pack(fill="x", padx=12, pady=8)

    def toggle_notification_panel():
        if notification_state["is_open"]:
            notification_panel.place_forget()
            notification_state["is_open"] = False
        else:
            refresh_notifications()
            notification_panel.place(relx=1.0, x=-20, y=64, anchor="ne")
            notification_panel.lift()
            notification_state["is_open"] = True

    def open_notification_chat(sender_id):
        notification_panel.place_forget()
        notification_state["is_open"] = False
        messaging_navigation["pending_user_id"] = sender_id
        if show_messages_page is not None:
            show_messages_page()
        open_pending_conversation()
        refresh_notifications()

    def mark_all_notifications_read():
        mark_messages_as_read(app)
        refresh_notifications()

    mark_all_read_button.configure(command=mark_all_notifications_read)

    bell_wrapper = ctk.CTkFrame(top_bar, fg_color="transparent", width=46, height=40)
    bell_wrapper.pack(side="right", padx=(0, 4), pady=10)
    bell_wrapper.pack_propagate(False)

    ctk.CTkButton(bell_wrapper, text="🔔", width=38, height=34, fg_color="transparent", hover_color="#3d566e", text_color="white", font=("Segoe UI Emoji", 16), corner_radius=8, command=toggle_notification_panel).place(x=0, y=4)

    notification_badge_label = ctk.CTkLabel(bell_wrapper, text="0", width=18, height=18, corner_radius=9, fg_color="#e74c3c", text_color="white", font=("Calibri", 10, "bold"))
    notification_badge_label.bind("<Button-1>", lambda click_event: toggle_notification_panel())

    def close_panel_on_outside_click(click_event):
        if not notification_state["is_open"]:
            return
        clicked_widget = click_event.widget
        while clicked_widget is not None:
            if clicked_widget == notification_panel or clicked_widget == bell_wrapper:
                return
            clicked_widget = getattr(clicked_widget, "master", None)
        notification_panel.place_forget()
        notification_state["is_open"] = False

    app.bind("<Button-1>", close_panel_on_outside_click, add="+")

    def update_notification_badge():
        unread_notification_count = len(unread_item_widgets)
        if unread_notification_count > 0:
            notification_badge_label.configure(text=str(unread_notification_count))
            notification_badge_label.place(x=26, y=0)
        else:
            notification_badge_label.place_forget()

    def refresh_notifications():
        latest_notification_items = get_message_notifications(app)
        if latest_notification_items != notification_cache["items"]:
            notification_cache["items"] = latest_notification_items
            render_notification_items(latest_notification_items)
        update_notification_badge()

    def poll_notifications():
        try:
            refresh_notifications()
            bell_wrapper.after(5000, poll_notifications)
        except Exception as error:
            print("notification poll stopped", error)

    poll_notifications()

def build_messaging_section(app, parent):
    root_frame = ctk.CTkFrame(parent, fg_color="#F3F4F6")
    root_frame.pack(fill="both", expand=True)
    budget_staff_rows = get_section_staff(app, "Budget Section")
    for staff_row in budget_staff_rows:
        print("budget staff:", staff_row.name, "-", staff_row.user_type)

    accounting_staff_rows = get_section_staff(app, "Accounting Section")
    for staff_row in accounting_staff_rows:
        print("accounting staff:", staff_row.name, "-", staff_row.user_type)

    # 
    header_area = ctk.CTkFrame(root_frame, fg_color="transparent")
    header_area.pack(fill="x", padx=16, pady=(14, 8))


    header_text_area = ctk.CTkFrame(header_area, fg_color="transparent")
    header_text_area.pack(side="left", fill="x", expand=True)
    ctk.CTkLabel(header_text_area, text="Messages", font=("Calibri", 22, "bold"), text_color="#111827", anchor="w", height=28).pack(fill="x")
    ctk.CTkLabel(header_text_area, text="Messages sent to your section", font=("Calibri", 12), text_color="#6B7280", anchor="w", height=18).pack(fill="x")

    body_area = ctk.CTkFrame(root_frame, fg_color="transparent")
    body_area.pack(fill="both", expand=True, padx=12, pady=(0, 12))

    sections_card = ctk.CTkFrame(body_area, fg_color="white", border_width=1, border_color="#E5E7EB", corner_radius=12, width=270)
    sections_card.pack(side="left", fill="y", padx=(4, 6))
    sections_card.pack_propagate(False)

    ctk.CTkLabel(sections_card, text="FSD Sections", font=("Calibri", 17, "bold"), text_color="#111827", anchor="w").pack(fill="x", padx=16, pady=(14, 2))
    ctk.CTkLabel(sections_card, text="Tap a section to see its staff", font=("Calibri", 12), text_color="#6B7280", anchor="w").pack(fill="x", padx=16, pady=(0, 8))

    sections_scroll_area = ctk.CTkScrollableFrame(sections_card, fg_color="transparent")
    sections_scroll_area.pack(fill="both", expand=True, padx=4, pady=(0, 8))

    def build_section_card(section_name):
        staff_rows = get_section_staff(app, section_name)
        section_colors = SECTION_COLORS[section_name]
        accent_color = section_colors["accent"]
        tint_color = section_colors["tint"]
        dark_color = section_colors["dark"]
        card_state = {"is_open": False}

        section_card = ctk.CTkFrame(sections_scroll_area, fg_color="white", border_width=1, border_color=accent_color, corner_radius=12)
        section_card.pack(fill="x", padx=6, pady=5)

        header_row = ctk.CTkFrame(section_card, fg_color="transparent", height=52)
        header_row.pack(fill="x", padx=2)
        header_row.pack_propagate(False)

        accent_dot = ctk.CTkFrame(header_row, fg_color=accent_color, width=10, height=10, corner_radius=5)
        accent_dot.pack(side="left", padx=(14, 10))

        name_label = ctk.CTkLabel(header_row, text=section_name, font=("Calibri", 15, "bold"), text_color="#111827", anchor="w")
        name_label.pack(side="left")

        arrow_label = ctk.CTkLabel(header_row, text="▾", font=("Calibri", 14, "bold"), text_color="#6B7280", width=24)
        arrow_label.pack(side="right", padx=(0, 12))

        staff_count_label = ctk.CTkLabel(header_row, text=str(len(staff_rows)), font=("Calibri", 12, "bold"), text_color=dark_color, fg_color=tint_color, corner_radius=10, width=28, height=22)
        staff_count_label.pack(side="right", padx=(0, 6))

        staff_list_frame = ctk.CTkFrame(section_card, fg_color="transparent")

        ctk.CTkFrame(staff_list_frame, fg_color="#E5E7EB", height=1).pack(fill="x", padx=12, pady=(0, 6))

        if len(staff_rows) == 0:
            ctk.CTkLabel(staff_list_frame, text="No staff found", font=("Calibri", 12), text_color="#6B7280", anchor="w", height=30).pack(fill="x", padx=16)

        for staff_row in staff_rows:
            initial_letter = "?"
            if staff_row.name:
                initial_letter = staff_row.name[0].upper()

            staff_item = ctk.CTkFrame(staff_list_frame, fg_color="transparent")
            staff_item.pack(fill="x", padx=12, pady=3)

            ctk.CTkLabel(staff_item, text=initial_letter, font=("Calibri", 13, "bold"), text_color=dark_color, fg_color=tint_color, corner_radius=16, width=32, height=32).pack(side="left")

            staff_text_area = ctk.CTkFrame(staff_item, fg_color="transparent")
            staff_text_area.pack(side="left", fill="x", expand=True, padx=(10, 0))
            staff_name_label = ctk.CTkLabel(staff_text_area, text=staff_row.name, font=("Calibri", 13, "bold"), text_color="#111827", anchor="w", height=18)
            staff_name_label.pack(fill="x")
            staff_type_label = ctk.CTkLabel(staff_text_area, text=staff_row.user_type, font=("Calibri", 11), text_color="#6B7280", anchor="w", height=14)
            staff_type_label.pack(fill="x")

            for staff_click_widget in [staff_item, staff_text_area, staff_name_label, staff_type_label]:
                staff_click_widget.bind("<Button-1>", lambda event, selected_staff_row=staff_row: show_staff_messages(selected_staff_row))

        ctk.CTkFrame(staff_list_frame, fg_color="transparent", height=6).pack(fill="x")

        def toggle_section_card():
            if card_state["is_open"]:
                staff_list_frame.pack_forget()
                arrow_label.configure(text="▾")
                section_card.configure(border_color="#E5E7EB")
                card_state["is_open"] = False
            else:
                staff_list_frame.pack(fill="x", padx=2, pady=(0, 4))
                arrow_label.configure(text="▴")
                section_card.configure(border_color=accent_color)
                card_state["is_open"] = True

        clickable_widgets = [header_row, accent_dot, name_label, arrow_label, staff_count_label]
        for clickable_widget in clickable_widgets:
            clickable_widget.bind("<Button-1>", lambda event: toggle_section_card())

    section_names = ["Budget Section", "Accounting Section", "Others"]
    for section_name in section_names:
        build_section_card(section_name)


    selected_staff_state = {"staff_row": None}

    def show_staff_messages(selected_staff_row):
        selected_staff_state["staff_row"] = selected_staff_row
        conversation_items = get_conversation_with_staff(app, selected_staff_row)

        detail_to_label.configure(text="  To: " + str(selected_staff_row.name) + "  ")
        detail_title_label.configure(text=str(selected_staff_row.name))

        for old_widget in chat_scroll_area.winfo_children():
            old_widget.destroy()

        if len(conversation_items) == 0:
            ctk.CTkLabel(chat_scroll_area, text="No messages yet. Type below and press Send Reply.", font=("Calibri", 13), text_color="#6B7280").pack(pady=40)
            return

        for sender_name, sent_time_text, message_body_text in conversation_items:
            is_my_message = (sender_name == "You")

            if is_my_message:
                bubble_color = "#1D9E75"
                bubble_border_color = "#1D9E75"
                message_text_color = "white"
                time_text_color = "#D1FAE5"
                bubble_anchor = "e"
            else:
                bubble_color = "white"
                bubble_border_color = "#E5E7EB"
                message_text_color = "#111827"
                time_text_color = "#6B7280"
                bubble_anchor = "w"

            message_row = ctk.CTkFrame(chat_scroll_area, fg_color="transparent")
            message_row.pack(fill="x", padx=2, pady=1)

            message_bubble = ctk.CTkFrame(message_row, fg_color=bubble_color, border_width=1, border_color=bubble_border_color, corner_radius=12)
            message_bubble.pack(anchor=bubble_anchor, padx=2)

            if not is_my_message:
                ctk.CTkLabel(message_bubble, text=str(sender_name), font=("Calibri", 10, "bold"), text_color="#1D9E75", anchor="w", height=14).pack(fill="x", padx=10, pady=(4, 0))

            ctk.CTkLabel(message_bubble, text=message_body_text, font=("Calibri", 13), text_color=message_text_color, anchor="w", justify="left", wraplength=360, height=18).pack(fill="x", padx=10, pady=(3, 0))
            ctk.CTkLabel(message_bubble, text=sent_time_text[:16], font=("Calibri", 9), text_color=time_text_color, anchor="e", height=12).pack(fill="x", padx=10, pady=(0, 4))
        
        chat_scroll_area.update_idletasks()
        chat_scroll_area.after(50, lambda: chat_scroll_area._parent_canvas.yview_moveto(1.0))

    detail_card = ctk.CTkFrame(body_area, fg_color="white", border_width=1, border_color="#E5E7EB", corner_radius=12)
    detail_card.pack(side="left", fill="both", expand=True, padx=(6, 4))

    detail_title_label = ctk.CTkLabel(detail_card, text="Select a staff", font=("Calibri", 20, "bold"), text_color="#111827", anchor="w", justify="left", wraplength=620)
    detail_title_label.pack(fill="x", padx=18, pady=(16, 6))

    detail_chip_row = ctk.CTkFrame(detail_card, fg_color="transparent")
    detail_chip_row.pack(fill="x", padx=18, pady=(0, 10))
    ctk.CTkLabel(detail_chip_row, text="  From: You  ", font=("Calibri", 12, "bold"), text_color="#6B7280", fg_color="#F3F4F6", corner_radius=6, height=24).pack(side="left", padx=(0, 6))
    detail_to_label = ctk.CTkLabel(detail_chip_row, text="  To: (select a staff)  ", font=("Calibri", 12, "bold"), text_color="#6B7280", fg_color="#F3F4F6", corner_radius=6, height=24)
    detail_to_label.pack(side="left")


    chat_scroll_area = ctk.CTkScrollableFrame(detail_card, fg_color="#F9FAFB", border_width=1, border_color="#E5E7EB", corner_radius=8)
    chat_scroll_area.pack(fill="both", expand=True, padx=14, pady=(0, 8))
    ctk.CTkLabel(chat_scroll_area, text="Select a staff to compose a message", font=("Calibri", 13), text_color="#6B7280").pack(pady=40)
    reply_area = ctk.CTkFrame(detail_card, fg_color="transparent")
    reply_area.pack(fill="x", padx=18, pady=(0, 16))
    ctk.CTkLabel(reply_area, text="Reply", font=("Calibri", 14, "bold"), text_color="#111827", anchor="w").pack(fill="x", pady=(0, 4))
    reply_textbox = ctk.CTkTextbox(reply_area, height=90, fg_color="white", border_width=1, border_color="#D1D5DB", corner_radius=8, font=("Calibri", 13), text_color="#111827", wrap="word")
    reply_textbox.pack(fill="x")

    def on_send_reply_clicked():
        selected_staff_row = selected_staff_state["staff_row"]
        parent_window = detail_card.winfo_toplevel()

        if selected_staff_row is None:
            messagebox.showwarning("No recipient", "Please select a staff first.", parent=parent_window)
            return

        message_text = reply_textbox.get("1.0", "end").strip()
        if not message_text:
            messagebox.showwarning("Empty message", "Please type a message first.", parent=parent_window)
            return

        is_sent, error_message = send_direct_message_to_staff(app, selected_staff_row.id, message_text)
        if is_sent:
            show_staff_messages(selected_staff_row)
            messagebox.showinfo("Sent", "Message sent to " + str(selected_staff_row.name) + ".", parent=parent_window)
            reply_textbox.delete("1.0", "end")
        else:
            messagebox.showerror("Error", error_message, parent=parent_window)

    ctk.CTkButton(reply_area, text="Send Reply  ▶", fg_color="#1D9E75", hover_color="#17805e", text_color="white", font=("Calibri", 13, "bold"), corner_radius=8, width=130, height=32, command=on_send_reply_clicked).pack(side="right", pady=(8, 0))

    def open_user_chat(user_id):
        staff_row_to_open = get_user_row_by_id(app, user_id)
        if staff_row_to_open is not None:
            show_staff_messages(staff_row_to_open)

    messaging_navigation["open_user_chat"] = open_user_chat
    open_pending_conversation()