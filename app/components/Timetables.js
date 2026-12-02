import { DAYS, daysText, fmt, mins } from "../lib";

const PX = 34;  // pixels per hour
const HUES = [28, 48, 95, 145, 172, 300, 340, 12];  // warm and green tones only, no blue
const hue = (s) => HUES[[...s].reduce((a, c) => (a * 31 + c.charCodeAt(0)) % 997, 7) % HUES.length];

function Calendar({ option, busy, lo, hi }) {
  const height = (hi - lo) * PX;
  const lines = `repeating-linear-gradient(to bottom,transparent 0 ${PX - 1}px,var(--line) ${PX - 1}px ${PX}px)`;
  const place = (m) => ({ top: (mins(m.start) - lo * 60) / 60 * PX, height: (mins(m.stop) - mins(m.start)) / 60 * PX - 1 });

  return (
    <div className="scroll">
      <div className="cal">
        <div />
        {DAYS.map(([d, name]) => <div key={d} className="dh">{name}</div>)}
        <div className="col gut" style={{ height }}>
          {Array.from({ length: hi - lo + 1 }, (_, h) => (
            <div key={h} className="hr" style={{ top: h * PX }}>{fmt(`${String(lo + h).padStart(2, "0")}:00`).replace(":00", "")}</div>
          ))}
        </div>
        {DAYS.map(([d]) => (
          <div key={d} className="col" style={{ height, background: lines }}>
            {busy.filter((b) => b.days.includes(d)).map((b, i) => <div key={"b" + i} className="blk busy" style={place(b)}>Busy</div>)}
            {option.flatMap((s) => s.meetings.filter((m) => m.days.includes(d)).map((m, i) => (
              <div key={`${s.course}${s.type}${s.section}${i}`} className="blk"
                style={{ ...place(m), background: `hsl(${hue(s.course)} 38% var(--block-l))` }}
                title={`${s.course} ${s.title}, ${s.type} ${s.section}: ${fmt(m.start)} to ${fmt(m.stop)}`}>
                {s.course} {s.type} {s.section}
              </div>
            )))}
          </div>
        ))}
      </div>
    </div>
  );
}

const stats = (option) => {
  const ms = option.flatMap((s) => s.meetings);
  const used = new Set(ms.flatMap((m) => m.days));
  return { days: DAYS.map((d) => d[0]).filter((d) => used.has(d)), first: ms.map((m) => m.start).sort()[0], last: ms.map((m) => m.stop).sort().at(-1) };
};

export default function Timetables({ results, busy, full, onChoose }) {
  if (!results) {
    return (
      <div className="card empty">
        <strong>No timetables yet</strong>Choose your courses, then press Find timetables.
        <p style={{ marginTop: 14 }}><button type="button" className="btn quiet" onClick={onChoose}>Choose courses</button></p>
      </div>
    );
  }
  if (results.error) return <div className="error" role="alert">{results.error}</div>;

  const warnings = results.warnings.map((w) => <div key={w} className="notice">{w}</div>);
  if (!results.options.length) {
    return (
      <div className="stack">
        {warnings}
        <div className="card empty">
          <strong>No timetable without a clash</strong>Try removing a course or one of those times{full ? "." : ", or include full sections."}
        </div>
      </div>
    );
  }

  const options = results.options.map((o) => ({ o, s: stats(o) })).sort((a, b) => a.s.days.length - b.s.days.length);
  const all = options.flatMap(({ o }) => o.flatMap((s) => s.meetings)).concat(busy);
  const lo = Math.max(7, Math.floor(Math.min(...all.map((m) => mins(m.start))) / 60));
  const hi = Math.min(23, Math.ceil(Math.max(...all.map((m) => mins(m.stop))) / 60));

  return (
    <div className="stack">
      {warnings}
      <div>
        <h2>{options.length} timetable{options.length === 1 ? "" : "s"} with no clashes</h2>
        <p className="muted">Fewest days on campus first.</p>
      </div>
      {options.map(({ o, s }, i) => (
        <section className="card option" key={i}>
          <div className="option-head">
            <h3>Option {i + 1}</h3>
            <span className="muted">
              {s.first ? `${s.days.length} day${s.days.length === 1 ? "" : "s"} (${daysText(s.days)}), ${fmt(s.first)} to ${fmt(s.last)}` : "All online, no set times"}
            </span>
          </div>
          {s.first && <Calendar option={o} busy={busy} lo={lo} hi={hi} />}
          <details style={{ marginTop: 12 }}>
            <summary>Section details</summary>
            <div className="scroll">
              <table>
                <caption className="sr">Sections in option {i + 1}</caption>
                <thead><tr><th>Course</th><th>Section</th><th>When</th></tr></thead>
                <tbody>
                  {o.map((c) => (
                    <tr key={`${c.course}${c.type}${c.section}`}>
                      <td><strong>{c.course}</strong> {c.title}</td>
                      <td>{c.type} {c.section}{c.full && " (Full)"}</td>
                      <td>{c.meetings.map((m) => `${daysText(m.days)} ${fmt(m.start)} to ${fmt(m.stop)}`).join("; ") || "Online, no set time"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        </section>
      ))}
    </div>
  );
}
