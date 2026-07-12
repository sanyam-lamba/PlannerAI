"""Write call results back into the Excel CRM.

This is the only module that modifies leads.xlsx after Phase 1 creates
it. Uses openpyxl directly (not pandas) so only the specific cells
that changed get touched, existing formatting and every other row are
left completely alone.
"""
from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import Alignment
from openpyxl.worksheet.worksheet import Worksheet

from config.settings import LEADS_FILE_PATH
from src.crm.excel_reader import SHEET_NAME, LeadSheetError
from src.crm.models import EXCEL_COLUMNS, Lead
from src.llm.schemas import CallResult

LAST_CONTACTED_FORMAT = "%Y-%m-%d %H:%M"
MIN_ROW_HEIGHT_FOR_WRAPPED_TEXT = 45

# Columns this module is allowed to write. Lead ID, Name, and Phone are
# identity fields set once at seed time and never touched here.
_WRITABLE_COLUMNS = (
    "Status",
    "Qualification",
    "Summary",
    "Requirements",
    "Objections",
    "Follow-up Date",
    "Meeting DateTime",
    "Last Contacted",
)


def update_lead_after_call(
    lead: Lead,
    call_result: CallResult,
    path: str | Path = LEADS_FILE_PATH,
    called_at: datetime | None = None,
) -> None:
    """Write a call's outcome back into the lead's row in the Excel CRM.

    Args:
        lead: The lead that was called (used to locate the row by Lead ID).
        call_result: The structured outcome from Phase 5's extraction.
        path: Path to leads.xlsx.
        called_at: Timestamp to record as Last Contacted. Defaults to now.

    Raises:
        LeadSheetError: if the file doesn't exist, is locked by another
            program, is missing expected columns, or the lead's row
            can't be found.
    """
    path = Path(path)
    if not path.exists():
        raise LeadSheetError(f"Excel CRM not found at {path}.")

    called_at = called_at or datetime.now()

    try:
        workbook = load_workbook(path)
    except PermissionError as error:
        raise LeadSheetError(
            f"Cannot open {path}: it looks like it's open in another program "
            "(e.g. Excel). Close it and try again."
        ) from error

    if SHEET_NAME not in workbook.sheetnames:
        raise LeadSheetError(f"{path} has no '{SHEET_NAME}' sheet.")
    sheet = workbook[SHEET_NAME]

    column_index = _map_header_columns(sheet)
    missing = [c for c in EXCEL_COLUMNS if c not in column_index]
    if missing:
        raise LeadSheetError(f"{path} is missing required column(s): {missing}")

    row_number = _find_row_by_lead_id(sheet, column_index["Lead ID"], lead.lead_id)
    if row_number is None:
        raise LeadSheetError(f"Lead ID '{lead.lead_id}' not found in {path}.")

    values = {
        "Status": call_result.status.value,
        "Qualification": call_result.qualification.value,
        "Summary": call_result.summary,
        "Requirements": call_result.requirements,
        "Objections": call_result.objections,
        "Follow-up Date": call_result.follow_up_date or "",
        "Meeting DateTime": call_result.meeting_datetime or "",
        "Last Contacted": called_at.strftime(LAST_CONTACTED_FORMAT),
    }
    wrap_top = Alignment(wrap_text=True, vertical="top")
    for column_name in _WRITABLE_COLUMNS:
        cell = sheet.cell(
            row=row_number, column=column_index[column_name], value=values[column_name]
        )
        cell.alignment = wrap_top

    existing_height = sheet.row_dimensions[row_number].height
    if not existing_height or existing_height < MIN_ROW_HEIGHT_FOR_WRAPPED_TEXT:
        sheet.row_dimensions[row_number].height = MIN_ROW_HEIGHT_FOR_WRAPPED_TEXT

    _create_backup(path)
    workbook.save(path)


def _map_header_columns(sheet: Worksheet) -> dict[str, int]:
    """Build a {column name: 1-indexed column number} map from row 1."""
    return {cell.value: cell.column for cell in sheet[1] if cell.value is not None}


def _find_row_by_lead_id(sheet: Worksheet, lead_id_column: int, lead_id: str) -> int | None:
    """Return the 1-indexed row number whose Lead ID matches, or None."""
    for row_number in range(2, sheet.max_row + 1):
        cell_value = sheet.cell(row=row_number, column=lead_id_column).value
        if cell_value is not None and str(cell_value).strip() == lead_id:
            return row_number
    return None


def _create_backup(path: Path) -> Path:
    """Copy the CRM file to a backups/ folder next to it before modifying it."""
    backup_dir = path.parent / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = backup_dir / f"{path.stem}_{timestamp}{path.suffix}"
    shutil.copy2(path, backup_path)
    return backup_path
