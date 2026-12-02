"""Reads the Computer Science degree requirements from the calendar text into programs.json.

Run: python3 parse_programs.py calendar.txt        (needs courses.json from parse_calendar.py)
Program names come from the calendar's contents list, so a program that is renamed or added shows up without code changes.
Each program is a list of lettered requirements. Explicit course codes become required courses (an "or" makes one
requirement with several choices). Anything that is a rule, like "two courses from Arts", stays as text for a human to tick.
shortcut: only the Computer Science section is read. Other faculties list requirements in more formats, upgrade per faculty.
"""
import json
import re
import sys

CODE = re.compile(r"\b[A-Z]{3,4}-\d{4}[A-Z]?\b")
SPLIT = re.compile(r"\s*(?:,\s*and\b|,|;|\band\b)\s*")
RULE = re.compile(r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve) (?:of|from)\b|\bfrom each\b|\bat least\b|\bany of\b"
                  r"|\bto be determined\b|\bany area\b", re.I)
END = re.compile(r"Recommended (?:Course|Program) Sequence|Suggested Program Sequence|The major average|Courses used to calculate|"
                 r"Courses in categories|Students in the Co-op|Taking ACCT|\*+\s*The following|\bNote:|\*Specializations|"
                 r"Admission [Rr]equirements|It is recommended|Honours Bachelor|Bachelor of|Courses used")


def toc_names(lines):
    """Program names from the contents list under COMPUTER SCIENCE, joining wrapped lines."""
    start = next(i for i, l in enumerate(lines) if re.match(r"^COMPUTER SCIENCE\.{3,}", l))
    names, cur = [], ""
    for line in lines[start + 1:]:
        s = line.strip()
        if not s:
            continue
        cur = f"{cur} {s}".strip()
        if re.search(r"\.{3,}\s*\d*\s*$", s):
            name = re.sub(r"\s*\.{3,}.*$", "", cur).strip()
            cur = ""
            if re.match(r"(?:Bachelor|Honours|Other Combined)", name):
                names.append(name)
            if name.startswith("Minor in Computer Science"):
                break
    return names


def fix_code(code, known):
    """STA-2910 -> STAT-2910 and COM-3067 -> COMP-3067 when exactly one real course matches."""
    if code in known:
        return code
    prefix, num = code.split("-")
    hits = [c for c in known if c.endswith("-" + num) and c.startswith(prefix)]
    return hits[0] if len(hits) == 1 else code


def parse_item(text, known):
    text = re.sub(r"\b([A-Z]{3,4})[-\s]+(\d{4}[A-Z]?)\b", r"\1-\2", text)  # "COMP- 3057" and "STA 2910"
    text = re.sub(r"^[A-Z][A-Za-z/&-]*(?: [A-Za-z/&-]+){0,2}:\s+", "", text.strip())  # a short label like "Computer Science:"
    text = re.sub(r"[,;]?\s*(?:but\s+)?\(?excluding\b[^;.]*[.;)]?", " ", text)
    required_part, _, rule = re.split(r"([;,]?\s*\bplus\b\s*)", text, maxsplit=1) if re.search(r"\bplus\b", text) else (text, "", "")
    is_rule = not CODE.search(required_part) or bool(RULE.search(required_part))
    groups, notes = [], []
    if not is_rule:
        for part in SPLIT.split(required_part):
            codes = [fix_code(c, known) for c in CODE.findall(part)]
            left = re.sub(r"\bor\b|[()\s;*]+|\.(?=\s|$)", " ", CODE.sub("", part)).strip()
            if codes:
                groups += [codes] if len(codes) > 1 and re.search(r"\bor\b", part) else [[c] for c in codes]
            if left:
                notes.append(left)
    return {"required": groups, "rule": " ".join((text if is_rule else rule).split()) or None, "notes": notes,
            "options": [fix_code(c, known) for c in CODE.findall(text)] if is_rule else []}


def parse_program(name, body, pos, known):
    m = re.search(r"Degree [Rr]equirements:?\s*Total [Cc]ourses:?\s*(.*?)\s*(?=\(a\)\s)", body[pos:pos + 1500])
    if not m:
        return None
    start = pos + m.end()
    letters, marks = "abcdefghij", []
    for ch in letters:
        prev = marks[-1][2] if marks else start
        hit = re.compile(rf"\({ch}\)\s").search(body, prev)
        if not hit or hit.start() - prev > 2500 or (marks and END.search(body[prev:hit.start()])):
            break  # no next lettered item, or this program's requirements ended first
        marks.append((ch, hit.start(), hit.end()))
    if not marks:
        return None
    items = []
    for k, (ch, _, end) in enumerate(marks):
        stop = marks[k + 1][1] if k + 1 < len(marks) else min(end + 1500, len(body))
        chunk = body[end:stop]
        cut = END.search(chunk)
        chunk = chunk[:cut.start()] if cut else chunk
        items.append({"label": ch, "text": " ".join(chunk.split()), **parse_item(chunk, known)})
    return {"name": name, "total": total_number(m.group(1)), "items": items}


WORDS = {"twenty": 20, "thirty": 30, "forty": 40}


def total_number(text):
    """'forty.' -> 40, '16 University Graduates...' -> 16, '22 or more ...' -> 22."""
    word = re.match(r"[A-Za-z]+|\d+", text.strip())
    word = word.group(0).lower() if word else ""
    return int(word) if word.isdigit() else WORDS.get(word)


def parse(lines, known):
    clean = [l for l in lines if not re.search(r"Undergraduate Calendar\s+\d+\s*$", l)]
    body = " ".join(" ".join(clean).split())
    names = toc_names(lines)
    norms = [" ".join(n.split()) for n in names]
    programs, skipped = [], []
    for name, norm in zip(names, norms):
        found = []
        for hit in re.finditer(re.escape(norm), body):
            if any(o != norm and o.startswith(norm) and body.startswith(o, hit.start()) for o in norms):
                continue  # this is the start of a longer program name, like a BIT pathway
            if "Degree Completion" not in norm and body[hit.end(): hit.end() + 25].lstrip().startswith("Degree Completion"):
                continue  # the shorter BIT heading inside a pathway heading
            window = body[hit.end(): hit.end() + 4000]
            d = re.search(r"Degree [Rr]equirements:?\s*Total", window)
            if not d:
                continue
            # a heading of another program before the requirements means this one is only a "see other section" stub
            if any(o != norm and not norm.startswith(o) and o in window[:d.start()] for o in norms):
                continue
            found.append((d.start(), hit.end() + d.start()))
        # the first heading with the requirements right below it; programs with long admission text come later in the list
        near = [f for f in found if f[0] <= 700]
        best = near[0] if near else min(found, default=None)
        prog = parse_program(name, body, best[1], known) if best else None
        programs.append(prog) if prog else skipped.append(name)
    return programs, skipped


if __name__ == "__main__":
    known = {c["code"] for c in json.load(open("courses.json"))}
    programs, skipped = parse(open(sys.argv[1], encoding="utf-8").read().splitlines(), known)
    json.dump({"programs": programs, "skipped": skipped}, open("programs.json", "w"), indent=1)
    print(len(programs), "programs; no checklist for:", skipped)
    for p in programs:
        req = sum(len(i["required"]) for i in p["items"])
        print(f'  {p["name"][:80]:80} total {str(p["total"]):4} items {len(p["items"])} required courses {req}')
