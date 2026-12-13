"""Conservative material labels; source text is never discarded."""

import re


def normalize_material(raw: object) -> str:
    """Map an observed label to a small schema without guessing unknowns."""
    value = re.sub(r"\s+", " ", str(raw or "").strip().lower())
    if not value:
        return "unmapped"
    if value == "lead":
        return "lead"
    if value == "galvanized":
        return "galvanized_requires_review"
    if "unknown" in value:
        if "unlikely lead" in value or "likely non" in value:
            return "unknown_likely_non_lead"
        if "likely lead" in value:
            return "unknown_likely_lead"
        return "unknown"
    if value in {"non-lead", "non-lead - copper", "non-lead - plastic", "non-lead - other"}:
        return "non_lead"
    return "unmapped"


def derive_classification(system_material: str, customer_material: str) -> str:
    """Summarize two reported side labels; this is not a safety decision."""
    sides = (system_material, customer_material)
    if "lead" in sides:
        return "lead_reported"
    if any(side.startswith("unknown") for side in sides):
        return "unknown"
    if "galvanized_requires_review" in sides:
        return "galvanized_requires_review"
    if all(side == "non_lead" for side in sides):
        return "non_lead_reported"
    return "needs_review"
