from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import os
from datetime import datetime
from docx.shared import RGBColor
from docx.shared import Inches
from docx.shared import Pt
from datetime import datetime


def clean_text(text):
    return str(text).replace("\n", " ").replace("\r", " ").strip()


#new add remove abbrev
def clean_office_name(raw_name):
    name = clean_text(raw_name).strip()
    if "-" in name:
        name = name.split("-", 1)[1]
    name = name.replace("_", " ").strip()
    return name

def resource_path(relative_path):
    import sys  # Added here to fix NameError
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

#new add
def set_font(run, name="Helvetica"):
    run.font.name = name
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts')
        rPr.append(rFonts)
    rFonts.set(qn('w:ascii'), name)
    rFonts.set(qn('w:hAnsi'), name)
    rFonts.set(qn('w:eastAsia'), name)
    rFonts.set(qn('w:cs'), name)

def export_memos_to_word(division_groups, export_folder, sender1_info, sender2_info, year, as_of_str, get_office_info, sanitize_filename):
    for division, entries in division_groups.items():
        div_head, div_pos, div_name = get_office_info(division)
        s1_head, s1_pos, s1_office = sender1_info
        s2_head, s2_pos, s2_office = sender2_info

        as_of_display = datetime.strptime(as_of_str, "%Y-%m-%d").strftime("%B %d, %Y")

        short_division = division.strip().split()[0]
        docx_filename = os.path.join(export_folder, f"Memo_{sanitize_filename(short_division)} as of {as_of_display}.docx")

        doc = Document()
        normal_style = doc.styles['Normal']
        normal_style.font.name = "Helvetica"
        normal_rPr = normal_style.element.get_or_add_rPr()
        normal_rFonts = normal_rPr.find(qn('w:rFonts'))
        if normal_rFonts is None:
            normal_rFonts = OxmlElement('w:rFonts')
            normal_rPr.append(normal_rFonts)
        normal_rFonts.set(qn('w:ascii'), "Helvetica")
        normal_rFonts.set(qn('w:hAnsi'), "Helvetica")
        normal_rFonts.set(qn('w:eastAsia'), "Helvetica")
        normal_rFonts.set(qn('w:cs'), "Helvetica")

        # Set Foolscap page size (8.5 x 13 inches) and margins
        section = doc.sections[0]
        section.page_width = Inches(8.5)
        section.page_height = Inches(13)
        section.top_margin = Inches(0.55)
        section.bottom_margin = Inches(0.25)
        section.left_margin = Inches(0.85)
        section.right_margin = Inches(0.75)

        # Add logo
        logo_path = resource_path("NMP Logo.png")
        if os.path.exists(logo_path):
            doc.add_picture(logo_path, width=Inches(1.18))
            last_paragraph = doc.paragraphs[-1]
            last_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

        para = doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = para.add_run(clean_office_name(s2_office))
        run.bold = True
        set_font(run)
        
        #Add sender office name (Orig)
        # para = doc.add_paragraph()
        # para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        # run = para.add_run(clean_text(s2_office))
        # run.bold = True
        


        # Add MEMORANDUM title
        doc.add_paragraph("MEMORANDUM", style='Normal').alignment = WD_ALIGN_PARAGRAPH.LEFT

        # Header Table
        table = doc.add_table(rows=0, cols=2)
        table.autofit = False
        table.columns[0].width = Inches(1.0)  # Adjust label column width (e.g. 1.0 inch)
        table.columns[1].width = Inches(5.5)  # Remaining width (for A4 or long bond layout)


        today = datetime.today().strftime("%B %d, %Y")  # Example: "July 24, 2025"
        def add_row(label, content, bold_label=False, bold_content=False):
            row = table.add_row()
            cell0 = row.cells[0]
            cell1 = row.cells[1]
            p0 = cell0.paragraphs[0]
            p1 = cell1.paragraphs[0]
            run0 = p0.add_run(label)
            run1 = p1.add_run(content)
            if bold_label: run0.bold = True
            if bold_content: run1.bold = True

        add_row("FOR:", div_head, bold_label=True, bold_content=True)
        add_row("", div_pos)
        add_row("", div_name)
        add_row("FROM:", s1_head, bold_label=True, bold_content=True)
        add_row("", s1_pos)
##        add_row("", s1_office)
        add_row("", s2_head, bold_content=True)
        add_row("", s2_pos)
        add_row("DATE:", today, bold_label=True, bold_content=True)
        add_row("SUBJECT:", f"Status of Fund – {division.split('-', 1)[-1].strip() if '-' in division else division}", bold_label=True, bold_content=True)

        doc.add_paragraph()

        doc.add_paragraph(
            f"We respectfully submit the summary reflecting the budget utilization of your good office as of {as_of_display}."
        )

        doc.add_paragraph("Presented below is your Budget Utilization Rate (BUR), including remaining balances. A graphical illustration is provided in Annex 'A' for your reference.")

        from collections import defaultdict
        fund_groups = defaultdict(list)
        for data in entries:
            fund_groups[data[1]].append(data)

        def interpret_fund_label(f):
            if "General Fund (01)" in f and "101101" in f:
                return "Current Year"
            elif "General Fund (01)" in f and "102101" in f:
                return "Continuing Appropriation"
            return f

        def format_money(x):
            return clean_text(f"{x:,.2f}")

        from docx.shared import Pt

        for fund, data_list in fund_groups.items():
            fund_label = interpret_fund_label(fund)
            doc.add_paragraph(f"Funding Source: {fund} ({fund_label})")

            table = doc.add_table(rows=1, cols=8)
            table.style = 'Table Grid'

            # Set column widths (in inches — adjust as needed for spacing)
            col_widths = [Inches(0.5), Inches(0.9), Inches(1.0), Inches(0.8),
                          Inches(1.0), Inches(0.8), Inches(1.0), Inches(1.0)]

            for i, width in enumerate(col_widths):
                for row in table.rows:
                    row.cells[i].width = width

            # Header row
            hdr_cells = table.rows[0].cells
            headers = ["Type", "Allotment", "Total Obligation", "Obligation Rate",
                       "Total Disbursement", "Disbursement Rate", "Unutilized Allotment", "Unpaid Obligation"]
            for i, text in enumerate(headers):
                para = hdr_cells[i].paragraphs[0]
                run = para.add_run(text)
                run.bold = True
                run.font.size = Pt(9)  # ← Font size for header
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER

            # Sort and populate data rows
            sorted_data = sorted(data_list, key=lambda x: ("CO" if x[2] == "CO" else "MOOE"))

            for data in sorted_data:
                uacs = data[2]
                allot, q1, q2, q3, q4, total_obl, obl_rate, d1, d2, d3, d4, total_disb, disb_rate, unused, unpaid = data[3:]
                row_cells = table.add_row().cells
                row_data = [
                    uacs,
                    format_money(allot),
                    format_money(total_obl),
                    f"{obl_rate:.2f}%",
                    format_money(total_disb),
                    f"{disb_rate:.2f}%",
                    format_money(unused),
                    format_money(unpaid)
                ]
                for i, val in enumerate(row_data):
                    para = row_cells[i].paragraphs[0]
                    run = para.add_run(val)
                    run.font.size = Pt(8)  # ← Font size for data
                    para.alignment = WD_ALIGN_PARAGRAPH.CENTER

        doc.add_paragraph(
            f"In this regard, we encourage you to closely monitor and expedite the procurement and implementation of the approved programs, activities, and projects for Fiscal Year {year}. This will help further enhance the Agency's Budget Utilization Rate (BUR)."
        )

        doc.add_paragraph("For your reference and information.\n\nThank you.")

        doc.add_paragraph()
        doc.add_paragraph(s1_head).runs[0].bold = True
        doc.add_paragraph(s1_pos)
        doc.add_paragraph(s1_office)

        doc.add_paragraph()
        doc.add_paragraph(s2_head).runs[0].bold = True
        doc.add_paragraph(s2_pos)


        # Footer content
        doc.add_paragraph()  # empty spacer line

        p1 = doc.add_paragraph()
        # run1 = p1.add_run(f"Encl: Status of Fund of {clean_text(division)}, Annex 'A'")
        run1 = p1.add_run(f"Encl: Status of Fund of {clean_office_name(division)}, Annex 'A'")
        run1.font.size = Pt(8)

        p2 = doc.add_paragraph()
        run2 = p2.add_run("CC: NONE")
        run2.font.size = Pt(8)

        p3 = doc.add_paragraph()
        run3 = p3.add_run("CC: FSD/FORTES/CLJ")
        run3.font.size = Pt(8)

        doc.save(docx_filename)
        
def export_bur_to_word(division_groups, export_folder, sender1_info, sender2_info, year, as_of_str, class_label_map, get_office_info, sanitize_filename):
    as_of_display = datetime.strptime(as_of_str, "%Y-%m-%d").strftime("%B %d, %Y")

    for division, entries in division_groups.items():
        div_head, div_pos, div_name = get_office_info(division)
        s1_head, s1_pos, s1_office = sender1_info
        s2_head, s2_pos, s2_office = sender2_info

        division_after_dash = division.split("-", 1)[-1].strip() if "-" in division else division
        short_division = division.strip().split()[0]
        docx_filename = os.path.join(export_folder, f"BUR_{sanitize_filename(short_division)} as of {as_of_display}.docx")

        doc = Document()
        normal_style = doc.styles['Normal']
        normal_style.font.name = "Helvetica"
        normal_rPr = normal_style.element.get_or_add_rPr()
        normal_rFonts = normal_rPr.find(qn('w:rFonts'))
        if normal_rFonts is None:
            normal_rFonts = OxmlElement('w:rFonts')
            normal_rPr.append(normal_rFonts)
        normal_rFonts.set(qn('w:ascii'), "Helvetica")
        normal_rFonts.set(qn('w:hAnsi'), "Helvetica")
        normal_rFonts.set(qn('w:eastAsia'), "Helvetica")
        normal_rFonts.set(qn('w:cs'), "Helvetica")

        section = doc.sections[0]
        section.page_width = Inches(8.5)
        section.page_height = Inches(13)
        section.top_margin = Inches(0.55)
        section.bottom_margin = Inches(0.25)
        section.left_margin = Inches(0.85)
        section.right_margin = Inches(0.75)

        logo_path = resource_path("NMP Logo.png")
        if os.path.exists(logo_path):
            doc.add_picture(logo_path, width=Inches(1.18))
            last_paragraph = doc.paragraphs[-1]
            last_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

        para = doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = para.add_run(clean_office_name(s2_office))
        run.bold = True
        set_font(run)

        doc.add_paragraph("MEMORANDUM", style='Normal').alignment = WD_ALIGN_PARAGRAPH.LEFT

        table = doc.add_table(rows=0, cols=2)
        table.autofit = False
        table.columns[0].width = Inches(1.0)
        table.columns[1].width = Inches(5.5)

        today = datetime.today().strftime("%B %d, %Y")

        def add_row(label, content, bold_label=False, bold_content=False):
            row = table.add_row()
            cell0 = row.cells[0]
            cell1 = row.cells[1]
            p0 = cell0.paragraphs[0]
            p1 = cell1.paragraphs[0]
            run0 = p0.add_run(label)
            run1 = p1.add_run(content)
            if bold_label: run0.bold = True
            if bold_content: run1.bold = True

        add_row("FOR:", div_head, bold_label=True, bold_content=True)
        add_row("", div_pos)
        add_row("", div_name)
        add_row("FROM:", s1_head, bold_label=True, bold_content=True)
        add_row("", s1_pos)
        add_row("", s2_head, bold_content=True)
        add_row("", s2_pos)
        add_row("DATE:", today, bold_label=True, bold_content=True)
        add_row("SUBJECT:", f"Budget Utilization Rate FY {year} – {division_after_dash}", bold_label=True, bold_content=True)

        doc.add_paragraph()

        doc.add_paragraph(
            f"We respectfully submit the summary reflecting the budget utilization of your good office as of {as_of_display}."
        )

        doc.add_paragraph(
            "Presented below is your Budget Utilization Rate (BUR), including remaining balances."
        )

        from collections import defaultdict
        fund_groups = defaultdict(list)
        for data in entries:
            fund_groups[data[1]].append(data)

        def interpret_fund_label(f):
            if "General Fund (01)" in f and "101101" in f:
                return "Current Year"
            elif "General Fund (01)" in f and "102101" in f:
                return "Continuing Appropriation"
            return f

        def format_money(x):
            return clean_text(f"{x:,.2f}")

        for fund, data_list in fund_groups.items():
            fund_label = interpret_fund_label(fund)
            doc.add_paragraph(f"Funding Source: {fund} ({fund_label})")

            table = doc.add_table(rows=1, cols=5)
            table.style = 'Table Grid'

            col_widths = [Inches(1.3), Inches(1.2), Inches(1.2), Inches(1.1), Inches(1.3)]
            for i, width in enumerate(col_widths):
                for row in table.rows:
                    row.cells[i].width = width

            hdr_cells = table.rows[0].cells
            headers = ["Allotment Class", "Allotment", "Obligation", "Obligation Rate", "Unused Allotment"]
            for i, text in enumerate(headers):
                para = hdr_cells[i].paragraphs[0]
                run = para.add_run(text)
                run.bold = True
                run.font.size = Pt(9)
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER

            sorted_data = sorted(data_list, key=lambda x: ("CO" if x[2] == "CO" else "MOOE"))
            for data in sorted_data:
                uacs = data[2]
                allot, q1, q2, q3, q4, total_obl, obl_rate, d1, d2, d3, d4, total_disb, disb_rate, unused, unpaid = data[3:]
                row_cells = table.add_row().cells
                row_data = [
                    f"({class_label_map.get(uacs, uacs)})",
                    format_money(allot),
                    format_money(total_obl),
                    f"{obl_rate:.2f}%",
                    format_money(unused),
                ]
                for i, val in enumerate(row_data):
                    para = row_cells[i].paragraphs[0]
                    run = para.add_run(val)
                    run.font.size = Pt(8)
                    para.alignment = WD_ALIGN_PARAGRAPH.CENTER

        doc.add_paragraph("For your reference and information.\n\nThank you.")

        doc.add_paragraph()
        doc.add_paragraph(s1_head).runs[0].bold = True
        doc.add_paragraph(s1_pos)
        doc.add_paragraph(s1_office)

        doc.add_paragraph()
        doc.add_paragraph(s2_head).runs[0].bold = True
        doc.add_paragraph(s2_pos)

        doc.add_paragraph()

        p1 = doc.add_paragraph()
        run1 = p1.add_run(f"Encl: Budget Utilization Rate of {clean_office_name(division)}, Annex 'A'")
        run1.font.size = Pt(8)

        p2 = doc.add_paragraph()
        run2 = p2.add_run("CC: NONE")
        run2.font.size = Pt(8)

        p3 = doc.add_paragraph()
        run3 = p3.add_run("CC: FSD/FORTES/CLJ")
        run3.font.size = Pt(8)

        doc.save(docx_filename)
    
