# UWindsor timetable planner

Pick your courses, add when you can't do class, and see every weekly timetable with no clashes.
It also shows which courses you can take next and tracks Computer Science degree requirements.

**Live:** https://uwincourseplanner.vercel.app

## About

- Next.js (React) front end.
- Python API: a backtracking search that rejects clashing classes, plus prerequisite checks.
- Python scripts turn the University of Windsor's public timetable PDFs and undergraduate calendar into JSON.
- Deployed on Vercel.

Unofficial student project, not affiliated with the university. Confirm in UWinsite before you register.

## Run locally

```bash
python3 server.py     # API on port 8765
yarn && yarn dev      # page on http://localhost:3000
```
