"""Spot checks against values read by hand from the registrar PDFs. Run after parse_timetable.py on all three terms:
python3 -c "import test_timetable as t; t.test_known_sections(); t.test_readable_share()"
"""
import glob
import json

TERMS = {json.load(open(f))["term"]: json.load(open(f))["sections"] for f in glob.glob("sections_*.json")}


def find(term, course, section):
    return next(s for s in TERMS[term] if s["course"] == course and s["section"] == section)


def meeting(s):
    m = s["meetings"][0]
    return m["days"], m["start"], m["stop"]


def test_known_sections():
    assert meeting(find("Winter 2027", "COMP-3150", "1")) == (["T", "TH"], "11:30", "12:50")
    assert meeting(find("Winter 2027", "COMP-2540", "1")) == (["T", "TH"], "13:00", "14:20")
    assert meeting(find("Fall 2026", "COMP-2540", "1")) == (["T", "TH"], "16:00", "17:20")
    assert meeting(find("Inter/Summer 2026", "COMP-3300", "1")) == (["M", "W"], "11:30", "12:50")


def test_readable_share():
    for term, secs in TERMS.items():
        ok = sum("problem" not in s for s in secs)
        assert ok / len(secs) > 0.9, f"{term}: only {ok}/{len(secs)} readable"
