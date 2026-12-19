"""Only fixed public queries leave this process. Never request imported URLs."""

import re
from datetime import date, datetime

import httpx

from domain import clean

CA = "https://publish.data.ca.gov/api/3/action/datastore_search"
RESOURCE = "111c8c88-21f6-453c-ae2c-b4785a0624f5"
US = "https://api.grants.gov/v1/api/search2"

SANTA_BARBARA = clean(
    {
        "title": "Scholarship Foundation of Santa Barbara | 2027-28 General Scholarship",
        "track": "scholarship",
        "apply": "https://apply.mykaleidoscope.com/SantaBarbara",
        "url": "https://www.sbscholarship.org/general-scholarship-program/",
        "verified": "2026-12-11",
        "evidence": """See https://www.sbscholarship.org/eligibility/ for exceptions and full rules.
Standard path requires Santa Barbara County schooling for four of grades 7 to 12, county high school graduation or GED by June, US citizenship, permanent residency or AB 540 eligibility, and full-time Title IV study. Check county residency, foster youth, home and boarding school provisions separately. State alone cannot establish eligibility.""",
        "documents": """Final high school transcript
FAFSA or CADAA Submission Summary
If applicable, college and undergraduate transcripts, graduate test scores
If homeschooled, affidavits for grades 9 to 12""",
        "terms": """General program lists January 31. Confirm year, cutoff and zone in current application. See https://www.sbscholarship.org/re-applicants/ for cycle. AI rules unverified.""",
    }
)


def normalize_date(raw):
    for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%m/%d/%Y %I:%M %p", "%Y-%m-%d %H:%M:%S"):
        try:
            parsed = datetime.strptime(raw.strip(), fmt)
            return parsed.strftime("%Y-%m-%d %H:%M" if "%M" in fmt else "%Y-%m-%d")
        except ValueError:
            pass
    return ""


def listing(track, title, url, deadline, evidence="", amount=""):
    return clean(
        {
            "track": track,
            "title": title,
            "url": url,
            "deadline": normalize_date(deadline),
            "evidence": evidence,
            "amount": str(amount or ""),
            "verified": date.today().isoformat(),
            "terms": "Source deadline as listed: " + (deadline or "unknown"),
        }
    )


def federal(client):
    for track, keywords in {
        "business": [
            "small business",
            "technology",
            "photography",
            "music production",
            "content creation",
        ],
        "creator": ["artist", "arts", "individuals"],
    }.items():
        for keyword in keywords:
            result = client.post(
                US, json={"keyword": keyword, "oppStatuses": "posted", "rows": 10}
            )
            result.raise_for_status()
            data = result.json()["data"]
            if data.get("errorMsgs"):
                raise ValueError
            for hit in data["oppHits"]:
                yield listing(
                    track,
                    hit["title"],
                    f"https://www.grants.gov/search-results-detail/{int(hit['id'])}",
                    hit.get("closeDate") or "",
                )


def california(client):
    offset = 0
    while offset < 10000:
        res = client.get(
            CA,
            params={
                "resource_id": RESOURCE,
                "limit": 250,
                "offset": offset,
                "sort": "_id asc",
            },
        )
        res.raise_for_status()
        page = res.json()["result"]
        rows = page["records"]
        for row in rows:
            if str(row.get("Status")).lower() not in ("active", "open", "forecasted"):
                continue
            types = row.get("ApplicantType") or ""
            evidence = "\n".join(
                str(row[k])
                for k in ("ApplicantType", "ApplicantTypeNotes", "Geography")
                if row.get(k)
            )
            for track, pattern in (
                ("business", "business|for.profit|small enterprise"),
                ("creator", "individual|artist"),
            ):
                if (
                    re.search(pattern, types, re.IGNORECASE)
                    and row.get("GrantURL", "")
                    and row["GrantURL"].startswith("https://")
                ):
                    yield listing(
                        track,
                        row["Title"],
                        row["GrantURL"],
                        row.get("ApplicationDeadline") or "",
                        evidence,
                        row.get("EstAmounts"),
                    )
        offset += len(rows)
        if not rows or offset >= page["total"]:
            break


def collect(source):
    with httpx.Client(timeout=12) as client:
        return list(source(client))
