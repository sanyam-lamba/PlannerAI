"""Read leads from the Excel CRM and filter to those ready to be called.

This module only reads data/leads.xlsx — it never writes to it.
Writing back after a call is excel_writer.py's job (Phase 6), kept
separate so a bug in one direction can never corrupt the other.
"""
from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from config.settings import LEADS_FILE_PATH
from src.crm.models import EXCEL_COLUMNS, CallStatus, Lead

logger = logging.getLogger(__name__)

SHEET_NAME = "Leads"


class LeadSheetError(Exception):
    """Raised when the Excel CRM file is missing or structurally invalid."""


def load_all_leads(path: str | Path = LEADS_FILE_PATH) -> list[Lead]:
    """Read every row of the Excel CRM into Lead objects.

    Rows with a value that doesn't match the expected schema (e.g. a
    mistyped Status) are logged as warnings and skipped rather than
    crashing the whole load — one bad row shouldn't block every other
    lead from being called.

    Args:
        path: Path to the leads.xlsx file.

    Returns:
        All successfully parsed leads, in sheet order.

    Raises:
        LeadSheetError: if the file doesn't exist or is missing
            required columns.
    """
    path = Path(path)
    if not path.exists():
        raise LeadSheetError(
            f"Excel CRM not found at {path}. "
            "Run `python scripts/seed_sample_data.py` to generate sample data."
        )

    dataframe = pd.read_excel(path, sheet_name=SHEET_NAME)
    missing_columns = [c for c in EXCEL_COLUMNS if c not in dataframe.columns]
    if missing_columns:
        raise LeadSheetError(
            f"{path} is missing required column(s): {missing_columns}. "
            f"Expected columns: {EXCEL_COLUMNS}"
        )

    leads: list[Lead] = []
    for row_number, row in enumerate(dataframe.to_dict(orient="records"), start=2):
        try:
            leads.append(Lead.from_row(row))
        except (ValueError, KeyError) as error:
            logger.warning("Skipping row %d in %s: %s", row_number, path.name, error)

    return leads


def get_pending_leads(path: str | Path = LEADS_FILE_PATH) -> list[Lead]:
    """Return only leads ready to be called (Status == Pending).

    Completed, Opted Out, and No Answer leads are all excluded — this
    run only ever calls fresh Pending leads. Retrying No Answer leads
    would be a deliberate future extension, not part of this filter.

    Args:
        path: Path to the leads.xlsx file.

    Returns:
        Pending leads, in sheet order.
    """
    all_leads = load_all_leads(path)
    pending = [lead for lead in all_leads if lead.status == CallStatus.PENDING]
    logger.info(
        "Loaded %d leads total, %d are Pending and will be called.",
        len(all_leads),
        len(pending),
    )
    return pending
