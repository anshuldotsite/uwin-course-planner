"""Run: python3 -c "import test_programs as t; t.test_general(); t.test_bit(); t.test_rules(); t.test_codes_exist()" """
import json

DATA = json.load(open("programs.json"))
P = {p["name"]: p for p in DATA["programs"]}
KNOWN = {c["code"] for c in json.load(open("courses.json"))}


def groups(program, label):
    item = next(i for i in P[program]["items"] if i["label"] == label)
    return [g if len(g) > 1 else g[0] for g in item["required"]]


def test_general():
    name = "Bachelor of Computer Science (General)"
    assert P[name]["total"] == 30 and len(P[name]["items"]) == 4
    assert ["COMP-3340", "COMP-3670"] in groups(name, "a") and "COMP-3150" in groups(name, "a")
    assert groups(name, "b") == [["MATH-1250", "MATH-1260"], ["MATH-1720", "MATH-1760"], "STAT-2910"]


def test_bit():
    name = "Honours Bachelor of Information Technology (BIT)"
    a = groups(name, "a")
    assert P[name]["total"] == 40 and "COMP-2087" in a and "COMP-2097" in a  # the calendar forgot a comma between them
    assert groups(name, "c") == ["ECON-1100", "STAT-2910"]                    # the calendar wrote "STA 2910"


def test_rules():
    se = next(p for p in DATA["programs"] if "Software Engineering" in p["name"])
    c = next(i for i in se["items"] if i["label"] == "c")
    assert c["required"] == [] and "one from each category" in c["rule"]      # listed courses are choices, not requirements


def test_codes_exist():
    for p in DATA["programs"]:
        for i in p["items"]:
            for g in i["required"]:
                assert all(code in KNOWN for code in g), (p["name"], g)
