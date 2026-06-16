import os
import csv
import pandas as pd
from datetime import datetime
from config import REPORTS_DIR


def export_excel(results):
    if not results:
        raise ValueError("Aucune donnée à exporter.")
    os.makedirs(REPORTS_DIR, exist_ok=True)
    date_str = datetime.now().strftime("%Y_%m_%d_%H%M%S")
    filepath = os.path.join(REPORTS_DIR, f"presence_{date_str}.xlsx")

    df = pd.DataFrame(results)
    cols = ["date", "heure", "matricule", "nom", "prenom", "statut"]
    df = df[[c for c in cols if c in df.columns]]

    with pd.ExcelWriter(filepath, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Présences")
        ws = writer.sheets["Présences"]

        from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
        from openpyxl.utils import get_column_letter

        header_fill = PatternFill("solid", fgColor="2C3E50")
        header_font = Font(bold=True, color="FFFFFF", size=11)
        present_fill = PatternFill("solid", fgColor="D5F5E3")
        absent_fill = PatternFill("solid", fgColor="FADBD8")
        thin = Border(
            left=Side(style="thin", color="BDC3C7"),
            right=Side(style="thin", color="BDC3C7"),
            top=Side(style="thin", color="BDC3C7"),
            bottom=Side(style="thin", color="BDC3C7"),
        )

        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = thin

        for row in ws.iter_rows(min_row=2):
            statut_cell = None
            for cell in row:
                cell.alignment = Alignment(horizontal="center", vertical="center")
                cell.border = thin
                if ws.cell(row=1, column=cell.column).value == "statut":
                    statut_cell = cell
            if statut_cell:
                if statut_cell.value == "Présent":
                    for cell in row:
                        cell.fill = present_fill
                elif statut_cell.value == "Absent":
                    for cell in row:
                        cell.fill = absent_fill

        for col in ws.columns:
            max_len = max(len(str(c.value or "")) for c in col)
            ws.column_dimensions[get_column_letter(col[0].column)].width = min(max_len + 4, 30)

        ws.row_dimensions[1].height = 25

    return filepath


def export_csv(results):
    if not results:
        raise ValueError("Aucune donnée à exporter.")
    os.makedirs(REPORTS_DIR, exist_ok=True)
    date_str = datetime.now().strftime("%Y_%m_%d_%H%M%S")
    filepath = os.path.join(REPORTS_DIR, f"presence_{date_str}.csv")

    cols = ["date", "heure", "matricule", "nom", "prenom", "statut"]
    with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(results)

    return filepath
