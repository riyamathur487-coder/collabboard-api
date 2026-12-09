# CollabBoard API - Run & Deploy Note

State: code-complete and tested as of Dec 6, 2026. 18/18 pytest tests pass; live uvicorn smoke test passed (health, register, login, project, task, /docs). NOT yet pushed to GitHub, NOT yet deployed.

## Run locally
```
pip install -r requirements-dev.txt
uvicorn app.main:app --reload        # http://127.0.0.1:8000/docs
pytest -v                            # 18 tests, uses throwaway SQLite
```
Docker: `docker compose up --build` (API + Postgres).

## Env vars
- DATABASE_URL (default sqlite:///./collabboard.db; Render supplies Postgres)
- JWT_SECRET (default is a dev placeholder; Render generates a real one via render.yaml)
- ACCESS_TOKEN_EXPIRE_MINUTES (default 120)

## Push to GitHub (pending her token)
Repo: github.com/riyamathur487-coder/collabboard-api (create as public), then
`git remote add origin https://github.com/riyamathur487-coder/collabboard-api.git && git push -u origin main`
The git history here has one commit on main (commit message describes the project).

## Deploy on Render (pending her Render login)
dashboard.render.com -> New -> Blueprint -> point at the repo. render.yaml provisions the web service + free managed Postgres, wires DATABASE_URL, generates JWT_SECRET. Health check path /health is configured. Expected URL: https://collabboard-api.onrender.com (confirm actual URL after deploy).

## After deploy - two placeholder updates
1. README.md line "**Live demo:** _<deployed URL goes here>_" -> real URL.
2. SDE resume (/downloads/resume_sde_v2.tex) Live Demo link, currently the placeholder https://collabboard-api.onrender.com -> real URL, then recompile with pdflatex.

## Notes
- Free Render services sleep when idle; first request after idle takes ~30-60s.
- Render free Postgres expires after 90 days (fine for internship applications).
- CI: .github/workflows/ci.yml runs pytest on every push to main.
