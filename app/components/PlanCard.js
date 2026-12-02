import { useState } from "react";
import { DAYS, MAX_COURSES, WEEKDAYS, daysText, fmt } from "../lib";

const busyText = (b) => `${daysText(b.days)}, ${fmt(b.start)} to ${fmt(b.stop)}`;

function Chips({ items, label, onRemove }) {
  return (
    <ul className="chips" aria-label={label}>
      {items.map(({ key, text, title }) => (
        <li key={key} className="chip" title={title}>
          {text}
          <button type="button" aria-label={`Remove ${text}`} onClick={() => onRemove(key)}>×</button>
        </li>
      ))}
    </ul>
  );
}

// search box with a short list of matches underneath
function CoursePicker({ courses, chosen, onAdd }) {
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const q = query.trim().toLowerCase();
  const matches = q ? courses.filter((c) => !chosen.includes(c.code) && `${c.code} ${c.title}`.toLowerCase().includes(q)).slice(0, 8) : [];
  const add = (code) => { onAdd(code); setQuery(""); };

  return (
    <div className="picker">
      <input type="text" value={query} placeholder="Search by code or name" aria-label="Courses you have passed" autoComplete="off"
        onChange={(e) => { setQuery(e.target.value); setOpen(true); }} onBlur={() => setOpen(false)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && open && matches.length) { e.preventDefault(); add(matches[0].code); }
          if (e.key === "Escape") setOpen(false);
        }} />
      {open && q && (
        <ul className="menu">
          {matches.length ? matches.map((c) => (
            <li key={c.code}>
              <button type="button" onMouseDown={(e) => e.preventDefault()} onClick={() => add(c.code)}>
                <span className="code">{c.code}</span><span>{c.title}</span>
              </button>
            </li>
          )) : <li className="none">No matching course</li>}
        </ul>
      )}
    </div>
  );
}

function BusyTimes({ busy, onChange }) {
  const [custom, setCustom] = useState(false);
  const [days, setDays] = useState(WEEKDAYS);
  const [start, setStart] = useState("18:00");
  const [stop, setStop] = useState("22:00");
  const [message, setMessage] = useState("");

  function add(chosenDays, from, to) {
    if (!chosenDays.length) return setMessage("Pick at least one day.");
    if (!from || !to || from >= to) return setMessage("The end time must be after the start time.");
    setMessage("");
    onChange([...busy, { days: DAYS.map((d) => d[0]).filter((d) => chosenDays.includes(d)), start: from, stop: to }]);
  }

  return (
    <div className="tight">
      <p className="muted">Add your work shifts or anything else. We'll schedule around them.</p>
      <div className="toggles">
        <button type="button" onClick={() => add(WEEKDAYS, "18:00", "22:00")}>Weekday evenings</button>
        <button type="button" onClick={() => add(WEEKDAYS, "08:00", "10:00")}>Weekday mornings</button>
        <button type="button" onClick={() => setCustom(!custom)}>Custom time</button>
      </div>
      {custom && (
        <div className="tight">
          <div className="toggles" role="group" aria-label="Days">
            {DAYS.map(([d, name]) => (
              <button key={d} type="button" aria-pressed={days.includes(d)}
                onClick={() => setDays(days.includes(d) ? days.filter((x) => x !== d) : [...days, d])}>{name}</button>
            ))}
          </div>
          <div className="times">
            <input type="time" aria-label="From" value={start} onChange={(e) => setStart(e.target.value)} />
            <span className="muted">to</span>
            <input type="time" aria-label="To" value={stop} onChange={(e) => setStop(e.target.value)} />
          </div>
          <div><button type="button" className="btn quiet small" onClick={() => add(days, start, stop)}>Add this time</button></div>
        </div>
      )}
      <p className="msg" role="alert">{message}</p>
      <Chips label="Times with no class" items={busy.map((b, i) => ({ key: i, text: busyText(b) }))}
        onRemove={(i) => onChange(busy.filter((_, k) => k !== i))} />
    </div>
  );
}

export default function PlanCard({ plan, setPlan, passed, setPassed, allCourses, titles, onToggle, onFind, status }) {
  const [passedOpen] = useState(passed.length > 0);
  const n = plan.courses.length;
  return (
    <aside className="card plan stack" aria-label="Your plan">
      <div className="tight">
        <div className="eyebrow">Your plan {n > 0 && `(${n} of ${MAX_COURSES})`}</div>
        <Chips label="Chosen courses" items={plan.courses.map((c) => ({ key: c, text: c, title: titles[c] }))} onRemove={onToggle} />
        {!n && <p className="muted">No courses yet. Add some from the Courses tab.</p>}
      </div>
      <details className="section">
        <summary>When not to schedule <span className="muted">{plan.busy.length > 0 && `(${plan.busy.length})`}</span></summary>
        <div className="body"><BusyTimes busy={plan.busy} onChange={(busy) => setPlan({ ...plan, busy })} /></div>
      </details>
      <details className="section" open={passedOpen || undefined}>
        <summary>Add courses you've passed so far <span className="muted">{passed.length > 0 && `(${passed.length})`}</span></summary>
        <div className="body tight">
          <p className="muted">Optional. Add them, transfer credits included, and the lists show what you can take. Failed or unfinished courses do not count.</p>
          <CoursePicker courses={allCourses} chosen={passed} onAdd={(code) => setPassed([...passed, code])} />
          <Chips label="Passed courses" items={passed.map((c) => ({ key: c, text: c, title: titles[c] }))}
            onRemove={(code) => setPassed(passed.filter((c) => c !== code))} />
        </div>
      </details>
      <div className="section tight findbox">
        <label className="check">
          <input type="checkbox" checked={plan.full} onChange={(e) => setPlan({ ...plan, full: e.target.checked })} />
          <span>Include full sections</span>
        </label>
        <button type="button" className="btn wide" disabled={!n} onClick={onFind}>Find timetables</button>
        <p className="msg muted" role="status">{status || (n ? "" : "Add at least one course to start.")}</p>
      </div>
    </aside>
  );
}
