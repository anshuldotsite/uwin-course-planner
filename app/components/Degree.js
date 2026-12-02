import { Fragment, useState } from "react";
import { AddButton, WhyNot, shortTerm, useStored } from "../lib";

const KINDS = [["all", "All"], ["general", "General"], ["honours", "Honours"], ["it", "Information Technology"], ["grad", "Graduates and diploma pathways"]];
const isGrad = (n) => /for (University )?Graduates|Qualifying|Pathway|CAAT|Diploma/.test(n);
const kindOk = (k, n) => k === "all" || (k === "grad" ? isGrad(n) : k === "it" ? /Information Technology/.test(n)
  : k === "general" ? /General/.test(n) && !isGrad(n) : /Honours/.test(n) && !isGrad(n));

export default function Degree({ data, offered, titles, term, elig, passed, chosen, onToggle }) {
  const [program, setProgram] = useStored("program", null);
  const [rules, setRules] = useStored("rules", {});
  const [query, setQuery] = useState("");
  const [kind, setKind] = useState("all");

  if (!data?.programs.length) return <div className="card empty"><strong>No degree data yet</strong></div>;

  const prog = data.programs.find((p) => p.name === program)
    || data.programs.find((p) => /Information Technology \(BIT\)$/.test(p.name)) || data.programs[0];
  const thisTerm = new Set(offered.map((c) => c.code));
  const doneIn = (group) => group.find((c) => passed.includes(c));
  const open = (group) => group.filter((c) => thisTerm.has(c) && elig?.[c]?.status !== "no");  // options you could take this term
  const required = prog.items.flatMap((i) => i.required);
  const done = required.filter(doneIn).length;
  const todo = required.filter((g) => !doneIn(g) && open(g).length);
  const q = query.trim().toLowerCase();
  const shown = data.programs.filter((p) => kindOk(kind, p.name) && (!q || p.name.toLowerCase().includes(q)));

  const row = (group) => {
    const passedOne = doneIn(group), options = open(group);
    const blocked = group.find((c) => thisTerm.has(c) && elig?.[c]?.status === "no");
    return (
      <div className="row req" key={group.join()}>
        <span className={"tick" + (passedOne ? " on" : "")} aria-hidden="true">{passedOne && "✓"}</span>
        <div className="code">
          {group.map((c, k) => <Fragment key={c}>{k > 0 && <div className="muted">or</div>}<div>{c}</div></Fragment>)}
        </div>
        <div className="t">{group.map((c) => titles[c] || "").join(" or ")}</div>
        <div className="side">
          {passedOne ? <span className="muted">Passed</span>
            : options.length ? options.map((c) => <AddButton key={c} code={c} chosen={chosen} onToggle={onToggle} label={options.length > 1 ? "Add " + c : "Add"} />)
            : <span className="muted">{blocked ? "Not yet" : `Not offered in ${shortTerm(term)}`}</span>}
        </div>
        {!passedOne && <WhyNot elig={elig?.[options[0] || blocked]} />}
      </div>
    );
  };

  return (
    <div className="card deg">
      <div className="eyebrow">Choose your program</div>
      <input type="search" value={query} placeholder="Search programs" aria-label="Search programs" style={{ marginTop: 8 }}
        onChange={(e) => setQuery(e.target.value)} />
      <div className="toggles" role="group" aria-label="Program type" style={{ marginTop: 10 }}>
        {KINDS.map(([k, name]) => <button key={k} type="button" aria-pressed={kind === k} onClick={() => setKind(k)}>{name}</button>)}
      </div>
      <div className="progs" role="group" aria-label="Programs">
        {shown.map((p) => <button key={p.name} type="button" className="prog" aria-pressed={p.name === prog.name} onClick={() => setProgram(p.name)}>{p.name}</button>)}
        {!shown.length && <p className="muted" style={{ padding: 12 }}>No program matches. Clear the search or pick All.</p>}
      </div>

      <h2 style={{ marginTop: 22 }}>{prog.name}</h2>
      <div className="meter" role="progressbar" aria-valuemin="0" aria-valuemax={required.length} aria-valuenow={done} aria-label="Listed courses passed">
        <span style={{ width: `${required.length ? Math.round(100 * done / required.length) : 0}%` }} />
      </div>
      <p className="muted">
        {done} of {required.length} listed courses passed. The program is {prog.total ?? "a set number of"} courses in all.
        {!passed.length && " Add the courses you have passed in your plan to fill this in."}
      </p>

      {todo.length > 0 && <div><h3>You can take {todo.length} of these in {shortTerm(term)}</h3>{todo.map(row)}</div>}

      {prog.items.map((item) => {
        const key = `${prog.name}|${item.label}`;
        return (
          <Fragment key={item.label}>
            <h3>{item.required.length ? "Required courses" : "Other requirement"}</h3>
            {item.required.map(row)}
            {item.notes.length > 0 && <p className="muted">{item.notes.join("; ")}</p>}
            {item.rule && (
              <label className="check" style={{ padding: "10px 0", borderTop: "1px solid var(--line)", alignItems: "flex-start" }}>
                <input type="checkbox" checked={!!rules[key]} onChange={(e) => setRules({ ...rules, [key]: e.target.checked })} />
                <span>{item.rule}<span className="muted" style={{ display: "block" }}>Tick this yourself when you have met it.</span></span>
              </label>
            )}
          </Fragment>
        );
      })}

      {data.skipped.length > 0 && (
        <p className="muted" style={{ marginTop: 20 }}>
          No checklist for {data.skipped.length} program{data.skipped.length === 1 ? "" : "s"}: their requirements are in another part of the calendar.
        </p>
      )}
    </div>
  );
}
