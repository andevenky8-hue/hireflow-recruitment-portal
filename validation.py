import pandas as pd
from config import REQUIRED_FIELDS, VALID_STATUSES, ALLOWED_TRANSITIONS


def validate_records(records):
    """Return (valid_records, errors). Never silently fill missing values."""
    valid, errors = [], []
    if not records:
        return [], ["The uploaded file is empty or contains no records."]
    seen = set()
    for row_number, raw in enumerate(records, start=2):
        row = {str(k): ("" if pd.isna(v) else str(v).strip()) for k, v in raw.items()}
        missing_columns = [f for f in REQUIRED_FIELDS if f not in row]
        if missing_columns:
            errors.append(f"Row {row_number}: missing columns: {', '.join(missing_columns)}")
            continue
        missing_values = [f for f in REQUIRED_FIELDS if not row[f]]
        if missing_values:
            errors.append(f"Row {row_number}: blank required values: {', '.join(missing_values)}")
            continue
        if row["status"].lower() not in VALID_STATUSES:
            errors.append(f"Row {row_number}: unsupported status '{row['status']}'.")
            continue
        if row["application_id"] in seen:
            errors.append(f"Row {row_number}: duplicate application_id '{row['application_id']}'.")
            continue
        seen.add(row["application_id"])
        row["status"] = row["status"].lower()
        valid.append({f: row[f] for f in REQUIRED_FIELDS})
    return valid, errors


def can_transition(old_status, new_status):
    return new_status in ALLOWED_TRANSITIONS.get(old_status, set())


def run_validation_cases():
    normal = [{"application_id":"TEST-001","role":"candidate","status":"pending","submitted_date":"2026-12-30","reviewer_role":"recruiter"}]
    missing = []
    invalid = [{"application_id":"TEST-003","role":"candidate","status":"approved","submitted_date":"2026-12-30","reviewer_role":"recruiter"}]
    v1, e1 = validate_records(normal)
    v2, e2 = validate_records(missing)
    v3, e3 = validate_records(invalid)
    transition_rejected = not can_transition("closed", "open")
    return [
        ("T01", "Normal input", "One valid record accepted", f"{len(v1)} accepted; errors: {len(e1)}", bool(v1) and not e1),
        ("T02", "Missing or empty input", "Empty input rejected with clear error", "; ".join(e2), bool(e2) and not v2),
        ("T03", "Constraint violation", "Unsupported status and closed-to-open transition rejected", ("; ".join(e3) + f"; closed→open rejected={transition_rejected}"), bool(e3) and transition_rejected),
    ]
