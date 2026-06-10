"""
reporter.py — Results export module

Generates an Excel (.xlsx) file with analysis results:
  - Sheet 1: Comparative table of similar drugs (formatted)
  - Sheet 2: Clinical trials from ClinicalTrials.gov

Uses openpyxl (via pandas) to create a professionally formatted Excel:
colors, column widths, and frozen panes.

For Streamlit: export_to_excel() returns in-memory bytes
(no physical file needed on disk).
"""

import io
from datetime import datetime

import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from src.analyzer import SimilarDrug


# ──────────────────────────────────────────────
# Main function: export to Excel
# ──────────────────────────────────────────────

def export_to_excel(
    seed: dict,
    similar_drugs: list[SimilarDrug],
    trials: list[dict] | None = None,
) -> bytes:
    """
    Generates a complete Excel file with analysis results.

    Args:
        seed: dict of the searched drug.
        similar_drugs: list of SimilarDrug from the analyzer.
        trials: list of clinical trials (from ClinicalTrialsHarvester).
                If None, that sheet is not included.

    Returns:
        bytes of the Excel file (ready for st.download_button or saving).
    """
    buffer = io.BytesIO()

    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        _write_similar_drugs_sheet(writer, seed, similar_drugs)

        if trials:
            _write_trials_sheet(writer, trials)

    buffer.seek(0)
    return buffer.getvalue()


# ──────────────────────────────────────────────
# Sheet 1: Similar drugs
# ──────────────────────────────────────────────

def _write_similar_drugs_sheet(
    writer: pd.ExcelWriter,
    seed: dict,
    similar_drugs: list[SimilarDrug],
):
    """Writes the similar drugs sheet with professional formatting."""
    seed_name = seed.get("name", "drug")

    data = pd.DataFrame({
        "Drug": [f.name for f in similar_drugs],
        "Max phase": [f.max_phase for f in similar_drugs],
        "Mechanism of action": [
            ", ".join(f.mechanism_of_action) if f.mechanism_of_action else "—"
            for f in similar_drugs
        ],
        "Shared targets": [
            ", ".join(f.shared_targets) if f.shared_targets else "—"
            for f in similar_drugs
        ],
        "Shared indications": [
            len(f.shared_indications) for f in similar_drugs
        ],
        "Target score": [f.score_target for f in similar_drugs],
        "MoA score": [f.score_mechanism for f in similar_drugs],
        "Indication score": [f.score_indication for f in similar_drugs],
        "Total score": [f.score_total for f in similar_drugs],
    })

    sheet_name = "Similar drugs"
    data.to_excel(writer, sheet_name=sheet_name, index=False, startrow=2)

    wb = writer.book
    ws = wb[sheet_name]

    ws["A1"] = f"Similar drugs to {seed_name}"
    ws["A1"].font = Font(bold=True, size=14, color="2C3E50")

    ws["A2"] = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    ws["A2"].font = Font(italic=True, size=9, color="7F8C8D")

    header_font = Font(bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill(start_color="2C3E50", end_color="2C3E50", fill_type="solid")
    thin_border = Border(
        bottom=Side(style="thin", color="BDC3C7"),
    )

    for col_idx in range(1, len(data.columns) + 1):
        cell = ws.cell(row=3, column=col_idx)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    total_score_col = len(data.columns)
    for row_idx in range(4, 4 + len(data)):
        cell = ws.cell(row=row_idx, column=total_score_col)
        value = cell.value or 0
        if value >= 0.7:
            cell.fill = PatternFill(start_color="D5F5E3", end_color="D5F5E3", fill_type="solid")
        elif value >= 0.4:
            cell.fill = PatternFill(start_color="FEF9E7", end_color="FEF9E7", fill_type="solid")
        else:
            cell.fill = PatternFill(start_color="FADBD8", end_color="FADBD8", fill_type="solid")

        for col in range(1, len(data.columns) + 1):
            ws.cell(row=row_idx, column=col).border = thin_border

    col_widths = [20, 15, 40, 20, 12, 12, 12, 12, 12]
    for i, width in enumerate(col_widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = width

    ws.freeze_panes = "A4"


# ──────────────────────────────────────────────
# Sheet 2: Clinical trials
# ──────────────────────────────────────────────

def _write_trials_sheet(writer: pd.ExcelWriter, trials: list[dict]):
    """Writes the clinical trials sheet with the most relevant columns."""
    data = pd.DataFrame({
        "NCT ID": [e.get("nct_id", "") for e in trials],
        "Title": [e.get("title", "") for e in trials],
        "Phase": [e.get("phase", "") for e in trials],
        "Status": [e.get("status", "") for e in trials],
        "Sponsor": [e.get("sponsor", "") for e in trials],
        "Conditions": [
            ", ".join(e.get("conditions", [])) if e.get("conditions") else "—"
            for e in trials
        ],
        "Interventions": [
            ", ".join(e.get("interventions", [])) if e.get("interventions") else "—"
            for e in trials
        ],
        "Enrollment": [e.get("enrollment", 0) for e in trials],
        "Start date": [e.get("start_date", "") for e in trials],
    })

    sheet_name = "Clinical trials"
    data.to_excel(writer, sheet_name=sheet_name, index=False, startrow=1)

    wb = writer.book
    ws = wb[sheet_name]

    ws["A1"] = "Clinical trials — ClinicalTrials.gov"
    ws["A1"].font = Font(bold=True, size=13, color="2C3E50")

    header_font = Font(bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill(start_color="2980B9", end_color="2980B9", fill_type="solid")

    for col_idx in range(1, len(data.columns) + 1):
        cell = ws.cell(row=2, column=col_idx)
        cell.font = header_font
        cell.fill = header_fill

    col_widths = [15, 50, 10, 15, 25, 30, 30, 12, 12]
    for i, width in enumerate(col_widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = width

    ws.freeze_panes = "A3"


# ──────────────────────────────────────────────
# Quick terminal test
# ──────────────────────────────────────────────
if __name__ == "__main__":
    from src.analyzer import analyze_similarity

    seed_demo = {
        "id": "CHEMBL3137343",
        "name": "PEMBROLIZUMAB",
        "mechanism_of_action": ["Programmed cell death protein 1 inhibitor"],
        "targets": [{"symbol": "PDCD1", "name": "PD-1"}],
        "indications": [
            {"disease": "lung cancer", "disease_id": "EFO_0001071"},
            {"disease": "melanoma", "disease_id": "EFO_0000756"},
        ],
    }

    candidates_demo = [
        {
            "id": "CHEMBL_NIVO", "name": "NIVOLUMAB", "max_phase": "APPROVAL",
            "mechanism_of_action": ["Programmed cell death protein 1 antagonist"],
            "target_symbol": "PDCD1",
            "indications": [
                {"disease": "lung cancer", "disease_id": "EFO_0001071"},
                {"disease": "melanoma", "disease_id": "EFO_0000756"},
            ],
        },
        {
            "id": "CHEMBL_ATEZO", "name": "ATEZOLIZUMAB", "max_phase": "PHASE_III",
            "mechanism_of_action": ["Programmed cell death 1 ligand 1 inhibitor"],
            "target_symbol": "CD274",
            "indications": [
                {"disease": "lung cancer", "disease_id": "EFO_0001071"},
            ],
        },
    ]

    ranking = analyze_similarity(seed_demo, candidates_demo)

    trials_demo = [
        {
            "nct_id": "NCT02578680",
            "title": "Study of Pembrolizumab in NSCLC",
            "phase": "PHASE3",
            "status": "COMPLETED",
            "sponsor": "Merck Sharp & Dohme",
            "conditions": ["Non-Small Cell Lung Cancer"],
            "interventions": ["Pembrolizumab"],
            "enrollment": 1274,
            "start_date": "2015-10",
        },
    ]

    excel_bytes = export_to_excel(seed_demo, ranking, trials_demo)
    path = "/tmp/drug_similarity_report.xlsx"
    with open(path, "wb") as f:
        f.write(excel_bytes)
    print(f"Excel saved to {path} ({len(excel_bytes)} bytes)")
