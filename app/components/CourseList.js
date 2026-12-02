import { useRef, useState } from "react";
import { AddButton, MAX_COURSES, WhyNot } from "../lib";

const PAGE = 60;

export default function CourseList({ data, elig, passed, chosen, onToggle }) {
  const [query, setQuery] = useState("");
  const [area, setArea] = useState("All");
  const [subject, setSubject] = useState("All");
  const [onlyOpen, setOnlyOpen] = useState(true);
  const [shown, setShown] = useState(PAGE);
  const list = useRef(null);

  // a new search or filter starts at the top of the list
  const change = (setter) => (value) => { setter(value); setShown(PAGE); if (list.current) list.current.scrollTop = 0; };

  const q = query.trim().toLowerCase();
  const filtering = elig && onlyOpen;
  const courses = data.offered.filter((c) =>
    (area === "All" || c.area === area) &&
    (subject === "All" || c.subject === subject) &&
    (!q || `${c.code} ${c.title}`.toLowerCase().includes(q)) &&
    (!filtering || (!passed.includes(c.code) && elig[c.code]?.status !== "no")));

  // subjects in the chosen area, grouped by department when the timetable names one
  const groups = {};
  data.offered.filter((c) => area === "All" || c.area === area)
    .forEach((c) => { (groups[c.dept || c.area] ||= new Set()).add(c.subject); });

  const active = (area !== "All") + (subject !== "All");

  return (
    <>
      <input type="search" value={query} placeholder="Search courses by code or name" aria-label="Search courses" autoComplete="off"
        onChange={(e) => change(setQuery)(e.target.value)} />
      <details style={{ marginTop: 12 }}>
        <summary><span>Filters <span className="muted">{active > 0 && `(${active} on)`}</span></span></summary>
        <div className="fbody">
          <div>
            <label className="muted" htmlFor="area">Area</label>
            <select id="area" value={area} onChange={(e) => { change(setArea)(e.target.value); setSubject("All"); }}>
              <option value="All">All areas</option>
              {data.areas.map((a) => <option key={a} value={a}>{a} ({data.offered.filter((c) => c.area === a).length})</option>)}
            </select>
          </div>
          <div>
            <label className="muted" htmlFor="subject">Program or subject</label>
            <select id="subject" value={subject} onChange={(e) => change(setSubject)(e.target.value)}>
              <option value="All">All programs</option>
              {Object.keys(groups).sort().map((g) => (
                <optgroup key={g} label={g}>{[...groups[g]].sort().map((s) => <option key={s} value={s}>{s}</option>)}</optgroup>
              ))}
            </select>
          </div>
          {elig && (
            <label className="check">
              <input type="checkbox" checked={onlyOpen} onChange={(e) => change(setOnlyOpen)(e.target.checked)} />
              <span>Only courses I can take</span>
            </label>
          )}
        </div>
      </details>
      <div className="muted" style={{ marginTop: 14 }}>
        {courses.length} course{courses.length === 1 ? "" : "s"}{filtering && " open to you"}
        {chosen.length >= MAX_COURSES && `. You can compare up to ${MAX_COURSES} courses at once.`}
      </div>
      <div className="list" id="list" ref={list}>
        {courses.slice(0, shown).map((c) => (
          <div className="row" key={c.code}>
            <div className="code">{c.code}</div>
            <div className="t">{c.title}</div>
            <div className="side">
              {passed.includes(c.code) ? <span className="muted">Passed</span> : <AddButton code={c.code} chosen={chosen} onToggle={onToggle} />}
            </div>
            {!passed.includes(c.code) && <WhyNot elig={elig?.[c.code]} />}
          </div>
        ))}
        {!courses.length && <div className="empty"><strong>No courses match</strong>Try a different search or clear the filters.</div>}
        {courses.length > shown && (
          <button type="button" className="btn quiet wide" style={{ marginTop: 12 }} onClick={() => setShown(shown + PAGE)}>
            Show more ({courses.length - shown} left)
          </button>
        )}
      </div>
    </>
  );
}
