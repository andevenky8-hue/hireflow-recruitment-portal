# HireFlow – Recruitment Management Portal

A simulated recruitment management platform developed using Python, Flask, SQLite, HTML, CSS and JavaScript.

HireFlow demonstrates candidate application submission, recruiter management, role-based access control, application status tracking, data import/export and backend validation.

## 1. Project Overview

HireFlow provides a recruitment workflow with three user roles:

- **Candidate:** Register, log in, submit applications and view associated applications.
- **Recruiter:** Review applications, manage statuses and import/export records.
- **Viewer:** Access application records in read-only mode.

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web framework |
| SQLite | Database |
| HTML5 | Page structure |
| CSS3 | Website styling |
| JavaScript | Frontend interactions |
| Pandas | Data processing |
| Jinja2 | Dynamic templates |
| Pytest | Automated testing |
| Git and GitHub | Version control |

## 3. Key Features

### Candidate Module
- Candidate registration and login.
- Application submission.
- Unique application ID generation.
- View applications associated with the candidate account.

### Recruiter Dashboard
- View all application records.
- Dashboard statistics.
- Search and filter applications.
- View application details.
- Update application statuses.
- Track application status history.

### Viewer Module
- Read-only application access.
- View application details.
- Cannot modify application statuses.
- Cannot import application records.

### Data Management
- CSV import.
- JSON import.
- CSV export.
- Duplicate application ID handling.
- Input validation.

## 4. Application Status Workflow

The project implements the following proposed status transitions:

- Open → Pending
- Open → Closed
- Pending → Open
- Pending → Closed
- Closed → No further transition

All status changes are validated on the backend and recorded in the application history table.

These transitions are documented assumptions because the assignment does not specify an exact transition matrix.

## 5. REST API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/applications` | Create an application |
| GET | `/api/applications` | Retrieve applications |
| GET | `/api/applications/<application_id>` | Retrieve an individual application |
| PATCH | `/api/applications/<application_id>` | Update application information/status |

## 6. Database Design

HireFlow uses SQLite with three main tables.

**users**
- Stores user account details.
- Stores account roles.
- Stores securely hashed passwords.

**applications**
- Stores application IDs.
- Stores job roles and statuses.
- Stores submission dates and candidate information.

**application_history**
- Records previous and new statuses.
- Records who changed the status.
- Maintains an application status audit trail.

Database location: `instance/recruitment.db`

## 7. Installation and Setup

### Requirements
- Python 3.10 or newer
- VS Code
- Git

### Installation

Clone the repository:

```bash
git clone https://github.com/andevenky8-hue/hireflow-recruitment-portal.git
cd hireflow-recruitment-portal
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate the environment in Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Run the application:

```bash
python app.py
```

Open in your browser:

`http://127.0.0.1:5000`

Stop the server using `Ctrl + C`.

## 8. Demo Login Credentials

| Role | Email | Password |
|---|---|---|
| Recruiter | recruiter@demo.local | Recruiter@123 |
| Viewer | viewer@demo.local | Viewer@123 |
| Candidate | candidate@demo.local | Candidate@123 |

These credentials are intended for local demonstration only.

## 9. Automated Testing

Pytest is used for automated validation.

Run the tests:

```bash
python -m pytest -v
```

### Test Results

| Test Case | Result |
|---|---|
| Empty input rejection | PASSED |
| Invalid status and transition rejection | PASSED |
| Normal record acceptance | PASSED |

**Total: 3 tests passed.**

These tests validate application input and status-transition logic. They are not a complete end-to-end browser test suite.

## 10. Project Structure

```text
recruitment-portal/
│
├── app.py
├── config.py
├── database.py
├── validation.py
├── requirements.txt
├── README.md
│
├── data/
├── instance/
│
├── templates/
│
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── main.js
│
└── tests/
    └── test_validation.py
```

## 11. Assumptions and Limitations

- HireFlow is an educational recruitment simulation, not a production hiring platform.
- Practice application records are fictional.
- Existing practice records without candidate identity information are not assigned to candidate accounts.
- The exact meaning of the supplied `role` field is not defined by the assignment.
- The status-transition matrix is a documented implementation assumption.
- Email notifications, resume uploads, interview scheduling and external job-board integration are not implemented.
- Production deployment would require CSRF protection, rate limiting, HTTPS, secure environment-based secrets and additional security testing.

## 12. Future Improvements

- Resume upload and parsing.
- AI-assisted candidate screening.
- Interview scheduling.
- Email notifications.
- Advanced recruiter analytics.
- Cloud deployment.

## 13. Author

**Project Name:** HireFlow – Recruitment Management Portal

**Project Type:** Python Full Stack Web Application

**GitHub Repository:**

https://github.com/andevenky8-hue/hireflow-recruitment-portal

Developed as a simulated recruitment portal project.