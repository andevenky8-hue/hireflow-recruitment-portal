# HireFlow – Recruitment Portal (Swynex Task 1)

A local simulated recruitment portal built with Python, Flask, SQLite, HTML, CSS, JavaScript and Pandas. It demonstrates candidate submission, recruiter review, read-only viewer access, status transitions, CSV/JSON import, CSV export and validation.

## 1. Requirements
- Python 3.10 or newer
- VS Code (recommended)
- Internet is not required to run the backend; Google Fonts in the stylesheet may fall back to system fonts offline.

## 2. Run on Windows
Open this folder in VS Code, then Terminal → New Terminal:

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000` in your browser. Stop the server with `Ctrl+C`.

## 3. Demo logins
| Account | Email | Password |
|---|---|---|
| Recruiter | recruiter@demo.local | Recruiter@123 |
| Viewer | viewer@demo.local | Viewer@123 |
| Candidate | candidate@demo.local | Candidate@123 |

Candidate registration is also available. Demo passwords are for local practice only. Change the Flask secret key and configure production-grade security before any public deployment.

## 4. Supplied input data
`data/practice-data.csv` and `data/mock-input.json` are the supplied fictional inputs. The first application startup imports the 24 CSV records into SQLite. The five source fields are preserved: `application_id`, `role`, `status`, `submitted_date`, `reviewer_role`. The strings such as `Submitted Date 1` are preserved as placeholders; they are not converted into dates. The original files are retained unchanged.

Use recruiter login → Import data to import another CSV or JSON file. Duplicate application IDs are reported rather than overwritten. Export CSV downloads the current application records as `processed-data.csv`.

## 5. Roles and permissions
- Candidate: can submit applications and view only applications linked to their account.
- Recruiter: can view all records, import data and update statuses.
- Viewer: can view records and export data, but cannot change statuses or import data.

The source field `role` contains `owner`, `agent`, and `requester`; these values are preserved as supplied metadata. The assignment does not define their business meaning. `reviewer_role` contains `recruiter` and `viewer`.

## 6. Proposed workflow assumption
The brief requires transition permissions but does not prescribe a transition matrix. This implementation documents and uses the following assumption:
- Open → Pending or Closed
- Pending → Open or Closed
- Closed → no further transition

All status changes are checked on the backend and recorded in `application_history`. Revise the matrix if your mentor supplies different rules.

## 7. Validation
Sign in as recruiter or viewer and open Validation. The page executes three checks: normal input, empty input, and unsupported status/transition. Run automated unit tests from the project root:

```powershell
python -m unittest discover -s tests -v
```

The tests are executable evidence for the validation logic. For your internship submission, also take screenshots of the running application and record actual observations in `data/validation-template.csv`. Do not claim a browser screenshot was captured unless you capture it yourself.

## 8. Database schema
- `users`: demo and registered accounts; passwords are stored as Werkzeug password hashes.
- `applications`: five required source fields plus optional candidate account linkage and contact details for newly submitted applications.
- `application_history`: audit trail of status changes.

SQLite database file is created automatically at `instance/recruitment.db` and is excluded from Git by `.gitignore`.

## 9. Limitations and assumptions
- This is a local educational simulation, not a production hiring platform.
- Supplied practice rows have no candidate identity field, so they appear in recruiter views but are not assigned to a candidate dashboard.
- The assignment's `role` field meaning and exact transition policy are unspecified; this project preserves values and labels the transition matrix as an assumption.
- No email, CV upload, interview scheduling, external job board, or real applicant data integration is included.
- For public deployment, add CSRF protection, rate limiting, secure environment-based secrets, HTTPS, stronger validation, privacy controls and deployment configuration.

## 10. Project structure
```text
recruitment-portal/
├── app.py
├── config.py
├── database.py
├── validation.py
├── requirements.txt
├── README.md
├── data/                 # supplied CSV/JSON and validation template
├── instance/             # SQLite database generated at runtime
├── templates/            # Flask HTML pages
├── static/css/style.css
├── static/js/main.js
└── tests/test_validation.py
```
