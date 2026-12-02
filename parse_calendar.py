"""Turns the UWindsor undergraduate calendar text into courses.json.

Run: pdftotext -layout calendar.pdf calendar.txt && python3 parse_calendar.py calendar.txt
Each course description starts with `SUBJ-####. Title` and may contain `(Prerequisite: ...)`.
The same code also appears in program tables, so the entry with a real description wins.
"""
import json
import re
import sys

HEADING = re.compile(r"^([A-Z]{3,4})-(\d{4}[A-Z]?)\.\s+(\S.*)$")
LOOSE = re.compile(r"^([A-Z]{3,4})-(\d{4}[A-Z]?)\.?\s+(\S.*)$")  # a few courses, like COMP-3250, have no period after the code
CODE = re.compile(r"\b[A-Z]{3,4}-\d{4}[A-Z]?\b")


def clause(label, text):
    """Text after `(Label:` up to the closing `.)` or `)`, or None."""
    m = re.search(rf"\({label}s?:\s*(.+?)\.?\)(?=\s|$)", text)
    return m.group(1).strip() if m else None


def parse(lines, heading=HEADING):
    courses = {}
    i = 0
    while i < len(lines):
        m = heading.match(lines[i])
        if not m:
            i += 1
            continue
        j = i + 1
        while j < len(lines) and not heading.match(lines[j]) and j - i < 14:
            j += 1
        body = " ".join(" ".join(lines[i + 1 : j]).split())
        code = f"{m[1]}-{m[2]}"
        prior = courses.get(code)
        if prior and prior["prereq"] and not clause("Prerequisite", body):
            i = j
            continue  # a later mention of the course (a table row, a cross-listing) must not erase a real prerequisite
        if len(body) > 60 or code not in courses:  # real descriptions are long; table rows are not
            courses[code] = {
                "code": code,
                "title": m[3].strip(),
                "prereq": clause("Prerequisite", body),
                "antireq": clause("Antirequisite", body),
            }
            courses[code]["prereq_codes"] = CODE.findall(courses[code]["prereq"] or "")
        i = j
    return courses


if __name__ == "__main__":
    lines = open(sys.argv[1], encoding="utf-8").read().splitlines()
    courses = parse(lines)
    for code, c in parse(lines, LOOSE).items():  # courses written without a period are added, never allowed to change the rest
        courses.setdefault(code, c)
    json.dump(sorted(courses.values(), key=lambda c: c["code"]), open("courses.json", "w"), indent=1)
    print(len(courses), "courses,", sum(1 for c in courses.values() if c["prereq"]), "with prerequisites")
