"""Local matching and packet generation. All source text is untrusted data."""

import re
from datetime import UTC, date, datetime
from urllib.parse import parse_qsl, urlencode, urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

TRACKS = {
    "business": "Small business",
    "creator": "Individual / creator",
    "scholarship": "College scholarship",
}
LOCATIONS = {
    "business": "Business location",
    "creator": "Individual residence",
    "scholarship": "Student residency",
}
FIELDS = {
    "title": "Title",
    "url": "Official URL",
    "apply": "Official application URL",
    "deadline": "Deadline (YYYY-MM-DD or YYYY-MM-DD HH:MM)",
    "zone": "Time zone (IANA)",
    "amount": "Award amount",
    "evidence": "Eligibility evidence from source",
    "state": "Required state code",
    "documents": "Required documents (one per line)",
    "verified": "Last verified (YYYY-MM-DD)",
    "policy": "AI writing policy",
    "terms": "AI restrictions / source notes",
}
PROFILE = {
    "location": "State code",
    "background": "Background and relevant work",
    "goal": "Project or study plan",
    "impact": "Expected impact",
    "budget": "Intended use of funds",
}
DECISIONS = ("Unknown", "Meets", "Fails")
POLICIES = ("Unknown", "Allowed", "Restricted", "Prohibited")


def canonical(url):
    p = urlsplit(url)
    if (
        p.scheme != "https"
        or not p.hostname
        or p.username is not None
        or p.port not in (None, 443)
        or re.search(r"[\s\\\x00-\x1f]", url)
    ):
        raise ValueError
    query = urlencode(
        sorted(
            (k, v)
            for k, v in parse_qsl(p.query, keep_blank_values=True)
            if not k.lower().startswith("utm_")
        )
    )
    return (
        p.hostname.lower()
        + p.path.rstrip("/")
        + "?"
        + query
        + ("#" + p.fragment if p.fragment else "")
    )


def cutoff(row):
    """Date-only or floating deadlines never imply a cutoff instant."""
    z = row.get("zone")
    zone = ZoneInfo(z) if z else None
    value = row.get("deadline")
    if not value:
        return None
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}( \d{2}:\d{2})?", value):
        raise ValueError
    if len(value) == 10:
        date.fromisoformat(value)
        return None
    naive = datetime.strptime(value, "%Y-%m-%d %H:%M")
    if not zone:
        return None
    local = naive.replace(tzinfo=zone)
    if local.utcoffset() != local.replace(fold=1).utcoffset():
        raise ValueError
    return local.astimezone(UTC)


def state(code):
    if code and not re.fullmatch("[A-Z]{2}", code):
        raise ValueError
    return code


def clean(data):
    r = {k: data.get(k, "").strip() for k in [*FIELDS, "track", "decision", "reason"]}
    r["policy"] = r["policy"] or "Unknown"
    r["decision"] = r["decision"] or "Unknown"
    if (
        r["track"] not in TRACKS
        or r["decision"] not in DECISIONS
        or r["policy"] not in POLICIES
    ):
        raise ValueError
    canonical(r["url"])
    if r["apply"]:
        canonical(r["apply"])
    r["title"] = r["title"] or urlsplit(r["url"]).hostname
    r["state"] = state(r["state"].upper())
    if r["verified"] and date.fromisoformat(r["verified"]) > date.today():
        raise ValueError
    try:
        cutoff(r)
    except ZoneInfoNotFoundError:
        raise ValueError from None
    return r


def match(r, p, now):
    missing, failed, passed = [], [], []
    required = r["state"]
    if required:
        actual = p.get("location")
        label = LOCATIONS[r["track"]]
        if not actual:
            missing.append(f"{label} unknown. Requires {required}.")
        elif actual != required:
            failed.append(f"{label} is {actual}. Requires {required}.")
        else:
            passed.append(f"{label} matches {required}.")
    if not any(p.values()):
        missing.append("Approve relevant applicant facts in this track.")
    if not r["verified"]:
        missing.append("Verify the official listing.")
    if not r["evidence"]:
        missing.append("Record the official criteria.")
    if r["decision"] == "Unknown" or not r["reason"]:
        missing.append(
            "Check all criteria against approved facts and explain the result."
        )
    elif r["decision"] == "Fails":
        failed.append(r["reason"])
    else:
        passed.append(r["reason"])
    end = cutoff(r)
    if end is None:
        missing.append("Confirm deadline date, time and zone.")
    elif end <= now:
        failed.append("Deadline passed.")
    else:
        passed.append("Deadline ahead.")
    return (
        "Ineligible" if failed else "Missing Information" if missing else "Eligible",
        failed + missing + passed,
    )


def reminder(r, now):
    end = cutoff(r)
    if end and end <= now:
        return ""
    if not r["deadline"]:
        return "Verify deadline"
    if end:
        days = (end - now).total_seconds() / 86400
        if days <= 1:
            return "Due within 24 hours"
        if days <= 30:
            return f"Due within {7 if days <= 7 else 30} days"
    else:
        days = (date.fromisoformat(r["deadline"][:10]) - now.date()).days
        if days <= 30:
            return "Check cutoff now" if days >= -1 else "Check if closed"
    return ""


def packet(r, p):
    lines = [
        r["title"],
        "AI writing: " + r["policy"],
        "",
        "CHECKLIST",
        "[ ] Verify eligibility and deadline with the sponsor's published rules",
        "[ ] Check writing rules, word limits and required disclosures",
    ]
    lines += ["[ ] " + s for s in r["documents"].splitlines() if s.strip()] or [
        "[ ] Confirm required documents"
    ]
    lines += [
        "[ ] Review final answers and complete the official form manually",
        "",
        "OUTLINE",
    ]
    study = r["track"] == "scholarship"
    prompts = {
        "background": "Educational background" if study else "Relevant experience",
        "goal": "Study plan" if study else "Project plan",
        "impact": "What will change?",
        "budget": "How will the award be used?",
    }
    if study:
        lines.append("Connect academic preparation, motivation and education costs.")
    elif r["track"] == "business":
        lines.append(
            "Connect services, intended customers, milestones and project costs."
        )
    else:
        lines.append("Connect your practice, audience, creative goals and resources.")
    lines.extend(f"{i}. {s}" for i, s in enumerate(prompts.values(), 1))
    if r["policy"] == "Allowed":
        lines += ["", "WORKING ANSWERS (adapt to official questions)"]
        for key, title in prompts.items():
            lines.extend([title, p.get(key) or "[Add approved facts]", ""])
    else:
        lines += [
            "",
            "Answer generation withheld. Check rules and write independently.",
        ]
    return "\n".join(lines)
