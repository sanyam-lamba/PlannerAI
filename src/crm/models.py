"""Shared data contracts for the PlannerAI CRM.

Every other module (Excel reader/writer, conversation agent, output
parser) imports `Lead` and its enums from here instead of re-defining
field names. Changing a field name only ever needs to happen in one
place.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class CallStatus(str, Enum):
    """Lifecycle status of a lead's outreach."""

    PENDING = "Pending"
    COMPLETED = "Completed"
    OPTED_OUT = "Opted Out"
    NO_ANSWER = "No Answer"


class Qualification(str, Enum):
    """Outcome of sales qualification during a call."""

    QUALIFIED = "Qualified"
    NOT_QUALIFIED = "Not Qualified"
    UNCLEAR = "Unclear"
    NOT_SET = ""


# Exact column order written to and read from the Excel CRM.
# excel_reader.py, excel_writer.py, and seed_sample_data.py all use
# this list so the sheet layout stays consistent everywhere.
EXCEL_COLUMNS: list[str] = [
    "Lead ID",
    "Name",
    "Phone",
    "Status",
    "Qualification",
    "Summary",
    "Requirements",
    "Objections",
    "Follow-up Date",
    "Meeting DateTime",
    "Last Contacted",
]


@dataclass
class Lead:
    """One row of the Excel CRM, representing a single lead."""

    lead_id: str
    name: str
    phone: str
    status: CallStatus = CallStatus.PENDING
    qualification: Qualification = Qualification.NOT_SET
    summary: str = ""
    requirements: str = ""
    objections: str = ""
    follow_up_date: Optional[str] = None
    meeting_datetime: Optional[str] = None
    last_contacted: Optional[str] = None

    def to_row(self) -> dict[str, str]:
        """Convert this Lead into an Excel-row dict keyed by column name."""
        return {
            "Lead ID": self.lead_id,
            "Name": self.name,
            "Phone": self.phone,
            "Status": self.status.value,
            "Qualification": self.qualification.value,
            "Summary": self.summary,
            "Requirements": self.requirements,
            "Objections": self.objections,
            "Follow-up Date": self.follow_up_date or "",
            "Meeting DateTime": self.meeting_datetime or "",
            "Last Contacted": self.last_contacted or "",
        }

    @staticmethod
    def from_row(row: dict) -> "Lead":
        """Build a Lead from a raw Excel row dict.

        Raises:
            KeyError: if a required column (Lead ID, Name, Phone) is missing.
            ValueError: if Status or Qualification holds a value outside
                the allowed enum options.
        """
        status_text = _none_if_blank(row.get("Status")) or CallStatus.PENDING.value
        qualification_text = _none_if_blank(row.get("Qualification")) or ""
        return Lead(
            lead_id=str(row["Lead ID"]).strip(),
            name=str(row["Name"]).strip(),
            phone=str(row["Phone"]).strip(),
            status=CallStatus(status_text),
            qualification=Qualification(qualification_text),
            summary=_none_if_blank(row.get("Summary")) or "",
            requirements=_none_if_blank(row.get("Requirements")) or "",
            objections=_none_if_blank(row.get("Objections")) or "",
            follow_up_date=_none_if_blank(row.get("Follow-up Date")),
            meeting_datetime=_none_if_blank(row.get("Meeting DateTime")),
            last_contacted=_none_if_blank(row.get("Last Contacted")),
        )


def _none_if_blank(value: object) -> Optional[str]:
    """Normalize empty cells (None, NaN, '') to None instead of the string 'nan'."""
    if value is None:
        return None
    text = str(value).strip()
    if text == "" or text.lower() == "nan":
        return None
    return text
