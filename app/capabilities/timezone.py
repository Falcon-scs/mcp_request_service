from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any

from .base import Capability, CapabilityMeta

_TZ_MAP: dict[str, tuple[str, float]] = {
    "utc": ("UTC", 0),
    "gmt": ("GMT", 0),
    "est": ("EST (UTC-5)", -5),
    "edt": ("EDT (UTC-4)", -4),
    "cst": ("CST (UTC-6)", -6),
    "cdt": ("CDT (UTC-5)", -5),
    "mst": ("MST (UTC-7)", -7),
    "pst": ("PST (UTC-8)", -8),
    "pdt": ("PDT (UTC-7)", -7),
    "ist": ("IST (UTC+5:30)", 5.5),
    "jst": ("JST (UTC+9)", 9),
    "cet": ("CET (UTC+1)", 1),
    "cest": ("CEST (UTC+2)", 2),
    "aest": ("AEST (UTC+10)", 10),
    "new york": ("EST/EDT", -5),
    "london": ("GMT/BST", 0),
    "paris": ("CET/CEST", 1),
    "berlin": ("CET/CEST", 1),
    "tokyo": ("JST (UTC+9)", 9),
    "sydney": ("AEST (UTC+10)", 10),
    "mumbai": ("IST (UTC+5:30)", 5.5),
    "dubai": ("GST (UTC+4)", 4),
    "singapore": ("SGT (UTC+8)", 8),
    "seoul": ("KST (UTC+9)", 9),
    "chicago": ("CST/CDT", -6),
    "denver": ("MST/MDT", -7),
    "los angeles": ("PST/PDT", -8),
    "seattle": ("PST/PDT", -8),
    "toronto": ("EST/EDT", -5),
}


def _extract_location(query: str) -> str | None:
    q = query.lower()
    for key in sorted(_TZ_MAP.keys(), key=len, reverse=True):
        if key in q:
            return key
    m = re.search(r"\b(?:in|for|at)\s+([a-z]+(?:\s+[a-z]+)?)", q)
    return m.group(1).strip() if m else None


class TimezoneCapability(Capability):
    meta = CapabilityMeta(
        name="timezone",
        description="Return the current time for a city or timezone abbreviation.",
        actions=("get_time",),
    )

    def execute(self, query: str) -> dict[str, Any]:
        location = _extract_location(query)
        if location and location in _TZ_MAP:
            label, offset_hours = _TZ_MAP[location]
            now = datetime.now(tz=timezone(timedelta(hours=offset_hours)))
            return {
                "location": location.title(),
                "timezone": label,
                "utc_offset_hours": offset_hours,
                "time": now.strftime("%Y-%m-%d %H:%M:%S"),
                "day_of_week": now.strftime("%A"),
            }
        now_utc = datetime.now(tz=timezone.utc)
        return {
            "location": location.title() if location else "Unknown",
            "timezone": "UTC (fallback — location not recognized)",
            "utc_offset_hours": 0,
            "time": now_utc.strftime("%Y-%m-%d %H:%M:%S"),
            "day_of_week": now_utc.strftime("%A"),
        }
