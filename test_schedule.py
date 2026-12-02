"""Run: python3 -c "import test_schedule as t; t.test_clash(); t.test_search(); t.test_real_schedule()" """
import json
import os

from schedule import clash, parse_block, timetables


def mt(days, start, stop, sd="2027-01-04", ed="2027-04-05"):
    return {"days": days, "start": start, "stop": stop, "start_date": sd, "end_date": ed}


def sec(course, kind, number, *meetings, full=False):
    return {"course": course, "type": kind, "section": number, "full": full, "meetings": list(meetings)}


def test_clash():
    assert clash(mt(["T", "TH"], "10:00", "11:20"), mt(["TH"], "11:00", "12:00"))
    assert not clash(mt(["M"], "10:00", "11:20"), mt(["M"], "11:20", "12:40"))  # back to back
    assert not clash(mt(["M"], "10:00", "11:20"), mt(["T"], "10:00", "11:20"))  # different day
    assert not clash(mt(["M"], "10:00", "11:20", "2027-01-04", "2027-02-10"),
                     mt(["M"], "10:00", "11:20", "2027-02-15", "2027-04-05"))  # half term courses


def test_search():
    secs = [sec("A-1000", "LEC", "1", mt(["M"], "10:00", "11:20")),
            sec("B-1000", "LEC", "1", mt(["M"], "10:30", "11:50")),   # clashes with A
            sec("B-1000", "LEC", "2", mt(["T"], "10:30", "11:50")),
            sec("B-1000", "LAB", "51", mt(["M"], "10:00", "11:00")),   # clashes with A too
            sec("B-1000", "LAB", "52", mt(["W"], "10:00", "11:00"), full=True),
            sec("C-1000", "LEC", "91")]                                # online, never clashes
    assert timetables(secs, ["A-1000", "B-1000"], allow_full=False) == []    # only lab 52 is free but it is full
    found = timetables(secs, ["A-1000", "B-1000", "C-1000"], allow_full=True)
    assert len(found) == 1 and {s["section"] for s in found[0]} == {"1", "2", "52", "91"}
    # a busy time on Tuesday removes lecture 2, leaving lecture 1 with lab 52
    only = timetables(secs, ["B-1000"], [parse_block("T 10:00-12:00")], allow_full=True)
    assert [{x["section"] for x in t} for t in only] == [{"1", "52"}]


def test_real_schedule():
    """Your registered Winter 2027 courses must come out as a possible timetable."""
    path = "sections_winter_2027.json"
    if not os.path.exists(path):
        return
    secs = json.load(open(path))["sections"]
    mine = ["COMP-2097", "COMP-2540", "ENGL-1010", "MATH-1720", "MSCI-1000"]
    assert timetables(secs, mine, allow_full=True, limit=1), "registered courses should not clash"
