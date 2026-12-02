"""Reads a UWindsor registrar timetable PDF into sections with meeting times.

Run: python3 parse_timetable.py winter_2027_ugrd_timetable.pdf   (writes sections_<term>.json)
Needs poppler's `pdftotext`. Uses word coordinates, because Summer and Fall wrap times across lines.
Anything it cannot read with confidence is kept with a `problem` note instead of guessed.
"""
import json
import re
import subprocess
import sys

WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="[\d.]+" yMax="[\d.]+">(.*?)</word>')
DAY = re.compile(r"TH|SA|SU|M|T|W|F")
CODE = re.compile(r"^[A-Z]{3,4}-\d{4}[A-Z]?$")
FACULTIES = {"Odette School of Business", "Arts, Humanities, Soc Science"}  # headings that start a faculty
TIME = re.compile(r"^\d\d:\d\d$")


def to24(hhmm, ampm):
    h, m = map(int, hhmm.split(":"))
    return f"{h % 12 + (12 if ampm == 'PM' else 0):02d}:{m:02d}"


def lines_of(words):
    """Words (x, y, text) sorted into reading order."""
    return sorted(words, key=lambda w: (round(w[1]), w[0]))


def parse_page(words, ctx):
    """Returns (sections, ctx) for one page. ctx carries the current course, faculty and department across pages."""
    course = ctx["course"]
    hdr = {t: (x, y) for x, y, t in words if t in ("Credits", "Act", "Days", "Stop", "End", "Instruction", "Bldg/Room",
                                                    "Professor")}
    if "Credits" not in hdr:
        return [], ctx
    hy = hdr["Credits"][1]
    starts = sorted(x for x, y, t in words if t == "Start" and abs(y - hy) < 2)
    heads = [(x, y) for x, y, t in words if x < 100 and CODE.match(t)]
    # columns: first, credits, act, days, start time, stop time, start date, end date, then whichever of
    # mode, room, professor this term's header has (Summer and Fall differ from Winter)
    extra = sorted((hdr[n][0], n) for n in ("Instruction", "Bldg/Room", "Professor") if n in hdr)
    xs = [0, hdr["Credits"][0], hdr["Act"][0], hdr["Days"][0], starts[0], hdr["Stop"][0], starts[1],
          hdr["End"][0]] + [x for x, _ in extra]
    # data sits up to ~8pt left of its header, so cut just left of each header (first column holds the section number)
    edges = [-1, xs[1] - 20] + [x - 9 for x in xs[2:]]

    def col(x):
        return max(i for i, e in enumerate(edges) if x >= e)

    head_ys = [y for _, y in heads]
    body = [w for w in words if w[1] > hy + 5 and not any(abs(w[1] - hy2) < 3 for hy2 in head_ys)]
    # drop category and note lines: their first word sits in the first column but is not "Section"
    note_ys = [w[1] for w in body if w[0] < 80 and w[2] != "Section"]
    # faculty and department headings are the short note lines, read in order down the page
    pending = []
    for y in sorted(set(round(v) for v in note_ys)):
        text = " ".join(t for x, yy, t in sorted(body) if abs(yy - y) < 3).strip()
        if len(text) < 60 and "." not in text and "(-)" not in text:  # "(-)" marks placeholder course rows like PSYC- 2XXX
            pending.append((y, text))
    body = [w for w in body if not any(abs(w[1] - y) < 3 for y in note_ys)]
    anchors = sorted(w[1] for w in body if w[0] < 100 and w[2] == "Section")  # labs have no credits, so anchor on the label
    bands = {y: [] for y in anchors}
    # Winter top-aligns wrapped lines under the Section line; Summer and Fall centre them on it
    top = sum(any(col(x) == 6 and re.match(r"^\d{4}-$", t) and abs(y - a) < 2 for x, y, t in body) for a in anchors) > len(anchors) / 2
    for w in body:
        near = (max((a for a in anchors if a <= w[1] + 2), default=None) if top
                else min(anchors, key=lambda a: abs(a - w[1]), default=None))
        if near is None or abs(near - w[1]) > 40:
            continue
        if col(w[0]) == 0 and abs(near - w[1]) > 3:
            continue  # category titles and notes in the first column
        bands[near].append(w)

    out = []
    for ay in anchors:
        while pending and pending[0][0] < ay:
            text = pending.pop(0)[1]
            if text.startswith("Faculty of") or text in FACULTIES:
                ctx["faculty"], ctx["department"] = text, None
            else:
                ctx["department"] = text
        mine = bands[ay]
        cols = {i: [w for w in lines_of(mine) if col(w[0]) == i] for i in range(8 + len(extra))}
        label = [w[2] for w in cols[0]]
        heading = [(y, t) for (x, y), t in zip(heads, [t for x, y, t in words if x < 100 and CODE.match(t)]) if y < ay]
        if heading:
            course = max(heading)[1]
        title = " ".join(t for x, y, t in lines_of(words)
                         if x > 100 and heading and abs(y - max(heading)[0]) < 3 and t != "(-)")
        sec = {"course": course, "faculty": ctx["faculty"], "department": ctx["department"], "title": title, "section": label[1] if len(label) > 1 else None,
               "full": "Full" in label, "credits": float(cols[1][0][2]) if cols[1] else None, "type": cols[2][0][2] if cols[2] else None,
               "mode": " ".join(t for _, _, t in cols[8 + [n for _, n in extra].index("Instruction")])
               if "Instruction" in hdr else None}
        for k, name in enumerate(n for _, n in extra):
            if name != "Instruction":
                sec[name.split("/")[-1].lower()] = " ".join(t for _, _, t in cols[8 + k])
        # meetings: one start time per meeting, stop times and dates paired in order
        start_toks = [t for _, _, t in cols[4]]
        stop_toks = [t for _, _, t in cols[5]]
        date_toks = [t for _, _, t in cols[6]], [t for _, _, t in cols[7]]
        begin = [(a, b) for a, b in zip(start_toks, start_toks[1:]) if TIME.match(a) and b in ("AM", "PM")]
        end = [(a, b) for a, b in zip(stop_toks, stop_toks[1:]) if TIME.match(a) and b in ("AM", "PM")]
        dates = []
        for toks in date_toks:
            joined = re.findall(r"\d{4}-\d\d-\d\d", "".join(toks))
            dates.append(joined)
        days = [t for _, _, t in cols[3]]
        n = len(begin)
        problem = None
        if len(end) != n or any(len(d) != max(n, 1) for d in dates):
            problem = f"{n} start times, {len(end)} stop times, dates {[len(d) for d in dates]}"
        elif n > 1 and len(days) != n:
            problem = f"{n} meetings but {len(days)} day groups"
        meetings = []
        if not problem:
            for i in range(n):
                d = "".join(days) if n == 1 else days[i]
                assert re.fullmatch(r"(?:TH|SA|SU|M|T|W|F)*", d), f"odd days {d!r}"
                meetings.append({"days": DAY.findall(d), "start": to24(*begin[i]), "stop": to24(*end[i]),
                                 "start_date": dates[0][i], "end_date": dates[1][i]})
        sec["meetings"] = meetings
        if problem:
            sec["problem"] = problem
        out.append(sec)
    ctx["course"] = course
    return out, ctx


def parse(pdf):
    xml = subprocess.run(["pdftotext", "-bbox", pdf, "-"], capture_output=True, text=True, check=True).stdout
    first = subprocess.run(["pdftotext", "-l", "1", "-layout", pdf, "-"], capture_output=True, text=True,
                           check=True).stdout
    term = re.search(r"^(.+?) Course Offerings", first, re.M).group(1).strip()
    as_of = re.search(r"(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day, (\w+ \d+, \d{4})", first).group(1)
    sections, ctx = [], {"course": None, "faculty": None, "department": None}
    for page in xml.split("<page ")[1:]:
        words = [(float(x), float(y), t.replace("&amp;", "&")) for x, y, t in WORD.findall(page)]
        got, ctx = parse_page(words, ctx)
        sections += got
    for s in sections:
        for m in s["meetings"]:
            assert m["start"] < m["stop"], f"{s['course']} {s['section']}: stop before start"
    return {"term": term, "as_of": as_of, "sections": sections}


if __name__ == "__main__":
    data = parse(sys.argv[1])
    secs = data["sections"]
    name = re.sub(r"\W+", "_", data["term"]).lower()
    json.dump(data, open(f"sections_{name}.json", "w"), indent=1)
    bad = [s for s in secs if "problem" in s]
    print(f'{data["term"]} (as of {data["as_of"]}): {len(secs)} sections, {len(bad)} unreadable')
    for s in bad[:5]:
        print("  ", s["course"], s["section"], s["problem"])
