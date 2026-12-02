"""Checks whether you can take a course, from the prerequisite text in courses.json.

The calendar writes things like "COMP-2120, COMP-2540, COMP-2560, and COMP-2650 or COMP-2660".
Rule used here: commas and "and" separate requirements, "or" picks between courses inside one requirement
(so that example needs 2120, 2540, 2560 and one of 2650 or 2660).
shortcut: any text that is not a course code (grades, permission, program restrictions) is returned as a note
for a human to check, never guessed. Upgrade if a rule needs a minimum grade.
"""
import re

CODE = re.compile(r"\b[A-Z]{3,4}-\d{4}[A-Z]?\b")
SPLIT = re.compile(r"\s*(?:,\s*and\b|,|;|\band\b)\s*")


def parse(prereq):
    """Returns (requirements, notes). Each requirement is a list of course codes where one is enough."""
    reqs, notes = [], []
    for part in SPLIT.split(prereq or ""):
        codes = CODE.findall(part)
        rest = re.sub(r"\bor\b|[.()\s]+", " ", CODE.sub("", part)).strip()
        if codes:
            reqs.append(codes)
        if rest:
            notes.append(rest)
    return reqs, notes


def check(course, done):
    """course: a courses.json entry. done: set of passed course codes.
    Returns ('yes' | 'no' | 'check', missing requirements, notes to check by hand)."""
    reqs, notes = parse(course.get("prereq"))
    missing = [r for r in reqs if not set(r) & done]
    if missing:
        return "no", missing, notes
    return ("check" if notes else "yes"), [], notes
