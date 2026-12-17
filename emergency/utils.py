from datetime import timedelta

from django.utils import timezone


KEYWORD_TIERS = ("burst", "blast", "sparking", "flooding", "accident")

CRITICAL_SUB_ISSUES = {
    "water pipeline burst",
    "transformer blast",
    "live wire down",
    "sinkhole",
}
HIGH_SUB_ISSUES = {
    "main road pothole",
    "large garbage overflow",
    "sewage overflow",
}
MEDIUM_SUB_ISSUES = {
    "pothole",
    "streetlight broken",
    "minor pothole",
    "drain blockage",
}


def calculate_priority(category, sub_issue, description):
    text = f"{sub_issue} {description}".lower()
    normalized_issue = sub_issue.strip().lower()
    if any(term in text for term in CRITICAL_SUB_ISSUES):
        tier = "Critical"
    elif any(term in text for term in HIGH_SUB_ISSUES):
        tier = "High"
    elif normalized_issue in MEDIUM_SUB_ISSUES or any(term in text for term in MEDIUM_SUB_ISSUES):
        tier = "Medium"
    else:
        tier = "Low"

    tier_order = ["Low", "Medium", "High", "Critical"]
    if any(keyword in text for keyword in KEYWORD_TIERS):
        tier = tier_order[min(len(tier_order) - 1, tier_order.index(tier) + 1)]
    return tier


def completion_hours(priority):
    return {
        "Critical": 3,
        "High": 12,
        "Medium": 36,
        "Low": 96,
    }.get(priority, 96)


def completion_window(priority):
    return {
        "Critical": "2–4 hours",
        "High": "about 12 hours",
        "Medium": "24–48 hours",
        "Low": "3–5 days",
    }.get(priority, "3–5 days")


def set_incident_eta(incident):
    incident.estimated_completion = timezone.now() + timedelta(
        hours=completion_hours(incident.priority)
    )
