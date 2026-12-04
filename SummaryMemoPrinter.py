


        # Body paragraph (justified)
        body = (
            f"Presented below is the summary of the budget utilization of the {self.division} "
            f"for fiscal year {self.year}.\n\n"
            "Please provide explanation/justification on the Unutilized Fund.\n\n"
            "For your information and perusal."
        )
        c.setFont("Helvetica", 10)
        for paragraph in body.split("\n"):
            for line in self.wrap_text(paragraph, 95):
                c.drawString(left, y, line)
                y -= line_height
            y -= 2

        y -= line_height * 1

        # Signatories
        sig_space = 25  # space between BO and DH blocks

        # Budget Officer Block (left)
        bo_y = y
        c.setFont("Helvetica-Bold", 10)
        c.drawString(left, bo_y, bo_name)
        c.setFont("Helvetica", 10)
        c.drawString(left, bo_y - line_height, bo_desig)
        c.drawString(left, bo_y - 2 * line_height, bo_unit)

        # Division Head Block (right, aligned at right margin)
        dh_x = width / 2 + inch
        c.setFont("Helvetica-Bold", 10)
        c.drawString(dh_x, bo_y, dh_name)
        c.setFont("Helvetica", 10)
        c.drawString(dh_x, bo_y - line_height, dh_desig)
        c.drawString(dh_x, bo_y - 2 * line_height, dh_unit)

        y = bo_y - 3 * line_height - sig_space

        # Enclosure and CC
        c.setFont("Helvetica", 10)
        c.drawString(left, y, f"Encl: Status of Fund – {self.division}")
        y -= line_height
        c.drawString(left, y, f"CC: {cc}")
        y -= line_height
        c.drawString(left, y, f"Prepared by: {prepared_by}")

        c.showPage()

        # ---- PAGE 2: Utilization Table (unchanged) ----
        self.draw_utilization_table(c)
        c.save()

    def draw_utilization_table(self, c):
        # Draws the utilization table on page 2 (landscape)
        width, height = landscape(A4)
        y = height - inch * 0.75
        x = inch

        c.setPageSize(landscape(A4))
        c.setFont("Helvetica-Bold", 9)
        headers = [
            "Allotment Class", "Allotment", "Obl Q1", "Obl Q2", "Obl Q3", "Obl Q4",
            "Disb Q1", "Disb Q2", "Disb Q3", "Disb Q4", "Obl Rate", "Disb Rate",
            "Unused", "Unpaid"
        ]
        col_widths = [90, 60] + [55] * 8 + [60, 60, 60, 60]
        x_positions = [x]
        for w in col_widths[:-1]:
            x_positions.append(x_positions[-1] + w)

        # Header
        for xp, h in zip(x_positions, headers):
            c.drawString(xp, y, h)
        y -= 15
        c.line(x, y, x + sum(col_widths), y)
        y -= 10

        c.setFont("Helvetica", 8)
        for row in self.utilization_data:
            values = [
                row.get("label", ""),
                f"{row.get('allotment', 0):,.2f}",
                *(f"{v:,.2f}" for v in row.get("q_obl", [0, 0, 0, 0])),
                *(f"{v:,.2f}" for v in row.get("q_disb", [0, 0, 0, 0])),
                row.get("obl_rate", ""),
                row.get("disb_rate", ""),
                f"{row.get('unused', 0):,.2f}",
                f"{row.get('unpaid', 0):,.2f}",
            ]
            for xp, val in zip(x_positions, values):
                c.drawString(xp, y, str(val))
            y -= 13
            if y < inch:
                c.showPage()
                y = height - inch * 0.75
                c.setFont("Helvetica", 8)
                c.setFont("Helvetica-Bold", 9)
                for xp, h in zip(x_positions, headers):
                    c.drawString(xp, y, h)
                y -= 15
                c.line(x, y, x + sum(col_widths), y)
                y -= 10
                c.setFont("Helvetica", 8)

    @staticmethod
    def wrap_text(text, max_chars):
        words = text.split()
        lines = []
        current = ""
        for word in words:
            if len(current + " " + word) <= max_chars:
                current += " " + word if current else word
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines
