"""Download college data from the U.S. Department of Education's College Scorecard.

Writes data/states.js (an index) and one data/XX.js file per state, which index.html reads.

    python3 fetch_colleges.py          # all 50 states and D.C.

Uses the shared DEMO_KEY unless SCORECARD_API_KEY is set. DEMO_KEY allows only
a few requests a day; a free personal key is at https://api.data.gov/signup/
"""

import datetime
import getpass
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api.data.gov/ed/collegescorecard/v1/schools"

# Scorecard field name -> label shown in the app
MAJORS = {
    "agriculture": "Agriculture",
    "architecture": "Architecture",
    "biological": "Biology",
    "business_marketing": "Business and marketing",
    "communication": "Communication and journalism",
    "communications_technology": "Communications technology",
    "computer": "Computer science",
    "construction": "Construction trades",
    "education": "Education",
    "engineering": "Engineering",
    "engineering_technology": "Engineering technology",
    "english": "English",
    "ethnic_cultural_gender": "Ethnic, cultural and gender studies",
    "family_consumer_science": "Family and consumer science",
    "health": "Health and nursing",
    "history": "History",
    "humanities": "Liberal arts and humanities",
    "language": "Foreign languages",
    "legal": "Legal studies",
    "library": "Library science",
    "mathematics": "Mathematics and statistics",
    "mechanic_repair_technology": "Mechanic and repair",
    "military": "Military technology",
    "multidiscipline": "Interdisciplinary studies",
    "parks_recreation_fitness": "Parks, recreation and fitness",
    "personal_culinary": "Culinary and personal services",
    "philosophy_religious": "Philosophy and religion",
    "physical_science": "Physical sciences",
    "precision_production": "Precision production",
    "psychology": "Psychology",
    "public_administration_social_service": "Public service and social work",
    "resources": "Natural resources and conservation",
    "science_technology": "Science technician",
    "security_law_enforcement": "Criminal justice",
    "social_science": "Social sciences",
    "theology_religious_vocation": "Theology",
    "transportation": "Transportation",
    "visual_performing": "Visual and performing arts",
}

# First two digits of a program's federal (CIP) code -> key in MAJORS
CIP_FAMILIES = {
    "01": "agriculture", "03": "resources", "04": "architecture", "05": "ethnic_cultural_gender",
    "09": "communication", "10": "communications_technology", "11": "computer", "12": "personal_culinary",
    "13": "education", "14": "engineering", "15": "engineering_technology", "16": "language",
    "19": "family_consumer_science", "22": "legal", "23": "english", "24": "humanities", "25": "library",
    "26": "biological", "27": "mathematics", "29": "military", "30": "multidiscipline",
    "31": "parks_recreation_fitness", "38": "philosophy_religious", "39": "theology_religious_vocation",
    "40": "physical_science", "41": "science_technology", "42": "psychology",
    "43": "security_law_enforcement", "44": "public_administration_social_service", "45": "social_science",
    "46": "construction", "47": "mechanic_repair_technology", "48": "precision_production",
    "49": "transportation", "50": "visual_performing", "51": "health", "52": "business_marketing",
    "54": "history",
}

PROGRAM_FIELDS = ["code", "title", "credential.level", "counts.ipeds_awards2"]

STATES = set("""AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV
    NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY""".split())

INCOME_LEVELS = ["0-30000", "30001-48000", "48001-75000", "75001-110000", "110001-plus"]

BASE_FIELDS = [
    "id",
    "school.name",
    "school.city",
    "school.state",
    "school.ownership",
    "school.degrees_awarded.predominant",
    "school.school_url",
    "school.price_calculator_url",
    "latest.student.size",
    "latest.student.demographics.student_faculty_ratio",
    "latest.admissions.admission_rate.overall",
    "latest.cost.tuition.in_state",
    "latest.cost.tuition.out_of_state",
    "latest.cost.attendance.academic_year",
    "latest.cost.booksupply",
    "latest.cost.roomboard.oncampus",
    "latest.cost.otherexpense.oncampus",
    "latest.cost.avg_net_price.overall",
    "latest.completion.completion_rate_4yr_150nt",
    "latest.completion.completion_rate_less_than_4yr_150nt",
    "latest.aid.median_debt.completers.overall",
]


def fields():
    wanted = list(BASE_FIELDS)
    for sector in ("public", "private"):
        wanted += [f"latest.cost.net_price.{sector}.by_income_level.{level}" for level in INCOME_LEVELS]
    wanted += [f"latest.programs.cip_4_digit.{name}" for name in PROGRAM_FIELDS]
    return ",".join(wanted)


def fetch_page(page, key):
    query = urllib.parse.urlencode({
        "api_key": key,
        "school.operating": 1,
        "school.degrees_awarded.predominant": "2,3",  # mostly associate or bachelor's
        "school.ownership": "1,2",  # public and private non-profit
        "fields": fields(),
        "per_page": 100,
        "page": page,
        "sort": "id",  # keeps pages from overlapping
    })
    with urllib.request.urlopen(f"{API}?{query}", timeout=60) as response:
        return json.load(response)


def web_url(address):
    if not address:
        return None
    return address if address.startswith(("http://", "https://")) else "https://" + address


def to_programs(row, level):
    """Programs at one credential level: [major, title, degrees in a year]."""
    programs = []
    for program in row.get("latest.programs.cip_4_digit") or []:
        family = CIP_FAMILIES.get(program["code"][:2])
        if not family or program["credential"]["level"] != level:
            continue
        degrees = (program.get("counts") or {}).get("ipeds_awards2")
        if degrees:
            programs.append([MAJORS[family], program["title"].rstrip("."), degrees])
    programs.sort(key=lambda item: item[2] or 0, reverse=True)
    return programs


def to_college(row):
    public = row["school.ownership"] == 1
    sector = "public" if public else "private"
    two_year = row["school.degrees_awarded.predominant"] == 2
    completion = "less_than_4yr" if two_year else "4yr"

    # Shares are worked out from the program counts. Scorecard's own percentage fields
    # disagreed with them, badly so for some colleges.
    programs = to_programs(row, 2 if two_year else 3)  # associate or bachelor's
    totals = {}
    for major, _title, degrees in programs:
        totals[major] = totals.get(major, 0) + degrees
    everything = sum(totals.values())
    majors = [[major, round(count / everything, 4)] for major, count in totals.items()]
    majors.sort(key=lambda item: item[1], reverse=True)

    return {
        "id": row["id"],
        "name": row["school.name"],
        "city": row["school.city"],
        "state": row["school.state"],
        "public": public,
        "years": 2 if two_year else 4,
        "url": web_url(row.get("school.school_url")),
        "calculator": web_url(row.get("school.price_calculator_url")),
        "students": row.get("latest.student.size"),
        "ratio": row.get("latest.student.demographics.student_faculty_ratio"),
        "admission": row.get("latest.admissions.admission_rate.overall"),
        "tuitionIn": row.get("latest.cost.tuition.in_state"),
        "tuitionOut": row.get("latest.cost.tuition.out_of_state"),
        "sticker": row.get("latest.cost.attendance.academic_year"),
        "books": row.get("latest.cost.booksupply"),
        "housing": row.get("latest.cost.roomboard.oncampus"),
        "other": row.get("latest.cost.otherexpense.oncampus"),
        "netPrice": row.get("latest.cost.avg_net_price.overall"),
        "netByIncome": [
            row.get(f"latest.cost.net_price.{sector}.by_income_level.{level}") for level in INCOME_LEVELS
        ],
        "graduation": row.get(f"latest.completion.completion_rate_{completion}_150nt"),
        "debt": row.get("latest.aid.median_debt.completers.overall"),
        "majors": majors,
        "programs": programs,
    }


def write_js(path, prefix, value):
    path.write_text(prefix + json.dumps(value, separators=(",", ":")) + ";\n")


def main():
    key = os.environ.get("SCORECARD_API_KEY", "").strip()
    if not key and sys.stdin.isatty():
        key = getpass.getpass("Paste your College Scorecard key and press Return (it stays hidden): ").strip()
    key = key or "DEMO_KEY"
    print("Using the shared DEMO_KEY." if key == "DEMO_KEY" else "Using your own key.", flush=True)

    rows, page = [], 0
    try:
        while True:
            data = fetch_page(page, key)
            rows += data["results"]
            page += 1
            print(f"Downloaded {len(rows)} of {data['metadata']['total']}", flush=True)
            if not data["results"] or len(rows) >= data["metadata"]["total"]:
                break
            time.sleep(0.5)
    except urllib.error.HTTPError as error:
        limit = error.headers.get("X-RateLimit-Limit")
        left = error.headers.get("X-RateLimit-Remaining")
        detail = f" This key allows {limit} requests per period and has {left} left." if limit else ""
        sys.exit(f"College Scorecard returned {error.code} {error.reason}.{detail} Nothing was changed.")
    except urllib.error.URLError as error:
        sys.exit(f"Could not reach College Scorecard: {error.reason}. Nothing was changed.")

    by_state = {}
    for row in rows:
        if row["school.state"] in STATES:
            by_state.setdefault(row["school.state"], []).append(to_college(row))
    if "MO" not in by_state:
        sys.exit("The download looks incomplete. Nothing was changed.")

    folder = Path(__file__).with_name("data")
    folder.mkdir(exist_ok=True)
    for state, colleges in by_state.items():
        colleges.sort(key=lambda c: c["name"])
        write_js(folder / f"{state}.js",
                 f'(window.STATE_DATA = window.STATE_DATA || {{}})["{state}"] = ', colleges)
    write_js(folder / "states.js", "window.COLLEGE_INDEX = ", {
        "fetched": datetime.date.today().isoformat(),
        "majors": sorted(MAJORS.values()),
        "states": {state: len(colleges) for state, colleges in sorted(by_state.items())},
    })
    print(f"Saved {sum(map(len, by_state.values()))} colleges in {len(by_state)} states to data/")


if __name__ == "__main__":
    main()
