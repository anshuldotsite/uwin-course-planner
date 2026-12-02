import json

courses = {c["code"]: c for c in json.load(open("courses.json"))}


def test_known_courses():
    assert courses["COMP-3150"]["title"] == "Database Management Systems"
    assert courses["COMP-3150"]["prereq_codes"] == ["COMP-2540", "COMP-2560", "COMP-2650"]
    assert set(courses["COMP-3300"]["prereq_codes"]) == {
        "COMP-2120", "COMP-2540", "COMP-2560", "COMP-2650", "COMP-2660"}


def test_coverage():
    comp = [c for c in courses.values() if c["code"].startswith("COMP-")]
    assert len(comp) >= 60
    assert all(c["title"] for c in comp)
