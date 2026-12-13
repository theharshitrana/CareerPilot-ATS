# CareerPilot desktop edition
Windows: install Python 3.11 or 3.12 and Node.js 22.12+ (or 24 LTS). Download/extract this branch and double-click Start-CareerPilot.bat. First setup needs internet to install packages. Then open http://127.0.0.1:8000/desktop. Close the terminal to stop it. No cloud service, API keys or Gemini required.

Manual: from the project root run `python -m venv .venv`, then `.venv\Scripts\python -m pip install -r backend\requirements.txt`. In frontend run `npm ci` and `npm run build`. From backend run `..\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`.

The existing candidate and employer UI is retained. Resume uploads are temporary, and employer reports/jobs are stored in browser local storage (same browser and origin). Clear site data to delete those records. This is single-user local software, not a secure multi-user recruitment portal. Matching is offline lexical evidence, not an LLM or transformer. Scores are heuristic and must not be used as automatic hiring decisions. Scanned documents without text require OCR separately.

## Shared recruitment flow
The home page now links to job publishing, applications and job-seeker recommendations. Jobs and applications persist in backend/workspace.sqlite3. This is a local demonstration, not authenticated multi-user software; email lookup is not a privacy boundary. Keep it loopback-only.

Optional true semantic matching: run `.venv\Scripts\python -m pip install -r backend\requirements-semantic.txt`, then in the same command prompt run `set CAREERPILOT_SEMANTIC=1` before starting the backend. The first semantic request downloads MiniLM. This optional mode requires internet initially and was not tested in the build environment.

## Account-based workspace
Register separately under Employer and Job Seeker using different email addresses. Sign in to publish jobs, apply, track status, edit roles and schedule interviews. Accounts use salted scrypt password hashes and expiring sessions. Existing anonymous demo records are not assigned to new accounts. The ATS analyzer remains available without signing in. Five-factor matching is a heuristic and the semantic component uses lexical vectors unless MiniLM is explicitly enabled.
