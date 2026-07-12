"""Qualification questions the sales agent should work through on a call.

Used two ways: prompts.py embeds this list so the LLM knows what to
learn during the conversation, and Phase 5's output parser will reuse
these same `key` names when extracting structured qualification data
from the finished transcript, so the two phases stay in sync.
"""
from __future__ import annotations

QUALIFICATION_QUESTIONS: list[dict[str, str]] = [
    {
        "key": "wedding_date",
        "question": "When are you two planning to get married, roughly?",
        "determines": "Urgency, how soon they need vendors locked in.",
    },
    {
        "key": "city",
        "question": "Which city will the wedding be in?",
        "determines": "Whether PlannerAI's vendor network covers their location.",
    },
    {
        "key": "guest_count",
        "question": "About how many guests are you expecting?",
        "determines": "Scale of the wedding, informs package recommendation.",
    },
    {
        "key": "budget_range",
        "question": "Do you have a rough budget range in mind for vendors?",
        "determines": "Whether Essentials, Signature, or Bespoke fits best.",
    },
    {
        "key": "vendor_categories",
        "question": (
            "Which vendors are you still looking for, photography, catering, "
            "decor, jewelry, anything else?"
        ),
        "determines": "Which vendor categories the concierge needs to coordinate.",
    },
]
