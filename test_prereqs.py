"""Run: python3 -c "import test_prereqs as t; t.test_parse(); t.test_check(); t.test_real_course()" """
import json
import os

from prereqs import check, parse


def test_parse():
    assert parse("COMP-2540 and COMP-2560 or COMP-2650") == ([["COMP-2540"], ["COMP-2560", "COMP-2650"]], [])
    assert parse("COMP-2120, COMP-2540, COMP-2560, and COMP-2650 or COMP-2660") == (
        [["COMP-2120"], ["COMP-2540"], ["COMP-2560"], ["COMP-2650", "COMP-2660"]], [])
    reqs, notes = parse("COMP-1000 and COMP-1410. Restricted to Computer Science students")
    assert reqs == [["COMP-1000"], ["COMP-1410"]] and notes == ["Restricted to Computer Science students"]
    assert parse(None) == ([], [])


def test_check():
    c = {"prereq": "COMP-2540 and COMP-2560 or COMP-2650"}
    assert check(c, {"COMP-2560"}) == ("no", [["COMP-2540"]], [])
    assert check(c, {"COMP-2540", "COMP-2650"}) == ("yes", [], [])
    assert check({"prereq": "MATH-1250 and permission of the instructor"}, {"MATH-1250"})[0] == "check"
    assert check({"prereq": None}, set())[0] == "yes"


def test_real_course():
    if not os.path.exists("courses.json"):
        return
    courses = {c["code"]: c for c in json.load(open("courses.json"))}
    passed = {"COMP-1000", "COMP-1410", "COMP-2120", "COMP-2560", "COMP-2650"}  # you, before COMP-2540
    assert check(courses["COMP-3150"], passed)[0] == "no"
    assert check(courses["COMP-3150"], passed | {"COMP-2540"})[0] == "yes"
