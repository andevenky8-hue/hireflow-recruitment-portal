import csv, json, io
from functools import wraps
from pathlib import Path
import pandas as pd
from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, session, send_file, abort, jsonify
)
from werkzeug.security import generate_password_hash, check_password_hash
from config import SECRET_KEY, DATA_DIR, REQUIRED_FIELDS, VALID_STATUSES
from database import get_db, init_db
from validation import validate_records, can_transition, run_validation_cases
from datetime import date, datetime, timedelta, timezone
import secrets
import hashlib
from uuid import uuid4
app = Flask(__name__)
app.secret_key = SECRET_KEY


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please sign in first.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def roles_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if session.get("account_type") not in roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


def current_user():
    if not session.get("user_id"):
        return None
    with get_db() as db:
        return db.execute("SELECT * FROM users WHERE user_id=?", (session["user_id"],)).fetchone()
def api_response(success, message, data=None, status_code=200):
    response = {
        "success": success,
        "message": message
    }

    if data is not None:
        response["data"] = data

    return jsonify(response), status_code

def seed_demo_users():
    demos = [
        ("Demo Candidate", "candidate@demo.local", "Candidate@123", "candidate"),
        ("Demo Recruiter", "recruiter@demo.local", "Recruiter@123", "recruiter"),
        ("Demo Viewer", "viewer@demo.local", "Viewer@123", "viewer"),
    ]
    with get_db() as db:
        for name, email, password, role in demos:
            exists = db.execute("SELECT user_id FROM users WHERE email=?", (email,)).fetchone()
            if not exists:
                db.execute("INSERT INTO users(name,email,password_hash,account_type) VALUES(?,?,?,?)",
                           (name, email, generate_password_hash(password), role))


def import_initial_csv():
    with get_db() as db:
        count = db.execute("SELECT COUNT(*) FROM applications").fetchone()[0]
        if count:
            return
        path = DATA_DIR / "practice-data.csv"
        if path.exists():
            records = pd.read_csv(path, dtype=str, keep_default_na=False).to_dict(orient="records")
            valid, errors = validate_records(records)
            for row in valid:
                db.execute("INSERT OR IGNORE INTO applications(application_id,role,status,submitted_date,reviewer_role) VALUES(?,?,?,?,?)",
                           tuple(row[f] for f in REQUIRED_FIELDS))


@app.context_processor
def inject_user():
    return {"logged_user": current_user(), "year": 2026}

@app.route("/api/applications", methods=["POST"])
def api_create_application():

    # 1. Check authentication
    if not session.get("user_id"):
        return api_response(
            False, "Authentication required", status_code=401
        )

    # 2. Check candidate permission
    if session.get("account_type") != "candidate":
        return api_response(
            False, "Only candidates can submit applications",
            status_code=403
        )

    # 3. Read JSON input
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return api_response(
            False, "A valid JSON object is required",
            status_code=400
        )

    role = data.get("role")

    if not isinstance(role, str) or not role.strip():
        return api_response(
            False, "Job role is required",
            status_code=400
        )

    role = role.strip()

    if len(role) > 100:
        return api_response(
            False, "Job role cannot exceed 100 characters",
            status_code=400
        )

    try:
        with get_db() as db:

            # 4. Get candidate information
            user = db.execute(
                "SELECT user_id, name, email FROM users WHERE user_id=?",
                (session["user_id"],)
            ).fetchone()

            if not user:
                return api_response(
                    False, "Candidate account not found",
                    status_code=401
                )

            # 5. Prevent duplicate applications for the same role
            duplicate = db.execute(
                """
                SELECT application_id
                FROM applications
                WHERE candidate_user_id=? AND LOWER(role)=LOWER(?)
                """,
                (user["user_id"], role)
            ).fetchone()

            if duplicate:
                return api_response(
                    False,
                    "You have already applied for this role",
                    {"application_id": duplicate["application_id"]},
                    409
                )

            # 6. Generate a unique application ID
            application_id = f"CAND-{uuid4().hex[:12].upper()}"

            # 7. Insert application
            db.execute(
                """
                INSERT INTO applications
                (
                    application_id, role, status, submitted_date,
                    reviewer_role, candidate_user_id,
                    candidate_name, candidate_email
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    application_id,
                    role,
                    "pending",
                    date.today().isoformat(),
                    "recruiter",
                    user["user_id"],
                    user["name"],
                    user["email"]
                )
            )

            # 8. Record application history
            db.execute(
                """
                INSERT INTO application_history
                (application_id, previous_status, new_status, changed_by)
                VALUES (?, ?, ?, ?)
                """,
                (
                    application_id,
                    None,
                    "pending",
                    user["email"]
                )
            )

        return api_response(
            True,
            "Application submitted successfully",
            {"application_id": application_id},
            201
        )

    except sqlite3.IntegrityError:
        return api_response(
            False, "Application could not be saved due to a database constraint",
            status_code=409
        )

    except sqlite3.Error:
        app.logger.exception("Database error while creating application")
        return api_response(
            False, "A database error occurred",
            status_code=500
        )
@app.route("/api/applications", methods=["GET"])
@login_required
def api_get_applications():

    # 1. Authentication check
    if not session.get("user_id"):
        return api_response(
            False, "Authentication required", status_code=401
        )

    account_type = session.get("account_type")

    # 2. Permission check
    if account_type not in ("candidate", "recruiter", "viewer"):
        return api_response(
            False, "Access denied", status_code=403
        )

    # 3. Read pagination parameters
    page = request.args.get("page", "1")
    per_page = request.args.get("per_page", "10")

    try:
        page = int(page)
        per_page = int(per_page)
    except (ValueError, TypeError):
        return api_response(
            False, "Page and per_page must be integers",
            status_code=400
        )

    if page < 1 or per_page < 1 or per_page > 100:
        return api_response(
            False,
            "Page must be at least 1 and per_page must be between 1 and 100",
            status_code=400
        )

    # 4. Read search and status filters
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip().lower()

    if len(search) > 100:
        return api_response(
            False, "Search cannot exceed 100 characters",
            status_code=400
        )

    if status and status not in VALID_STATUSES:
        return api_response(
            False, "Invalid application status",
            {"allowed_statuses": sorted(VALID_STATUSES)},
            400
        )

    # 5. Build safe database filters
    conditions = []
    params = []

    if account_type == "candidate":
        conditions.append("candidate_user_id = ?")
        params.append(session["user_id"])

    if search:
        conditions.append(
            "(application_id LIKE ? OR role LIKE ?)"
        )
        params.extend([f"%{search}%", f"%{search}%"])

    if status:
        conditions.append("status = ?")
        params.append(status)

    where_clause = (
        " WHERE " + " AND ".join(conditions)
        if conditions else ""
    )

    offset = (page - 1) * per_page

    try:
        with get_db() as db:

            # 6. Count matching applications
            total = db.execute(
                "SELECT COUNT(*) FROM applications" + where_clause,
                params
            ).fetchone()[0]

            # 7. Retrieve current page
            rows = db.execute(
                """
                SELECT application_id, role, status,
                       submitted_date, reviewer_role
                FROM applications
                """
                + where_clause
                + """
                ORDER BY submitted_date DESC, application_id DESC
                LIMIT ? OFFSET ?
                """,
                params + [per_page, offset]
            ).fetchall()

            applications = [dict(row) for row in rows]

        return api_response(
            True,
            "Applications retrieved successfully",
            {
                "applications": applications,
                "pagination": {
                    "page": page,
                    "per_page": per_page,
                    "total_records": total,
                    "total_pages": (total + per_page - 1) // per_page
                }
            }
        )

    except sqlite3.Error:
        app.logger.exception("Database error while retrieving applications")
        return api_response(
            False, "A database error occurred",
            status_code=500
        )

@app.route("/api/applications/<application_id>", methods=["GET"])
def api_get_application(application_id):

    # 1. Check authentication
    if not session.get("user_id"):
        return api_response(
            False,
            "Authentication required",
            status_code=401
        )

    account_type = session.get("account_type")

    # 2. Check permissions
    if account_type not in ("candidate", "recruiter", "viewer"):
        return api_response(
            False,
            "Access denied",
            status_code=403
        )

    try:
        with get_db() as db:

            # 3. Find application
            record = db.execute(
                """
                SELECT application_id, role, status,
                       submitted_date, reviewer_role,
                       candidate_name, candidate_email
                FROM applications
                WHERE application_id=?
                """,
                (application_id,)
            ).fetchone()

            # 4. Check whether application exists
            if not record:
                return api_response(
                    False,
                    "Application not found",
                    status_code=404
                )

            # 5. Candidate can only access their own record
            if account_type == "candidate":
                owner = db.execute(
                    """
                    SELECT candidate_user_id
                    FROM applications
                    WHERE application_id=?
                    """,
                    (application_id,)
                ).fetchone()

                if owner["candidate_user_id"] != session["user_id"]:
                    return api_response(
                        False,
                        "You cannot access another candidate's application",
                        status_code=403
                    )

            # 6. Retrieve application history
            history = db.execute(
                """
                SELECT previous_status, new_status,
                       changed_by, changed_at
                FROM application_history
                WHERE application_id=?
                ORDER BY history_id ASC
                """,
                (application_id,)
            ).fetchall()

            result = dict(record)
            result["history"] = [dict(item) for item in history]

        return api_response(
            True,
            "Application retrieved successfully",
            result,
            200
        )

    except sqlite3.Error:
        app.logger.exception("Database error while retrieving application")
        return api_response(
            False,
            "A database error occurred",
            status_code=500
        )
@app.route("/api/applications/<application_id>", methods=["PATCH"])
def api_update_application(application_id):

    # 1. Authentication check
    if not session.get("user_id"):
        return api_response(
            False, "Authentication required", status_code=401
        )

    # 2. Recruiter permission check
    if session.get("account_type") != "recruiter":
        return api_response(
            False, "Only recruiters can update application status",
            status_code=403
        )

    # 3. Read JSON input
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return api_response(
            False, "A valid JSON object is required",
            status_code=400
        )

    new_status = data.get("status")

    if not isinstance(new_status, str):
        return api_response(
            False, "Status is required and must be text",
            status_code=400
        )

    new_status = new_status.strip().lower()

    if new_status not in VALID_STATUSES:
        return api_response(
            False,
            "Invalid status",
            {"allowed_statuses": sorted(VALID_STATUSES)},
            400
        )

    try:
        with get_db() as db:

            # 4. Find application
            record = db.execute(
                """
                SELECT application_id, status
                FROM applications
                WHERE application_id=?
                """,
                (application_id,)
            ).fetchone()

            if not record:
                return api_response(
                    False, "Application not found", status_code=404
                )

            old_status = record["status"]

            # 5. Check permitted transition
            if not can_transition(old_status, new_status):
                return api_response(
                    False,
                    f"Transition from {old_status} to {new_status} is not permitted",
                    status_code=409
                )

            # 6. Update application status
            db.execute(
                """
                UPDATE applications
                SET status=?
                WHERE application_id=?
                """,
                (new_status, application_id)
            )

            # 7. Save status history
            db.execute(
                """
                INSERT INTO application_history
                (application_id, previous_status, new_status, changed_by)
                VALUES (?, ?, ?, ?)
                """,
                (
                    application_id,
                    old_status,
                    new_status,
                    session.get("name", "recruiter")
                )
            )

        return api_response(
            True,
            "Application status updated successfully",
            {
                "application_id": application_id,
                "previous_status": old_status,
                "new_status": new_status
            },
            200
        )

    except sqlite3.Error:
        app.logger.exception("Database error while updating application")
        return api_response(
            False, "A database error occurred", status_code=500
        )

@app.route("/")
def index():
    with get_db() as db:
        totals = db.execute("SELECT COUNT(*) FROM applications").fetchone()[0]
    return render_template("index.html", total=totals)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        if not name or not email or len(password) < 8 or password != confirm:
            flash("Enter all fields, use an 8-character password, and make both passwords match.", "danger")
        else:
            try:
                with get_db() as db:
                    db.execute("INSERT INTO users(name,email,password_hash,account_type) VALUES(?,?,?,'candidate')",
                               (name, email, generate_password_hash(password)))
                flash("Candidate account created. Please sign in.", "success")
                return redirect(url_for("login"))
            except Exception:
                flash("That email may already be registered.", "danger")
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        with get_db() as db:
            user = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["user_id"]
            session["account_type"] = user["account_type"]
            session["name"] = user["name"]
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html")



@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()

        with get_db() as db:
            user = db.execute(
                "SELECT user_id FROM users WHERE email = ?",
                (email,)
            ).fetchone()

            if user:
                token = secrets.token_urlsafe(32)
                token_hash = hashlib.sha256(
                    token.encode()
                ).hexdigest()

                expires_at = (
                    datetime.now(timezone.utc) +
                    timedelta(minutes=30)
                ).isoformat()

                db.execute(
                    """INSERT INTO password_reset_tokens
                    (token_hash, user_id, expires_at)
                    VALUES (?, ?, ?)""",
                    (token_hash, user["user_id"], expires_at)
                )

                reset_link = url_for(
                    "reset_password",
                    token=token,
                    _external=True
                )

                # Local development only.
                print("\nPASSWORD RESET LINK (LOCAL TESTING):")
                print(reset_link)
                print("Link expires in 30 minutes.\n")

        flash(
            "If the account exists, password reset instructions "
            "have been generated.",
            "info"
        )
        return redirect(url_for("login"))

    return render_template("forgot_password.html")


@app.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    token_hash = hashlib.sha256(token.encode()).hexdigest()

    with get_db() as db:
        reset_record = db.execute(
            """SELECT * FROM password_reset_tokens
            WHERE token_hash = ? AND used_at IS NULL""",
            (token_hash,)
        ).fetchone()

        if not reset_record:
            flash("Invalid or already used reset link.", "danger")
            return redirect(url_for("forgot_password"))

        expires_at = datetime.fromisoformat(
            reset_record["expires_at"]
        )

        if expires_at <= datetime.now(timezone.utc):
            flash("Your reset link has expired.", "danger")
            return redirect(url_for("forgot_password"))

        if request.method == "POST":
            password = request.form.get("password", "")
            confirm = request.form.get("confirm_password", "")

            if len(password) < 8:
                flash("Password must contain at least 8 characters.", "danger")

            elif password != confirm:
                flash("Passwords do not match.", "danger")

            else:
                db.execute(
                    "UPDATE users SET password_hash = ? WHERE user_id = ?",
                    (
                        generate_password_hash(password),
                        reset_record["user_id"]
                    )
                )

                db.execute(
                    """UPDATE password_reset_tokens
                    SET used_at = ?
                    WHERE token_hash = ?""",
                    (
                        datetime.now(timezone.utc).isoformat(),
                        token_hash
                    )
                )

                flash(
                    "Password updated successfully. Please sign in.",
                    "success"
                )
                return redirect(url_for("login"))

    return render_template("reset_password.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have signed out.", "success")
    return redirect(url_for("index"))


@app.route("/dashboard")
@login_required
def dashboard():
    role = session["account_type"]
    if role in ("recruiter", "viewer"):
        with get_db() as db:
            counts = {s: db.execute("SELECT COUNT(*) FROM applications WHERE status=?", (s,)).fetchone()[0] for s in VALID_STATUSES}
            total = sum(counts.values())
            applications = db.execute("SELECT * FROM applications ORDER BY application_id").fetchall()
        return render_template("recruiter_dashboard.html", counts=counts, total=total, applications=applications, readonly=role == "viewer")
    with get_db() as db:
        applications = db.execute("SELECT * FROM applications WHERE candidate_user_id=? ORDER BY rowid DESC", (session["user_id"],)).fetchall()
    return render_template("candidate_dashboard.html", applications=applications)


@app.route("/apply", methods=["GET", "POST"])
@login_required
@roles_required("candidate")
def apply():
    if request.method == "POST":
        job_role = request.form.get("job_role", "").strip()
        if not job_role:
            flash("Please enter the job role.", "danger")
        else:
            app_id = None
            with get_db() as db:
                user = db.execute("SELECT * FROM users WHERE user_id=?", (session["user_id"],)).fetchone()
                last = db.execute("SELECT COUNT(*) FROM applications").fetchone()[0] + 1
                app_id = f"CAND-{last:04d}"
                db.execute("INSERT INTO applications(application_id,role,status,submitted_date,reviewer_role,candidate_user_id,candidate_name,candidate_email) VALUES(?,?,?,?,?,?,?,?)",
                           (app_id, job_role, "pending", pd.Timestamp.now().strftime("%Y-%m-%d"), "recruiter", user["user_id"], user["name"], user["email"]))
                db.execute("INSERT INTO application_history(application_id,previous_status,new_status,changed_by) VALUES(?,?,?,?)", (app_id, None, "pending", user["email"]))
            flash(f"Application {app_id} submitted successfully.", "success")
            return redirect(url_for("dashboard"))
    return render_template("apply.html")


@app.route("/applications/<application_id>")
@login_required
def application_detail(application_id):
    with get_db() as db:
        record = db.execute("SELECT * FROM applications WHERE application_id=?", (application_id,)).fetchone()
        if not record:
            abort(404)
        if session["account_type"] == "candidate" and record["candidate_user_id"] != session["user_id"]:
            abort(403)
        history = db.execute("SELECT * FROM application_history WHERE application_id=? ORDER BY history_id DESC", (application_id,)).fetchall()
    return render_template("application_detail.html", record=record, history=history)


@app.route("/applications/<application_id>/status", methods=["POST"])
@login_required
@roles_required("recruiter")
def update_status(application_id):
    new_status = request.form.get("status", "").lower()
    with get_db() as db:
        record = db.execute("SELECT * FROM applications WHERE application_id=?", (application_id,)).fetchone()
        if not record:
            abort(404)
        old_status = record["status"]
        if new_status not in VALID_STATUSES or not can_transition(old_status, new_status):
            flash(f"Transition from {old_status} to {new_status} is not permitted.", "danger")
        else:
            db.execute("UPDATE applications SET status=? WHERE application_id=?", (new_status, application_id))
            db.execute("INSERT INTO application_history(application_id,previous_status,new_status,changed_by) VALUES(?,?,?,?)",
                       (application_id, old_status, new_status, session.get("name", "recruiter")))
            flash("Application status updated.", "success")
    return redirect(url_for("application_detail", application_id=application_id))


@app.route("/import", methods=["GET", "POST"])
@login_required
@roles_required("recruiter")
def import_data():
    if request.method == "POST":
        upload = request.files.get("file")
        if not upload or not upload.filename:
            flash("Choose a CSV or JSON file.", "danger")
            return redirect(url_for("import_data"))
        try:
            content = upload.read().decode("utf-8-sig")
            if upload.filename.lower().endswith(".csv"):
                records = pd.read_csv(io.StringIO(content), dtype=str, keep_default_na=False).to_dict(orient="records")
            elif upload.filename.lower().endswith(".json"):
                records = json.loads(content)
                if not isinstance(records, list):
                    raise ValueError("JSON must contain a list of application objects.")
            else:
                raise ValueError("Only CSV and JSON files are supported.")
            valid, errors = validate_records(records)
            inserted = 0
            with get_db() as db:
                for row in valid:
                    try:
                        db.execute("INSERT INTO applications(application_id,role,status,submitted_date,reviewer_role) VALUES(?,?,?,?,?)",
                                   tuple(row[f] for f in REQUIRED_FIELDS))
                        inserted += 1
                    except Exception:
                        errors.append(f"{row['application_id']}: duplicate ID or database constraint failure.")
            session["last_import"] = {"inserted": inserted, "errors": errors}
            flash(f"Import finished: {inserted} record(s) added, {len(errors)} issue(s).", "success" if not errors else "warning")
        except Exception as exc:
            session["last_import"] = {"inserted": 0, "errors": [str(exc)]}
            flash(f"Could not import file: {exc}", "danger")
        return redirect(url_for("import_data"))
    return render_template("import.html", result=session.pop("last_import", None))


@app.route("/export")
@login_required
@roles_required("recruiter", "viewer")
def export_data():
    with get_db() as db:
        rows = db.execute("SELECT application_id,role,status,submitted_date,reviewer_role FROM applications ORDER BY application_id").fetchall()
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=REQUIRED_FIELDS)
    writer.writeheader()
    for row in rows:
        writer.writerow(dict(row))
    return send_file(io.BytesIO(output.getvalue().encode("utf-8")), mimetype="text/csv", as_attachment=True, download_name="processed-data.csv")


@app.route("/validation")
@login_required
@roles_required("recruiter", "viewer")
def validation_page():
    results = run_validation_cases()
    return render_template("validation.html", results=results)


@app.errorhandler(403)
def forbidden(_):
    return render_template("error.html", code=403, message="You do not have permission to access this page."), 403


@app.errorhandler(404)
def not_found(_):
    return render_template("error.html", code=404, message="The requested page or application was not found."), 404


with app.app_context():
    init_db()
    seed_demo_users()
    import_initial_csv()

if __name__ == "__main__":
    app.run(debug=True)
