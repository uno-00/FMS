import tkinter as tk
from tkinter import ttk
from Budget_Allotment import BudgetAllotmentApp
from BFAR_obligations import BFAR_obligations
from BFAR_disbursements import BFAR_disbursements
from AllotmentSummaryForm import AllotmentSummaryForm
from ObligationsSummaryForm import ObligationsSummaryForm
from DisbursementSummaryForm import DisbursementSummaryForm
from AllotmentBalanceForm import AllotmentBalanceForm


class BFARForm(tk.Frame):
    def __init__(self, parent, connection=None, dark_mode=False):
        super().__init__(parent)
        self.connection = connection
        self.dark_mode = dark_mode
        self.active_btn = None
        self.forms = {}  # 🔑 cache for forms

        # Theme colors
        self.bg = "#2c3e50" if dark_mode else "#f4f6f9"
        self.fg = "white" if dark_mode else "#2c3e50"
        self.header_bg = "#1abc9c" if dark_mode else "#007acc"
        self.nav_bg = "#16a085" if dark_mode else "#005f99"
        self.nav_hover = "#1dd1a1" if dark_mode else "#007acc"
        self.nav_active = "#0e6655" if dark_mode else "#004080"
        self.card_bg = "#34495e" if dark_mode else "white"
        self.card_border = "#1abc9c" if dark_mode else "#ddd"

        self.config(bg=self.bg)
        self.create_layout()
        self.show_main_view()

    def create_layout(self):
        # --- Header Bar ---
        self.header = tk.Frame(self, bg=self.header_bg, height=50)
        self.header.pack(side="top", fill="x")

        title = tk.Label(
            self.header,
            text="📊 Budget and Financial Accountability Report (BFAR) 1 & 1-A",
            font=("Segoe UI", 14, "bold"),
            bg=self.header_bg,
            fg="white",
            anchor="w",
            padx=15
        )
        title.pack(side="left", fill="y")

        # --- Navigation Bar ---
        self.navbar = tk.Frame(self, bg=self.nav_bg, height=40)
        self.navbar.pack(side="top", fill="x")

        options = [
            ("📊 Allotments", "allotments"),
            ("🧾 Obligations", "obligations"),
            ("💸 Disbursements", "disbursements"),
            ("📑 Allotments Summary", "allotment_summary"),
            ("📑 Obligations Summary", "obligation_summary"),
            ("📑 Allotment Balances", "allot_balance_summary"),
            ("📑 Disbursements Summary", "disbursement_summary"),
        ]

        self.buttons = {}
        for text, key in options:
            btn = tk.Label(
                self.navbar,
                text=text,
                bg=self.nav_bg,
                fg="white",
                padx=12,
                pady=6,
                font=("Segoe UI", 10),
                cursor="hand2"
            )
            btn.pack(side="left", padx=1)

            # Single click = show existing form
            btn.bind("<Button-1>", lambda e, k=key, b=btn: self.on_nav_click(b, k, reload=False))
            # Double click = reload form
            btn.bind("<Double-Button-1>", lambda e, k=key, b=btn: self.on_nav_click(b, k, reload=True))
            # Hover effects
            btn.bind("<Enter>", lambda e, b=btn: self._on_hover(b))
            btn.bind("<Leave>", lambda e, b=btn: self._on_leave(b))

            self.buttons[key] = btn

        # --- Main content frame ---
        self.main_frame = tk.Frame(self, bg=self.bg)
        self.main_frame.pack(fill="both", expand=True, padx=15, pady=15)

        # Inner card container
        self.card = tk.Frame(
            self.main_frame,
            bg=self.card_bg,
            bd=1,
            relief="groove",
            highlightbackground=self.card_border,
            highlightthickness=1
        )
        self.card.pack(fill="both", expand=True, padx=5, pady=5)

    def clear_card(self):
        for widget in self.card.winfo_children():
            widget.destroy()

    def on_nav_click(self, btn, key, reload=False):
        # Reset active button style
        if self.active_btn:
            self.active_btn.config(bg=self.nav_bg, font=("Segoe UI", 10))
        btn.config(bg=self.nav_active, font=("Segoe UI", 10, "bold"))
        self.active_btn = btn

        # Show or reload form
        self._show_form(key, reload=reload)

    def _on_hover(self, btn):
        if btn != self.active_btn:
            btn.config(bg=self.nav_hover)

    def _on_leave(self, btn):
        if btn != self.active_btn:
            btn.config(bg=self.nav_bg)

    # --- Views ---
    def _show_form(self, key, reload=False):
        # Reload means destroy existing instance
        if reload and key in self.forms:
            self.forms[key].destroy()
            del self.forms[key]

        if key not in self.forms:
            if key == "allotments":
                frame = BudgetAllotmentApp(self.card, self.connection)
            elif key == "obligations":
                frame = BFAR_obligations(self.card, self.connection)
            elif key == "disbursements":
                frame = BFAR_disbursements(self.card, self.connection)
            elif key == "allotment_summary":
                frame = AllotmentSummaryForm(
                    self.card,
                    connection=self.connection,
                    dark_mode=self.dark_mode,   
                    bg=self.card_bg,        
                    fg=self.fg                
                )
            elif key == "obligation_summary":
                frame = ObligationsSummaryForm(
                    self.card,
                    connection=self.connection,
                    dark_mode=self.dark_mode,
                    bg=self.card_bg,
                    fg=self.fg
                )
            elif key == "allot_balance_summary":
                frame = AllotmentBalanceForm(
                    self.card,
                    connection=self.connection,
                    dark_mode=self.dark_mode,
                    bg=self.card_bg,
                    fg=self.fg
                )
            elif key == "disbursement_summary":
                frame = DisbursementSummaryForm(
                    self.card,
                    connection=self.connection,
                    dark_mode=self.dark_mode,
                    bg=self.card_bg,
                    fg=self.fg
                )
            else:
                return

            self.forms[key] = frame
            frame.pack(fill="both", expand=True)

        # Hide all forms then show selected
        for f in self.forms.values():
            f.pack_forget()
        self.forms[key].pack(fill="both", expand=True)

    def show_main_view(self):
        self._show_form("allotments", reload=False)


# --- Run standalone ---
if __name__ == "__main__":
    root = tk.Tk()
    root.title("BFAR Dashboard")
    root.geometry("1000x600")

    app = BFARForm(root, connection=None, dark_mode=False)
    app.pack(fill="both", expand=True)

    root.mainloop()
