# SkillBridge AI — Stage 1 Prototype

This is a small demonstration, **not** a production-ready application. It uses sample data in memory, not PostgreSQL, and has no login or manager verification workflow yet. The `VERIFIED` dictionary represents sample skills assumed to have already been manager-verified.

## Windows PowerShell setup

```powershell
cd skillbridge_starter
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python recommendation_engine.py
python app.py
```

If PowerShell blocks activation, use `.\.venv\Scripts\python.exe` instead of `python` in subsequent commands (and `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`).

Open http://127.0.0.1:5000/api/demo/recommendations in your browser.

## Next stages
1. Replace hardcoded sample records with PostgreSQL tables.
2. Add login, manager verification, ownership checks and CSRF protection.
3. Implement the specified asynchronous recommendation-run endpoints and background worker.
4. Build the JavaScript employee/manager UI and add integration tests.
