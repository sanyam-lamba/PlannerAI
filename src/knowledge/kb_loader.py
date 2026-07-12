"""Load and format PlannerAI's fictional company knowledge base.

The knowledge base is intentionally small and static (two JSON files)
rather than a vector database. With only a handful of FAQs and one
pricing table, injecting the whole thing into the LLM's system prompt
is simpler and more reliable than building retrieval for content this
size. If the KB grows much larger, keyword or embedding-based
retrieval would be worth revisiting.
"""
from __future__ import annotations

import json
from pathlib import Path

from config.settings import PROJECT_ROOT

KNOWLEDGE_BASE_DIR = PROJECT_ROOT / "knowledge_base"
COMPANY_PROFILE_PATH = KNOWLEDGE_BASE_DIR / "company_profile.json"
FAQS_PATH = KNOWLEDGE_BASE_DIR / "faqs.json"


class KnowledgeBaseError(Exception):
    """Raised when a knowledge base file is missing or malformed."""


def load_company_profile(path: str | Path = COMPANY_PROFILE_PATH) -> dict:
    """Load the fictional company's profile (services, pricing, etc.)."""
    profile = _load_json(path)
    if not isinstance(profile, dict):
        raise KnowledgeBaseError(f"{path} must contain a single JSON object.")
    return profile


def load_faqs(path: str | Path = FAQS_PATH) -> list[dict]:
    """Load the FAQ list, each item shaped {category, question, answer}."""
    faqs = _load_json(path)
    if not isinstance(faqs, list):
        raise KnowledgeBaseError(f"{path} must contain a JSON list of FAQ entries.")
    return faqs


def _load_json(path: str | Path) -> dict | list:
    path = Path(path)
    if not path.exists():
        raise KnowledgeBaseError(f"Knowledge base file not found: {path}")
    try:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except json.JSONDecodeError as error:
        raise KnowledgeBaseError(f"{path} is not valid JSON: {error}") from error


def format_knowledge_base_for_prompt(
    profile: dict | None = None, faqs: list[dict] | None = None
) -> str:
    """Render the company profile and FAQs as compact text for a system prompt.

    Phase 4's prompt builder embeds this text directly so the LLM
    always answers product and pricing questions grounded in this
    exact data instead of inventing details.

    Args:
        profile: Pre-loaded company profile, or None to load it here.
        faqs: Pre-loaded FAQ list, or None to load it here.

    Returns:
        A plain-text block summarizing the company, services, pricing,
        differentiators, and FAQs.
    """
    profile = profile if profile is not None else load_company_profile()
    faqs = faqs if faqs is not None else load_faqs()

    lines: list[str] = [
        f"Company: {profile['company_name']} - {profile['tagline']}",
        f"Mission: {profile['mission']}",
        "Target customers: " + ", ".join(profile["target_customers"]),
        "",
        "Services:",
    ]
    for service in profile["services"]:
        lines.append(f"- {service['name']}: {service['description']}")

    lines.append("")
    lines.append("Pricing:")
    for plan in profile["pricing"]:
        lines.append(f"- {plan['plan_name']} ({plan['price_display']}): {plan['best_for']}")

    lines.append("")
    lines.append("Key differentiators:")
    for point in profile["differentiators"]:
        lines.append(f"- {point}")

    lines.append("")
    lines.append("Frequently Asked Questions:")
    for faq in faqs:
        lines.append(f"Q: {faq['question']}")
        lines.append(f"A: {faq['answer']}")

    return "\n".join(lines)
