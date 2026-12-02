import { useEffect, useState } from "react";

export const DAYS = [["M", "Mon"], ["T", "Tue"], ["W", "Wed"], ["TH", "Thu"], ["F", "Fri"], ["SA", "Sat"]];
export const WEEKDAYS = ["M", "T", "W", "TH", "F"];
export const MAX_COURSES = 8;

export const mins = (t) => +t.slice(0, 2) * 60 + +t.slice(3);
export const fmt = (t) => { const h = +t.slice(0, 2); return `${h % 12 || 12}:${t.slice(3)} ${h < 12 ? "AM" : "PM"}`; };
const dayName = (d) => DAYS.find((x) => x[0] === d)[1];
export const daysText = (days) => WEEKDAYS.every((d) => days.includes(d)) && days.length === 5 ? "Mon to Fri" : days.map(dayName).join(", ");
export const shortTerm = (term) => term.replace("Inter/", "");

export async function api(path, body) {
  const r = await fetch(path, body ? { method: "POST", body: JSON.stringify(body) } : undefined);
  const data = await r.json();
  if (!r.ok) throw new Error((data.error || "Request failed").replace(/^bad request: /, ""));
  return data;
}

// State that lasts only while this tab is open. No cookies, and the server keeps nothing.
export function useStored(key, initial) {
  const [value, setValue] = useState(() => {
    try { return JSON.parse(sessionStorage.getItem(key)) ?? initial; } catch { return initial; }
  });
  useEffect(() => {
    try { sessionStorage.setItem(key, JSON.stringify(value)); } catch { /* storage blocked: the page still works */ }
  }, [key, value]);
  return [value, setValue];
}

export function AddButton({ code, label, chosen, onToggle }) {
  const added = chosen.includes(code);
  return (
    <button type="button" className={"btn small" + (added ? "" : " quiet")} aria-pressed={added}
      aria-label={`${added ? "Remove" : "Add"} ${code}`} onClick={() => onToggle(code)}>
      {added ? "Added ✓" : label || "Add"}
    </button>
  );
}

// Why a course may not be open to you, in the calendar's own words.
export function WhyNot({ elig }) {
  if (!elig) return null;
  if (elig.status === "no") return <div className="sub">Needs {elig.missing.map((g) => g.join(" or ")).join(" and ")} first</div>;
  const notes = (elig.notes || []).filter((n) => n !== "not found in the calendar");
  return notes.length ? <div className="sub warn">{notes.join("; ")}</div> : null;
}
