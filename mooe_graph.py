import customtkinter as ctk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.patches import Patch


def mooe_section(cao_window, parent):
    cao_window.mooe_section_frame = ctk.CTkFrame(parent, fg_color="transparent")
    cao_window.mooe_section_frame.pack(fill="both", expand=True)

    cao_window._placeholder(cao_window.mooe_section_frame, "Maintenance and Other Operating Expenses (MOOE)")

    cao_window.mooe_pie_frame = ctk.CTkFrame(cao_window.mooe_section_frame, corner_radius=15)
    cao_window.mooe_pie_frame.pack(fill="both", expand=True, padx=20, pady=20)

    mooe_title = ctk.CTkLabel(cao_window.mooe_pie_frame, text="Maintenance and Other Operating Expenses Overview", font=("Inter", 20, "bold"))
    mooe_title.pack(pady=(15, 5))

    mooe_filter_row = ctk.CTkFrame(cao_window.mooe_pie_frame, fg_color="transparent")
    mooe_filter_row.pack(fill="x", padx=20, pady=(0, 10))

    mooe_funding_source_label = ctk.CTkLabel(mooe_filter_row, text="Funding Source:", font=ctk.CTkFont(family="Segoe UI", size=13))
    mooe_funding_source_label.pack(side="left", padx=(0, 8))

    mooe_funding_source_options = cao_window.get_funding_source_options()

    cao_window.mooe_funding_source_dropdown = ctk.CTkOptionMenu(mooe_filter_row, values=mooe_funding_source_options, command=cao_window.on_mooe_funding_source_selected)
    cao_window.mooe_funding_source_dropdown.set(cao_window.mooe_selected_funding_source)
    cao_window.mooe_funding_source_dropdown.pack(side="left")

    mooe_chart_row = ctk.CTkFrame(cao_window.mooe_pie_frame, fg_color="transparent")
    mooe_chart_row.pack(fill="both", expand=True, padx=10, pady=10)

    cao_window.mooe_chart_column = ctk.CTkFrame(mooe_chart_row, fg_color="transparent")
    cao_window.mooe_chart_column.pack(fill="both", expand=True)

    # ---------------- DATA ----------------
    total_mooe_obligated = cao_window.get_obligation_data("MOOE", cao_window.mooe_selected_funding_source)
    total_mooe_disbursed = cao_window.get_disbursement_data("MOOE", cao_window.mooe_selected_funding_source)
    mooe_allotment_data = cao_window.get_allotment_data("MOOE", cao_window.mooe_selected_funding_source)

    total_mooe_allotment = 0
    for project_name, uacs_code, amount in mooe_allotment_data:
        total_mooe_allotment += amount

    remaining_mooe_allotment = max(total_mooe_allotment - total_mooe_obligated, 0)
    obligated_not_disbursed = max(total_mooe_obligated - total_mooe_disbursed, 0)
    total_mooe_earmark_ongoing = cao_window.get_earmark_ongoing_data("MOOE", cao_window.mooe_selected_funding_source)

    obligation_rate = 0
    if total_mooe_allotment:
        obligation_rate = total_mooe_obligated / total_mooe_allotment * 100

    disbursement_rate = 0
    if total_mooe_obligated:
        disbursement_rate = total_mooe_disbursed / total_mooe_obligated * 100

    unutilized_rate = 0
    if total_mooe_allotment:
        unutilized_rate = 100 - obligation_rate

    mooe_figure, mooe_axis = plt.subplots(figsize=(6, 4.5))
    remaining_wedge = None
    wedge_tooltip_texts = []

    if total_mooe_allotment > 0:
        mooe_axis.pie(
            [1],
            colors=["#1E3A8A"],
            radius=1.0,
            startangle=90,
            counterclock=False,
            wedgeprops=dict(edgecolor="white", linewidth=2),
        )
        overlay_values = [total_mooe_disbursed, obligated_not_disbursed, remaining_mooe_allotment]
        overlay_colors = ["#10B981", "#8B5CF6", "#F59E0B"]

        #pie colored values
        overlay_wedges, _, overlay_percent_texts = mooe_axis.pie(
            overlay_values,
            colors=overlay_colors,
            radius=0.93,
            startangle=90,
            counterclock=False,
            autopct=lambda pct: f"{pct:.1f}%" if pct > 0 else "",
            pctdistance=0.6,
            wedgeprops=dict(edgecolor="white", linewidth=2),
            textprops=dict(fontsize=9, color="white", fontweight="bold"),
        )
        remaining_wedge = overlay_wedges[2]
        
        overlay_rate_values = [disbursement_rate, obligation_rate, unutilized_rate]
        for wedge_index, percent_text in enumerate(overlay_percent_texts):
            if overlay_values[wedge_index] > 0:
                percent_text.set_text(f"{overlay_rate_values[wedge_index]:.2f}%")
            else:
                percent_text.set_text("")
        wedge_tooltip_texts = [
            (overlay_wedges[0], f"Disbursed: ₱{total_mooe_disbursed:,.2f}\nDisbursement Rate: {disbursement_rate:.2f}%"),
            (overlay_wedges[1], f"Obligation Issued: ₱{total_mooe_obligated:,.2f}\nObligation Rate: {obligation_rate:.2f}%"),
            (overlay_wedges[2], f"Unissued Obligation: ₱{remaining_mooe_allotment:,.2f}\nUnutilized Rate: {unutilized_rate:.2f}%\nOngoing Earmark: ₱{total_mooe_earmark_ongoing:,.2f}"),
        ]

        # mooe_axis.text(0, -1.12, "Total Allotment = 100%", ha="center", va="top",
        #                fontsize=9, fontweight="bold", color="#9b59b6")

        mooe_axis.legend(
            handles=[
                Patch(color="#4F46E5", label="Allotment"),
                Patch(color="#10B981", alpha=1.00, label="Disbursed"),
                Patch(color="#8B5CF6", alpha=1.00, label="Obligation Issued"),
                Patch(color="#F59E0B", alpha=1.00, label="Unissued Obligation"),
            ],
            loc="center left",
            bbox_to_anchor=(1.0, 0.5),
            fontsize=9,
            frameon=False,
        )
    else:
        mooe_axis.axis("off")
        mooe_axis.text(0.5, 0.5, "No allotment data", ha="center", va="center", fontsize=11)

    mooe_axis.set_aspect("equal")

    mooe_summary_text = (
        f"Total Allotment: ₱{total_mooe_allotment:,.2f}\n"
        f"Obligation Issued: ₱{total_mooe_obligated:,.2f}\n"
        f"Total Disbursed: ₱{total_mooe_disbursed:,.2f}\n"
        f"Unissued Obligation: ₱{remaining_mooe_allotment:,.2f}"
    )
    mooe_figure.text(0.02, 0.98, mooe_summary_text, fontsize=9, fontweight="bold",
                     color="#0C0C0C", verticalalignment="top", horizontalalignment="left")

    mooe_earmark_hover_tooltip = mooe_axis.annotate(
        "", xy=(0, 0), xytext=(15, 15), textcoords="offset points",
        bbox=dict(boxstyle="round", fc="white", ec="#2c3e50"), visible=False
    )

    def on_mooe_pie_hover(hover_event):
        if hover_event.inaxes != mooe_axis or not wedge_tooltip_texts:
            if mooe_earmark_hover_tooltip.get_visible():
                mooe_earmark_hover_tooltip.set_visible(False)
                mooe_pie_canvas.draw_idle()
            return

        hovered_wedge_found = False
        for pie_wedge, tooltip_text in wedge_tooltip_texts:
            cursor_is_inside_wedge, _ = pie_wedge.contains(hover_event)
            if cursor_is_inside_wedge:
                hovered_wedge_found = True
                mooe_earmark_hover_tooltip.xy = (hover_event.xdata, hover_event.ydata)
                mooe_earmark_hover_tooltip.set_text(tooltip_text)
                mooe_earmark_hover_tooltip.set_visible(True)
                mooe_pie_canvas.draw_idle()
                break

        if not hovered_wedge_found and mooe_earmark_hover_tooltip.get_visible():
            mooe_earmark_hover_tooltip.set_visible(False)
            mooe_pie_canvas.draw_idle()
            
            
    mooe_pie_canvas = FigureCanvasTkAgg(mooe_figure, master=cao_window.mooe_chart_column)
    mooe_pie_canvas.draw()
    mooe_pie_canvas.get_tk_widget().pack(fill="both", expand=True, padx=20, pady=10)
    mooe_pie_canvas.mpl_connect("motion_notify_event", on_mooe_pie_hover)
    plt.close(mooe_figure)