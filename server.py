"""Local planner server. The Python API. Run: python3 server.py   (the Next.js page, `yarn dev`, forwards /api to it)
Needs courses.json and sections_*.json made by parse_calendar.py and parse_timetable.py.
shortcut: standard library server for one user on this machine, put a real web framework in front before hosting it.
"""
import glob
import json
import socket
import re
import sys
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from prereqs import check
from schedule import parse_block, timetables

HERE = Path(__file__).resolve().parent
TERMS = {}
for f in sorted(glob.glob(str(HERE / "sections_*.json"))):
    data = json.load(open(f))
    TERMS[data["term"]] = data
COURSES = {c["code"]: c for c in json.load(open(HERE / "courses.json"))}
PROGRAMS = json.load(open(HERE / "programs.json")) if (HERE / "programs.json").exists() else {"programs": [], "skipped": []}
CODE = re.compile(r"[A-Z]{3,4}-\d{4}[A-Z]?")
def first_day(term):
    return min((m["start_date"] for s in TERMS[term]["sections"] for m in s["meetings"]), default="")


# the upcoming term first, then the rest with the most recent first
_today = date.today().isoformat()
ORDER = (sorted((t for t in TERMS if first_day(t) >= _today), key=first_day)
         + sorted((t for t in TERMS if first_day(t) < _today), key=first_day, reverse=True))
FIELDS = ("course", "title", "type", "section", "full", "meetings")
AREAS = ["Business", "Arts and Social Sciences", "Languages", "Computer Science", "Science and Math", "Engineering",
         "Education", "Human Kinetics", "Nursing"]


def area(sec):
    """The page's study areas, from the faculty and department headings in the timetable PDF."""
    f, d = sec.get("faculty") or "", sec.get("department") or ""
    if f == "Odette School of Business":
        return "Business"
    if d == "Languages, Literature, Culture":
        return "Languages"
    if d == "Computer Science":
        return "Computer Science"
    if d == "Economics":  # the PDF files it under Science, students look for it with the social sciences
        return "Arts and Social Sciences"
    if f == "Faculty of Science":
        return "Science and Math"
    if f == "Arts, Humanities, Soc Science":
        return "Arts and Social Sciences"
    return f.replace("Faculty of ", "") or "Other"


def course_info(term):
    out = {}
    for sec in term["sections"]:
        out.setdefault(sec["course"], {"area": area(sec), "dept": sec.get("department"), "subject": sec["course"].split("-")[0]})
    return out


SUBJECT_AREA = {}  # subject code -> area, learned from every term so passed courses from other terms still get one
for _t in TERMS.values():
    for _c, _i in course_info(_t).items():
        SUBJECT_AREA.setdefault(_i["subject"], _i["area"])



def codes(items):
    """Course codes found in the text, in order, without repeats. Anything else typed is ignored."""
    return list(dict.fromkeys(CODE.findall(" ".join(items).upper())))


def plan(body):
    term = TERMS[body["term"]]
    courses = codes([body["courses"]])
    assert 0 < len(courses) <= 8, "pick between 1 and 8 courses"
    blocks = [parse_block(b) for b in body.get("blocks", [])[:10] if b.strip()]
    warnings = []
    for c in courses:
        mine = [s for s in term["sections"] if s["course"] == c]
        if not mine:
            warnings.append(f"{c} is not offered in {term['term']}.")
        elif any("problem" in s for s in mine):
            warnings.append(f"Some {c} sections could not be read, so options may be missing.")
    found = timetables(term["sections"], courses, blocks, bool(body.get("full")), min(int(body.get("limit", 8)), 20))
    return {"warnings": warnings, "options": [[{k: s[k] for k in FIELDS} for s in t] for t in found]}


def eligible(body):
    term = TERMS[body["term"]]
    done = set(codes([body["done"]]))
    info = course_info(term)
    titles = {}
    for s in term["sections"]:
        titles.setdefault(s["course"], s["title"])
    out = []
    for code in sorted(titles):
        if code in done:
            continue
        course = COURSES.get(code)
        status, missing, notes = check(course, done) if course else ("check", [], ["not found in the calendar"])
        out.append({"code": code, **{k: info[code][k] for k in ("area", "subject")},
                    "title": course["title"] if course else titles[code],
                    "status": status, "missing": missing, "notes": notes})
    return {"courses": out}


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/api/terms":
            return self.reply(200, [{"term": t, "as_of": TERMS[t]["as_of"], "upcoming": first_day(t) >= _today} for t in ORDER])
        if url.path == "/api/programs":
            return self.reply(200, PROGRAMS)
        if url.path == "/api/courses":
            term = TERMS.get(parse_qs(url.query).get("term", [""])[0])
            if not term:
                return self.reply(400, {"error": "unknown term"})
            title = lambda code, fallback: COURSES[code]["title"] if code in COURSES else fallback
            info = course_info(term)
            offered = [{"code": c, "title": title(c, ""), **i} for c, i in sorted(info.items())]
            for o in offered:
                o["title"] = o["title"] or next(s["title"] for s in term["sections"] if s["course"] == o["code"])
            everything = [{"code": c, "title": v["title"], "subject": c.split("-")[0],
                           "area": SUBJECT_AREA.get(c.split("-")[0], "Other")} for c, v in sorted(COURSES.items())]
            return self.reply(200, {"areas": [a for a in AREAS if any(o["area"] == a for o in offered)]
                                    + sorted({o["area"] for o in offered} - set(AREAS)),
                                    "offered": offered, "all": everything})
        self.reply(404, {"error": "not found"})

    def do_POST(self):
        route = {"/api/plan": plan, "/api/eligible": eligible}.get(self.path)
        if not route:
            return self.reply(404, {"error": "not found"})
        try:
            n = int(self.headers.get("Content-Length", 0))
            assert n < 20000, "request too large"
            self.reply(200, route(json.loads(self.rfile.read(n))))
        except (KeyError, ValueError, TypeError, AssertionError) as e:  # bad input from the page
            self.reply(400, {"error": f"bad request: {e}"})


if __name__ == "__main__":
    # python3 server.py [port] [--lan]   Nothing is stored on the server.
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    port, lan = int(args[0]) if args else 8765, "--lan" in sys.argv
    print(f"http://127.0.0.1:{port}  terms: {', '.join(TERMS)}")
    if lan:
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            probe.connect(("10.255.255.255", 1))  # picks the Wi-Fi address, sends nothing
            print(f"API on your Wi-Fi: http://{probe.getsockname()[0]}:{port}")
        finally:
            probe.close()
    HTTPServer(("0.0.0.0" if lan else "127.0.0.1", port), Handler).serve_forever()
