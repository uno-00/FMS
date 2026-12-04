import customtkinter as ctk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


def personnel_services_section(cao_window, parent):
    cao_window.ps_section_frame = ctk.CTkFrame(parent, fg_color="transparent")
    cao_window.ps_section_frame.pack(fill="both", expand=True)

    cao_window._placeholder(cao_window.ps_section_frame, "Personnel Services (PS)")

    cao_window.pie_frame = ctk.CTkFrame(cao_window.ps_section_frame, corner_radius=15)
    cao_window.pie_frame.pack(fill="both", expand=True, padx=20, pady=20)

    title = ctk.CTkLabel(cao_window.pie_frame, text="Personnel Services Allotment Overview", font=("Inter", 20, "bold"))
    title.pack(pady=(15, 5))

    ps_data = cao_window.get_allotment_data("PS")

    total_allotment = 0
    for project_name, uacs_code, amount in ps_data:
        total_allotment += amount

    total_obligated = cao_window.get_obligation_data("PS")
    remaining_allotment = total_allotment - total_obligated

    pie_values = [total_obligated, remaining_allotment]
    pie_labels = ["Issued Obligation", "Unissued Obligation"]
    pie_colors = ["#2196F3", "#4CAF50"]

    def format_percentage_of_allotment(percentage_of_pie_sum):
        # sum(pie_values) == total_allotment, kaya direct na ang percentage
        return f"{percentage_of_pie_sum:.2f}%"

    pie_figure, pie_axis = plt.subplots(figsize=(5, 4))
    pie_wedges, wedge_labels, wedge_percentage_texts = pie_axis.pie(
        pie_values, labels=pie_labels, colors=pie_colors,
        autopct=format_percentage_of_allotment, startangle=90
    )
    pie_axis.set_aspect("equal")

    totals_summary_text = (
        f"Total Allotment: ₱{total_allotment:,.2f}\n"
        f"Total Obligated: ₱{total_obligated:,.2f}\n"
        f"Remaining Allotment: ₱{remaining_allotment:,.2f}"
    )
    pie_figure.text(0.02, 0.98, totals_summary_text, fontsize=9, fontweight="bold", color="#0C0C0C", verticalalignment="top", horizontalalignment="left")

    hover_tooltip = pie_axis.annotate("", xy=(0, 0), xytext=(15, 15), textcoords="offset points", bbox=dict(boxstyle="round", fc="white", ec="#2c3e50"), visible=False)

    wedge_to_amount_map = {}
    for wedge_index, pie_wedge in enumerate(pie_wedges):
        wedge_to_amount_map[pie_wedge] = (pie_labels[wedge_index], pie_values[wedge_index])

    def on_pie_hover(hover_event):
        if hover_event.inaxes != pie_axis:
            if hover_tooltip.get_visible():
                hover_tooltip.set_visible(False)
                pie_canvas.draw_idle()
            return

        hovered_wedge_found = False
        for pie_wedge in pie_wedges:
            cursor_is_inside_wedge, _ = pie_wedge.contains(hover_event)
            if cursor_is_inside_wedge:
                hovered_wedge_found = True
                wedge_label, wedge_amount = wedge_to_amount_map[pie_wedge]
                hover_tooltip.xy = (hover_event.xdata, hover_event.ydata)
                hover_tooltip.set_text(f"{wedge_label}: ₱{wedge_amount:,.2f}")
                hover_tooltip.set_visible(True)
                pie_canvas.draw_idle()
                break

        if not hovered_wedge_found and hover_tooltip.get_visible():
            hover_tooltip.set_visible(False)
            pie_canvas.draw_idle()

    pie_canvas = FigureCanvasTkAgg(pie_figure, master=cao_window.pie_frame)
    pie_canvas.draw()
    pie_canvas.get_tk_widget().pack(fill="both", expand=True, padx=20, pady=10)
    pie_canvas.mpl_connect("motion_notify_event", on_pie_hover)
    plt.close(pie_figure)