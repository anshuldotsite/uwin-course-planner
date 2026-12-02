"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import CourseList from "./components/CourseList";
import Degree from "./components/Degree";
import PlanCard from "./components/PlanCard";
import Timetables from "./components/Timetables";
import { MAX_COURSES, api, shortTerm, useStored } from "./lib";

const TABS = [["browse", "Courses"], ["plan", "Plan"], ["times", "Timetables"], ["degree", "My degree"]];

export default function Page() {
  // the saved choices live in the browser, so render only once we are in it
  const [ready, setReady] = useState(false);
  useEffect(() => {
    try { localStorage.clear(); } catch { /* storage blocked */ }  // earlier versions saved choices there for longer
    setReady(true);
  }, []);
  return ready ? <Planner /> : null;
}

function Planner() {
  const [terms, setTerms] = useState([]);
  const [term, setTerm] = useStored("term", null);
  const [courseData, setCourseData] = useState({});
  const [programs, setPrograms] = useState(null);
  const [plan, setPlan] = useStored("plan", { courses: [], busy: [], full: false });
  const [passed, setPassed] = useStored("passed", []);
  const [view, setView] = useState("browse");
  const [results, setResults] = useState(null);
  const [elig, setElig] = useState(null);
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");
  const main = useRef(null);

  useEffect(() => {
    (async () => {
      try {
        const list = await api("/api/terms");
        setTerms(list);
        setTerm((saved) => list.some((t) => t.term === saved) ? saved : list[0].term);  // the upcoming term comes first
        setPrograms(await api("/api/programs").catch(() => null));
      } catch (e) { setError("Could not load the timetable data. " + e.message); }
    })();
  }, [setTerm]);

  useEffect(() => {
    if (!term || courseData[term]) return;
    api("/api/courses?term=" + encodeURIComponent(term))
      .then((d) => setCourseData((all) => ({ ...all, [term]: d })))
      .catch((e) => setError(e.message));
  }, [term, courseData]);

  useEffect(() => {
    if (!term || !passed.length) { setElig(null); return; }
    let stale = false;
    api("/api/eligible", { term, done: passed.join(" ") })
      .then((r) => !stale && setElig(Object.fromEntries(r.courses.map((c) => [c.code, c]))))
      .catch(() => !stale && setElig(null));
    return () => { stale = true; };
  }, [term, passed]);

  // a changed plan or term makes old results wrong
  useEffect(() => { setResults(null); setStatus(""); }, [plan, term]);

  // the stylesheet shows the plan card on a phone only in the Plan view
  useEffect(() => { document.body.dataset.view = view; }, [view]);

  const toggleCourse = useCallback((code) => {
    setPlan((p) => {
      if (p.courses.includes(code)) return { ...p, courses: p.courses.filter((c) => c !== code) };
      return p.courses.length >= MAX_COURSES ? p : { ...p, courses: [...p.courses, code] };
    });
  }, [setPlan]);

  const data = courseData[term];
  const titles = Object.fromEntries((data?.all || []).map((c) => [c.code, c.title]));
  const count = plan.courses.length;

  async function find() {
    setStatus("Searching…");
    try {
      setResults(await api("/api/plan", { term, courses: plan.courses.join(" "), full: plan.full, limit: 12,
        blocks: plan.busy.map((b) => `${b.days.join("")} ${b.start}-${b.stop}`) }));
    } catch (e) { setResults({ error: e.message }); }
    setStatus("");
    setView("times");
    main.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  const info = terms.find((t) => t.term === term);

  return (
    <>
      <div className="wrap">
        <header className="top">
          <div>
            <h1>UWindsor timetable planner</h1>
            <p className="muted" id="asof">{info && `Timetable as of ${info.as_of}. It can change until add/drop.`}</p>
          </div>
          <div className="tools">
            <label className="sr" htmlFor="term">Term</label>
            <select id="term" value={term || ""} onChange={(e) => { setTerm(e.target.value); setView("browse"); }}>
              {terms.map((t) => <option key={t.term} value={t.term}>{shortTerm(t.term) + (t.upcoming ? " (upcoming)" : "")}</option>)}
            </select>
          </div>
        </header>

        <nav className="tabs" aria-label="Sections">
          {TABS.map(([id, name]) => (
            <button key={id} type="button" className={id === "plan" ? "only-mobile" : ""} aria-pressed={view === id} onClick={() => setView(id)}>{name}</button>
          ))}
        </nav>

        {error && <div className="error" role="alert">{error}</div>}

        <div className="layout">
          <PlanCard plan={plan} setPlan={setPlan} passed={passed} setPassed={setPassed} allCourses={data?.all || []}
            titles={titles} onToggle={toggleCourse} onFind={find} status={status} />

          <main ref={main}>
            <section id="v-browse" aria-label="Courses" hidden={view !== "browse"}>
              {data && <CourseList key={term} data={data} elig={elig} passed={passed} chosen={plan.courses} onToggle={toggleCourse} />}
            </section>
            {view === "times" && (
              <section aria-live="polite" aria-label="Timetables">
                <Timetables results={results} busy={plan.busy} full={plan.full} onChoose={() => setView("browse")} />
              </section>
            )}
            <section id="v-degree" aria-label="My degree" hidden={view !== "degree"}>
              {term && <Degree data={programs} offered={data?.offered || []} titles={titles} term={term} elig={elig} passed={passed} chosen={plan.courses} onToggle={toggleCourse} />}
            </section>
          </main>
        </div>
      </div>

      <div className="bar">
        <button type="button" className="link" onClick={() => setView("plan")}>{(count ? `${count} course${count === 1 ? "" : "s"}` : "No courses") + " · Plan"}</button>
        <button type="button" className="btn" disabled={!count} onClick={find}>Find timetables</button>
      </div>
    </>
  );
}
