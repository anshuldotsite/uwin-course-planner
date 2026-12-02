"""Finds conflict-free timetables from a sections_<term>.json made by parse_timetable.py.

Run: python3 schedule.py sections_winter_2027.json COMP-2540 MATH-1720 ENGL-1010 --block "MTWTHF 18:00-22:00"
You get one section of every type (lecture, lab, tutorial) per course, with no two meetings overlapping.
shortcut: any lab can pair with any lecture of the course, the PDF does not say which go together.
Check with the registrar's rules before registering, upgrade if linked sections matter.
"""
import argparse
import itertools
import json
import re

from parse_timetable import DAY

FOREVER = {"start_date": "0000-01-01", "end_date": "9999-12-31"}


def clash(a, b):
    """Two meetings clash if they share a day, overlap in time and their date ranges overlap.
    Back to back (one stops when the other starts) is not a clash."""
    return bool(set(a["days"]) & set(b["days"]) and a["start"] < b["stop"] and b["start"] < a["stop"]
                and a["start_date"] <= b["end_date"] and b["start_date"] <= a["end_date"])


def options(sections, course, allow_full):
    """Every way to take the course: one section per type, with no clash inside the choice."""
    mine = [s for s in sections if s["course"] == course and "problem" not in s and (allow_full or not s["full"])]
    by_type = {}
    for s in mine:
        by_type.setdefault(s["type"], []).append(s)
    choices = itertools.product(*by_type.values()) if by_type else []
    return [c for c in choices
            if not any(clash(a, b) for x, y in itertools.combinations(c, 2) for a in x["meetings"] for b in y["meetings"])]


def timetables(sections, courses, blocked=(), allow_full=False, limit=20):
    opts = {c: options(sections, c, allow_full) for c in courses}
    order = sorted(courses, key=lambda c: len(opts[c]))  # fewest options first, so dead ends fail early
    found = []

    def go(i, picked, taken):
        if len(found) >= limit:
            return
        if i == len(order):
            found.append(picked)
            return
        for choice in opts[order[i]]:
            ms = [m for s in choice for m in s["meetings"]]
            if not any(clash(m, t) for m in ms for t in taken):
                go(i + 1, picked + list(choice), taken + ms)

    go(0, [], list(blocked))
    return found


def parse_block(text):
    """'MTWTH 18:00-22:00' -> a meeting that is busy every week of the term."""
    m = re.fullmatch(r"((?:TH|SA|SU|M|T|W|F)+)\s+(\d\d:\d\d)-(\d\d:\d\d)", text.strip())
    if not m or m[2] >= m[3]:
        raise ValueError(f"busy time must look like 'MTWTH 18:00-22:00', got {text!r}")
    return {"days": DAY.findall(m[1]), "start": m[2], "stop": m[3], **FOREVER}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("sections")
    ap.add_argument("courses", nargs="+")
    ap.add_argument("--block", action="append", default=[], help='busy time, e.g. "MTWTHF 18:00-22:00"')
    ap.add_argument("--full", action="store_true", help="include sections marked Full")
    ap.add_argument("--limit", type=int, default=5)
    a = ap.parse_args()
    data = json.load(open(a.sections))
    secs = data["sections"]
    print(f'{data["term"]}, timetable as of {data["as_of"]}')
    for c in a.courses:
        total = [s for s in secs if s["course"] == c]
        if not total:
            print(f"  {c}: not offered this term")
        elif any("problem" in s for s in total):
            print(f"  note: some {c} sections could not be read, so options may be missing")
    result = timetables(secs, a.courses, [parse_block(b) for b in a.block], a.full, a.limit)
    if not result:
        print("No conflict-free timetable. Try fewer courses, fewer blocked times or --full.")
    for n, t in enumerate(result, 1):
        print(f"\nOption {n}")
        for s in sorted(t, key=lambda s: s["course"]):
            when = "; ".join(f'{"".join(m["days"])} {m["start"]}-{m["stop"]}' for m in s["meetings"]) or "online, no set time"
            print(f'  {s["course"]} {s["type"]} {s["section"]:>3}  {when}')
