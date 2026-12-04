import tkinter as tk
import customtkinter as ctk


def co_section(cao_window, parent):
    cao_window.co_section_frame = ctk.CTkFrame(parent, fg_color="transparent")
    cao_window.co_section_frame.pack(fill="both", expand=True)

    cao_window._placeholder(cao_window.co_section_frame, "Capital Outlay (CO)")

    cao_window.co_frame = ctk.CTkFrame(cao_window.co_section_frame, corner_radius=15)
    cao_window.co_frame.pack(fill="both", expand=True, padx=20, pady=20)

    co_title = ctk.CTkLabel(cao_window.co_frame, text="Capital Outlay Allotment by Project", font=ctk.CTkFont(family="Inter", size=20, weight="bold"))
    co_title.pack(pady=(15, 5))
    
    all_years_option = "All Years"
    gaa_year_options = [all_years_option] 
    gaa_years = cao_window.get_gaa_years()
    for year in gaa_years:
        gaa_year_options.append(str(year))
        
    cao_window.co_selected_gaa_year = ctk.StringVar(value=all_years_option)
    
    co_filter_row = ctk.CTkFrame(cao_window.co_frame, fg_color="transparent")
    co_filter_row.pack(fill="x", padx=8, pady=(0,8))
    
    co_gaa_year_label = ctk.CTkLabel(co_filter_row, text="GAA Year:", font=ctk.CTkFont(family="Inter", size=13, weight="bold"))
    co_gaa_year_label.pack(side="left", padx=(0, 8))
    
    def compute_totals():
        total_allotment = 0
        total_obligated = 0
        for project_name, division, uacs_code, allotment_amount, obligated_amount, remaining_amount, disbursed_amount in cao_window.capital_outlay_data:
            total_allotment += allotment_amount
            total_obligated += obligated_amount
        return total_allotment, total_obligated

    def on_gaa_year_changed(selected_year):
        if selected_year == all_years_option:
            year_filter = None
        else:
            year_filter = selected_year

        cao_window.capital_outlay_data = cao_window.get_capital_outlay_data(year_filter)
        cao_window.co_current_page = 0

        new_total_allotment, new_total_obligated = compute_totals()
        co_total_allotment_label.configure(text=f"Allotment: ₱{new_total_allotment:,.2f}")
        co_total_obligated_label.configure(text=f"Obligated: ₱{new_total_obligated:,.2f}")

        co_canvas.xview_moveto(0)
        cao_window.draw_capital_outlay_graph(co_canvas, cao_window.get_capital_outlay_page())
        cao_window.update_co_page_label()

    co_gaa_year_dropdown = ctk.CTkOptionMenu(
        co_filter_row,
        values=gaa_year_options,
        variable=cao_window.co_selected_gaa_year,
        width=150,
        fg_color="#4a4c4e",
        button_color="#2c3e50",
        button_hover_color="#1f2d3a",
        command=on_gaa_year_changed
    )
    co_gaa_year_dropdown.pack(side="left")


    cao_window.capital_outlay_data = cao_window.get_capital_outlay_data()
    cao_window.co_current_page = 0
    total_co_allotment, total_co_obligated = compute_totals()
    
    # total_co_allotment = 0
    # total_co_obligated = 0
    # for project_name, division, uacs_code, allotment_amount, obligated_amount, remaining_amount, disbursed_amount in cao_window.capital_outlay_data:
    #     total_co_allotment += allotment_amount
    #     total_co_obligated += obligated_amount

    co_totals_row = ctk.CTkFrame(cao_window.co_frame, fg_color="transparent")
    co_totals_row.pack(fill="x", padx=8, pady=(0, 8))

    co_total_allotment_label = ctk.CTkLabel(co_totals_row, text=f"Allotment: ₱{total_co_allotment:,.2f}", font=ctk.CTkFont(family="Inter", size=13, weight="bold"), text_color="#0F766E")
    co_total_allotment_label.pack(side="left", padx=(0, 20))

    co_total_obligated_label = ctk.CTkLabel(co_totals_row, text=f"Obligated: ₱{total_co_obligated:,.2f}", font=ctk.CTkFont(family="Inter", size=13, weight="bold"), text_color="#3B82F6")
    co_total_obligated_label.pack(side="left")

    graph_wrapper = tk.Frame(cao_window.co_frame, bg="white")
    graph_wrapper.pack(fill="both", expand=True, padx=8, pady=(0, 10))

    horizontal_scrollbar = ctk.CTkScrollbar(graph_wrapper, orientation="horizontal")
    horizontal_scrollbar.pack(side="bottom", fill="x")

    co_canvas = tk.Canvas(graph_wrapper, bg="white", highlightthickness=0, xscrollincrement=70, xscrollcommand=horizontal_scrollbar.set)
    co_canvas.pack(side="top", fill="both", expand=True)
    horizontal_scrollbar.configure(command=co_canvas.xview)

    cao_window.co_canvas = co_canvas
    co_canvas.bind("<Configure>", lambda event: cao_window.draw_capital_outlay_graph(co_canvas, cao_window.get_capital_outlay_page()))
    co_canvas.bind("<Shift-MouseWheel>", lambda wheel_event: cao_window.scroll_graph_sideways(co_canvas, wheel_event))
    co_canvas.bind("<Motion>", lambda motion_event: cao_window.on_capital_outlay_hover(co_canvas, motion_event))
    co_canvas.bind("<Leave>", lambda leave_event: cao_window.hide_capital_outlay_tooltip(co_canvas))

    co_pagination_row = ctk.CTkFrame(cao_window.co_frame, fg_color="transparent")
    co_pagination_row.pack(fill="x", padx=8, pady=(0, 8))

    cao_window.co_page_label = ctk.CTkLabel(co_pagination_row, text="", font=ctk.CTkFont(family="Calibri", size=12, weight="bold"), text_color="#000000")
    cao_window.co_page_label.pack(side="left")

    co_next_button = ctk.CTkButton(co_pagination_row, text="Next", width=100, fg_color="#4a4c4e", hover_color="#2c3e50", command=cao_window.co_next_page)
    co_next_button.pack(side="right", padx=(6, 0))

    co_prev_button = ctk.CTkButton(co_pagination_row, text="Previous", width=100, fg_color="#4a4c4e", hover_color="#2c3e50", command=cao_window.co_previous_page)
    co_prev_button.pack(side="right", padx=(6, 0))

    cao_window.update_co_page_label()