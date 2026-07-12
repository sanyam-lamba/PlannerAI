"""Generate a sample Excel CRM file with example leads for PlannerAI.

Run this once (or any time you want to reset the demo data) to create
data/leads.xlsx. Safe to re-run: it overwrites the file with the same
fixed sample set below.

Usage:
    python scripts/seed_sample_data.py
"""
from __future__ import annotations

import sys
from pathlib import Path

# Allow running this script directly (`python scripts/seed_sample_data.py`)
# without installing the project as a package.
sys.path.append(str(Path(__file__).resolve().parent.parent))

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.worksheet import Worksheet

from src.crm.models import EXCEL_COLUMNS, CallStatus, Lead, Qualification

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
OUTPUT_PATH = DATA_DIR / "leads.xlsx"

# Fixed widths instead of auto-sizing from sample text length: real
# call summaries/requirements/objections run 150-250+ characters, far
# longer than this file's short made-up sample rows, so sizing off
# the sample data alone left long real text overflowing visually into
# neighboring columns.
COLUMN_WIDTHS: dict[str, int] = {
    "Lead ID": 10,
    "Name": 16,
    "Phone": 18,
    "Status": 12,
    "Qualification": 14,
    "Summary": 50,
    "Requirements": 40,
    "Objections": 35,
    "Follow-up Date": 14,
    "Meeting DateTime": 17,
    "Last Contacted": 16,
}
DATA_ROW_HEIGHT = 45

# Fictional leads for PlannerAI's (fictional) product demo. Mixes every
# Status/Qualification combination so Phase 2's filtering logic and
# Phase 6's writer both have realistic rows to work against.
SAMPLE_LEADS: list[Lead] = [
    Lead(lead_id="L001", name="Aarav Mehta", phone="+91-9820011223", status=CallStatus.PENDING),
    Lead(lead_id="L002", name="Priya Nair", phone="+91-9833344556", status=CallStatus.PENDING),
    Lead(lead_id="L003", name="Rohan Kapoor", phone="+91-9845566778", status=CallStatus.PENDING),
    Lead(
        lead_id="L004",
        name="Sneha Iyer",
        phone="+91-9856677889",
        status=CallStatus.COMPLETED,
        qualification=Qualification.QUALIFIED,
        summary="Getting married in Mumbai this December; loved the Signature package and wants a full vendor shortlist.",
        requirements="Needs photography, catering, and decor vendors coordinated; guest count around 300.",
        objections="Was weighing the one-time concierge fee against booking vendors herself.",
        meeting_datetime="2026-07-10 15:00",
        last_contacted="2026-07-05 11:20",
    ),
    Lead(
        lead_id="L005",
        name="Vikram Singh",
        phone="+91-9867788990",
        status=CallStatus.OPTED_OUT,
        qualification=Qualification.NOT_QUALIFIED,
        summary="Asked to be removed from the calling list.",
        objections="Not interested, receives too many sales calls.",
        last_contacted="2026-07-03 09:45",
    ),
    Lead(
        lead_id="L006",
        name="Ananya Rao",
        phone="+91-9878899001",
        status=CallStatus.NO_ANSWER,
        last_contacted="2026-07-04 16:10",
    ),
    Lead(lead_id="L007", name="Karan Malhotra", phone="+91-9889900112", status=CallStatus.PENDING),
    Lead(lead_id="L008", name="Ishita Desai", phone="+91-9891011223", status=CallStatus.PENDING),
    Lead(
        lead_id="L009",
        name="Farhan Sheikh",
        phone="+91-9802233445",
        status=CallStatus.COMPLETED,
        qualification=Qualification.UNCLEAR,
        summary="Exploring options for his wedding next year, wanted pricing before deciding.",
        requirements="Budget-conscious, wants photography and catering only, comparing with two other planners.",
        follow_up_date="2026-07-14",
        last_contacted="2026-07-06 12:00",
    ),
    Lead(lead_id="L010", name="Meera Joshi", phone="+91-9813344556", status=CallStatus.PENDING),
]


def build_workbook(leads: list[Lead]) -> Workbook:
    """Create a formatted Excel workbook from a list of Lead records.

    Args:
        leads: Leads to write, in the order they should appear as rows.

    Returns:
        An openpyxl Workbook with a single "Leads" sheet, header styled
        and frozen, fixed column widths, and word wrap enabled on
        every data cell so long free-text fields (Summary,
        Requirements, Objections) stay inside their own cell instead
        of overflowing into neighboring columns.
    """
    workbook = Workbook()
    sheet: Worksheet = workbook.active
    sheet.title = "Leads"

    sheet.append(EXCEL_COLUMNS)
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="305496", end_color="305496", fill_type="solid")
    for cell in sheet[1]:
        cell.font = header_font
        cell.fill = header_fill
    sheet.freeze_panes = "A2"

    wrap_top = Alignment(wrap_text=True, vertical="top")
    for lead in leads:
        row = lead.to_row()
        sheet.append([row[column] for column in EXCEL_COLUMNS])
        row_number = sheet.max_row
        sheet.row_dimensions[row_number].height = DATA_ROW_HEIGHT
        for cell in sheet[row_number]:
            cell.alignment = wrap_top

    for column_name, width in COLUMN_WIDTHS.items():
        column_letter = sheet.cell(row=1, column=EXCEL_COLUMNS.index(column_name) + 1).column_letter
        sheet.column_dimensions[column_letter].width = width

    return workbook


def main() -> None:
    """Generate data/leads.xlsx with sample lead data."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    workbook = build_workbook(SAMPLE_LEADS)
    workbook.save(OUTPUT_PATH)
    print(f"Created sample CRM with {len(SAMPLE_LEADS)} leads at: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
